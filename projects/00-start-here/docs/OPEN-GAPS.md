# Open gaps, and what would close each one

Written on 2026-12-27, updated on 2026-12-28. The [main README](../../../README.md#what-is-proven-and-what-is-not) says what is proven. This page
says what is not, what would prove it, and what it waits for. A gap leaves this page only when the test has run and its
result is in the project's own table.

## Ready to run

| Gap | What would prove it | What it waits for |
|---|---|---|
| FutIn: how fast the one-minute `app-down` alarm detects an outage, and whether its email arrives ([decision 0004](../../../showcase/decisions/0004-in-region-probe-for-app-down.md)) | Stop the production API on purpose, as on 2026-11-30 (8 min 6 s with the old probe), and record each time in UTC | A quiet time: production is down for some minutes, during the Google Play closed test. On hold |
| 01: the GitLab port's publish-and-sign job | Run the pipeline on the GitLab project's default branch. The job signs the image, then verifies its own signature | An update of the GitLab copy, which does not follow GitHub by itself |
| 07: `/catalog` stays healthy on AWS while `/checkout` is slow | Repeat the AWS run with a test client that does not use Docker Desktop | A small AWS cost |

## Needs more work or money

| Gap | What would prove it | What it waits for |
|---|---|---|
| 03: Argo CD on a cluster that stays up | A small cluster that syncs from `main` for weeks, with one upgrade and one rollback | A monthly cost. CI uses temporary kind clusters until then |
| 04: logs and traces on a real product | Send FutIn's logs and traces to a backend, and follow one real failed request | Work in FutIn's private repository |
| 08: `drpilot` driving a rebuild on AWS | `host-rebuild-dev` started by an alert, not by hand | A small AWS cost |
| 02: an apply with AWS provider 6 | Apply `envs/prod` again with `scripts/aws_drill.sh`, then destroy it | A small AWS cost. The runs so far used provider 5 |
| 05 and 06: their Terraform used by a product | A service that runs on it for weeks | FutIn at 5,000 users, when it needs them |
| FutIn: Sign in with Google with the real provider | One completed sign-in on futin.app, with its date | A person with a Google account |

## Only real use can prove it

- A burn-rate alarm that fires on real traffic. FutIn has too little traffic for its twelve alarms to judge.
- An outage that affects real users, and a recovery from it.
- Request numbers at scale: FutIn served 1,109 requests in the week to 2026-12-19, in both environments together.
