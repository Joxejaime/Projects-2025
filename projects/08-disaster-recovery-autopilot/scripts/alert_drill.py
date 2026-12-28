#!/usr/bin/env python3
"""Let real alerts drive drpilot: project 04's Prometheus and Alertmanager, with this project's rules and snippets merged in.

    python scripts/alert_drill.py --out postmortems/drills

Two failures start together:
    the orders tables are dropped        OrdersDataUnhealthy      -> 04's pager route, and drpilot restores the snapshot
    the newest snapshot is too old       BackupRestoreTestFailing -> 04's ticket route, and drpilot takes and proves a new one

What is real: 04's configuration, rules, image versions and webhook sink, the merged files, node_exporter, `drpilot serve`
with its bearer token, PostgreSQL, the snapshots. What stands in: everything is on one machine, 04's release-tracker is
not started (so its scrape job is left out), and the pager and ticket receivers only write a log.
BackupRestoreTestStale is loaded but cannot fire here: it needs 36 hours without a passing test.

Needs Linux, Docker and the PostgreSQL server binaries. Takes about 8 minutes, because the second alert waits 5 of them.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import psycopg
import yaml

PROJECT = Path(__file__).resolve().parent.parent
P04 = PROJECT.parent / "04-observability-slo"
sys.path[:0] = [str(PROJECT), str(PROJECT / "demo")]

import orders  # noqa: E402

from drpilot.model import Incident, IncidentStore  # noqa: E402
from drpilot.pgcluster import temporary_cluster  # noqa: E402
from drpilot.render import objective_checks  # noqa: E402

KEPT, LOST = 5, 2
LIMIT_SECONDS = 900
ORDERS_URL = "http://127.0.0.1:8090"
CONTAINERS = ("alert-drill-prometheus", "alert-drill-alertmanager", "alert-drill-node-exporter")
NODE_EXPORTER = "prom/node-exporter:v1.9.1"
# 04's and 08's files name their targets like this. On one machine they are all localhost.
HOSTS = ("orders", "drpilot", "node-exporter", "alertmanager", "webhook-sink")
EXPECTED = {"OrdersDataUnhealthy": "pager", "BackupRestoreTestFailing": "ticket"}


def get_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return json.loads(resp.read())


def order(sku: str) -> None:
    body = json.dumps({"sku": sku, "qty": 2, "price_cents": 500}).encode()
    request = urllib.request.Request(f"{ORDERS_URL}/orders", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=5):
        pass


def recover(*argv: str) -> int:
    return subprocess.run([sys.executable, str(PROJECT / "scripts" / "recover.py"), *argv], stdout=subprocess.DEVNULL, check=False).returncode


def write_configs(etc: Path, token: str) -> None:
    """Merge the snippets the way their comments say."""
    ours = PROJECT / "observability"
    shutil.copytree(P04 / "prometheus" / "rules", etc / "prometheus" / "rules")
    shutil.copy(ours / "alert-rules.yml", etc / "prometheus" / "rules" / "drpilot.yml")
    prometheus = yaml.safe_load((P04 / "prometheus" / "prometheus.yml").read_text())
    snippet = yaml.safe_load((ours / "prometheus-snippet.yml").read_text())
    jobs = prometheus["scrape_configs"] + snippet["scrape_configs"]
    prometheus["scrape_configs"] = [job for job in jobs if job["job_name"] != "release-tracker"]
    (etc / "prometheus" / "prometheus.yml").write_text(yaml.safe_dump(prometheus))

    alertmanager = yaml.safe_load((P04 / "alertmanager" / "alertmanager.yml").read_text())
    snippet = yaml.safe_load((ours / "alertmanager-snippet.yml").read_text())
    alertmanager["route"]["routes"] = snippet["route"]["routes"] + alertmanager["route"]["routes"]
    alertmanager["receivers"] += snippet["receivers"]
    (etc / "alertmanager" / "secrets").mkdir(parents=True)
    (etc / "alertmanager" / "secrets" / "drpilot-token").write_text(token)
    (etc / "alertmanager" / "alertmanager.yml").write_text(yaml.safe_dump(alertmanager))


def start_containers(etc: Path, metrics: Path) -> None:
    services = yaml.safe_load((P04 / "docker-compose.yml").read_text())["services"]
    runs = (
        (services["prometheus"]["image"], f"{etc / 'prometheus'}:/etc/prometheus:ro", services["prometheus"]["command"]),
        (services["alertmanager"]["image"], f"{etc / 'alertmanager'}:/etc/alertmanager:ro", services["alertmanager"]["command"]),
        (NODE_EXPORTER, f"{metrics}:/textfile:ro", ["--collector.disable-defaults", "--collector.textfile", "--collector.textfile.directory=/textfile"]),
    )
    hosts = [arg for host in HOSTS for arg in ("--add-host", f"{host}:127.0.0.1")]
    for name, (image, volume, command) in zip(CONTAINERS, runs, strict=True):
        subprocess.run(["docker", "run", "--quiet", "--detach", "--name", name, "--network", "host", *hosts, "--volume", volume, image, *command], check=True)


def wait_for_targets() -> None:
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            up = {t["labels"]["job"] for t in get_json("http://127.0.0.1:9090/api/v1/targets")["data"]["activeTargets"] if t["health"] == "up"}
            if up >= {"orders", "node", "alertmanager"}:
                return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(1)
    raise RuntimeError("Prometheus did not reach every target")


def watch(store: IncidentStore, sink_log: Path) -> tuple[dict[str, tuple[float, str]], dict[str, Incident]]:
    """Follow both alerts until drpilot has closed both incidents. Seconds are from the moment of the failures."""
    started = time.monotonic()
    notified: dict[str, tuple[float, str]] = {}
    seen: set[tuple[str, str]] = set()
    while time.monotonic() - started < LIMIT_SECONDS:
        since = time.monotonic() - started
        for line in sink_log.read_text().splitlines():
            entry = json.loads(line) if line.startswith("{") else {}
            if entry.get("status") == "firing" and entry["alertname"] not in notified:
                notified[entry["alertname"]] = since, entry["receiver"]
                print(f"   [{since:4.0f}s] {entry['alertname']} reached 04's {entry['receiver']} receiver")
        incidents = {i.labels["alertname"]: i for i in store.all()}
        for name, incident in incidents.items():
            for state in (f"recovery {incident.recovery_state}", *(["alert resolved, incident closed"] if incident.finalized else [])):
                if (name, state) not in seen:
                    seen.add((name, state))
                    print(f"   [{since:4.0f}s] {name} at drpilot: {state}")
        if set(notified) >= set(EXPECTED) and all(name in incidents and incidents[name].finalized for name in EXPECTED):
            break
        time.sleep(1)
    return notified, incidents


def report(notified: dict[str, tuple[float, str]], incidents: dict[str, Incident], metrics_file: Path) -> bool:
    count = get_json(f"{ORDERS_URL}/orders/count")["orders"]
    facts = {f"the {KEPT} orders of the snapshot are back, without the {LOST} written after it": count == KEPT}
    facts["a new snapshot restores, and its metric says so"] = "drpilot_restore_test_success 1" in metrics_file.read_text()
    facts["no other alert was sent"] = set(notified) == set(EXPECTED) == set(incidents)
    for name, receiver in EXPECTED.items():
        incident = incidents.get(name)
        facts[f"{name}: a person was told, on 04's {receiver} route"] = notified.get(name, (0, ""))[1] == receiver
        facts[f"{name}: drpilot recovered it and closed the incident"] = bool(incident and incident.recovery_state == "succeeded" and incident.finalized)
        objectives = objective_checks(incident) if incident else []
        facts[f"{name}: objectives met"] = bool(objectives) and all(o[3] == "met" for o in objectives)
    for name, ok in facts.items():
        print(f"   {'PASS' if ok else 'FAIL'}  {name}")
    return all(facts.values())


def drill(out: Path, work: Path, url: str) -> bool:
    metrics, store, sink_log, token = work / "textfile", IncidentStore(work / "incidents"), work / "sink.log", secrets.token_hex(16)
    metrics_file = metrics / "drpilot.prom"
    metrics.mkdir()
    write_configs(work / "etc", token)
    os.environ.update(
        DATABASE_URL=url, BACKUP_STORE=str(work / "backups"), ORDERS_URL=ORDERS_URL, RESTORE_TEST_METRICS_FILE=str(metrics_file), DRPILOT_TOKEN=token
    )

    print("1. a healthy service with one proven snapshot, watched by 04's Prometheus")
    orders.init_schema(url)
    threading.Thread(target=orders.create_server("127.0.0.1", 8090, url).serve_forever, daemon=True).start()
    for n in range(KEPT):
        order(f"kept-{n}")
    if recover("snapshot") or recover("restore-test", "--metrics-file", str(metrics_file)):
        raise RuntimeError("the first snapshot is not good, so there is nothing to test")
    for n in range(LOST):
        order(f"after-snapshot-{n}")
    serve = [sys.executable, "-m", "drpilot", "serve", "--state", str(store.dir), "--postmortems", str(out)]
    with sink_log.open("w") as log:
        processes = [
            subprocess.Popen([sys.executable, str(P04 / "loadgen" / "sink.py")], stdout=log),
            subprocess.Popen(serve, cwd=PROJECT),
        ]
    try:
        start_containers(work / "etc", metrics)
        wait_for_targets()

        print("2. the orders tables are dropped, and the newest snapshot is older than allowed")
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute("DROP TABLE order_items, orders")
        if recover("restore-test", "--metrics-file", str(metrics_file), "--max-age-seconds", "1") == 0:
            raise RuntimeError("the restore test accepted a snapshot that is too old")

        print("3. what the alerts did")
        notified, incidents = watch(store, sink_log)

        print("4. what came back")
        return report(notified, incidents, metrics_file)
    finally:
        for process in processes:
            process.terminate()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=PROJECT / "state" / "alert-drill")
    args = parser.parse_args()
    passed = False
    try:
        with tempfile.TemporaryDirectory(prefix="alert-drill-") as work, temporary_cluster() as cluster:
            passed = drill(args.out.resolve(), Path(work), cluster.create_database("orders"))
    finally:
        if not passed:
            for name in CONTAINERS:
                subprocess.run(["docker", "logs", "--tail", "30", name], check=False)
        subprocess.run(["docker", "rm", "--force", "--volumes", *CONTAINERS], check=False, stdout=subprocess.DEVNULL)
    print("ALERT DRILL PASSED" if passed else "ALERT DRILL FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
