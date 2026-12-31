# RescueMe modernization tracker

**Cutover is on hold.** Use `modernize/php84` to coordinate the work. The
reference is `prod` at `b013c1b`. A branch update does not deploy a release.

## Parallel work

| Workstream | Last reviewed evidence | Next decision or test |
| --- | --- | --- |
| PHP and application flows | `modernize/php84` at `3f086df`. [Lab](tests/lab/README.md) covers manual approval, roles, concurrent cases, mobile links and closure. | Decide how to handle duplicate positions and repeated delivery timestamps. The regression suite deliberately exits 2 while these remain open. |
| Privacy | Integrated through `3f086df`. [Synthetic rehearsal](tests/lab/privacy/README.md) covers contact clearing, application logs and rollback. | Verify access and error logs using test requests. Agree retention and audit requirements before any historical cleanup. |
| Vonage SMS | Separate `fix/nexmo-auth` at `647273a`. Local HTTPS mocks only. | Prioritize before **31 March 2027**. Verify target TLS and CA trust, delivery receipts, balance and rollback. Obtain approval before live SMS. Keep independent of platform cutover. |
| Database compatibility | [Schema](src/db/rescueme.sql) and [migrations](src/db/migrations/) reviewed against private metadata. Reconciliation remains open. | Resolve routine and schema differences. Test strict mode, permissions and logical import on MySQL 8.4. Preserve the existing statistics path as a fallback. |
| Shared statistics | Local experiment `experiment/shared-statistics` at `604fb20`, based on `3f086df`. 27 synthetic JSON comparisons passed against repository SQL using PHP CLI. | Run concurrent writes and realistic load. Check actual HTTP output, late events, queue retries, midnight and empty periods. Compare against deployed semantics before adoption. |
| Platform and recovery | [Test release procedure](infra/test/README.md). Local restore and failback rehearsed with synthetic data. | Repeat clean installation, daily backup, restore and failback in test. Measure downtime and recovery loss. Verify existing links, delayed writes and no duplicate SMS. |
| Security and availability | Review pending. Independent status monitoring proposed. | Review dependencies, sessions, roles, link handling, DDoS coverage and alert routing. Confirm reuse rights and preview the status page before DNS changes. |

## Release decisions

- Keep the statistics experiment optional. Run `bash tests/lab/statistics/run`
  in its own lab worktree. Keep current calculations for parity. Review chart
  smoothing separately and check localized labels on test.
- Keep on-demand test and production state separate. Review each infrastructure
  plan. Resource removal needs a named inventory and separate approval.
- Before accepting new writes, verify the recovery checkpoint and rehearse
  stopping the transition. After new writes, reconcile changes before failback.
  DNS alone cannot recover them.
- Require explicit production approval. Revisit the GitHub default branch
  after migration.

## Maintaining this tracker

Update the relevant row with each milestone, branch change, integration or
blocker. Record the tested commit, environment, evidence and next action.
Distinguish local experiments, integrated code, test deployments and production
releases. Keep private findings and operational details outside this repository.
