# RescueMe modernization tracker

**Cutover is on hold.** Use `modernize/php84` to coordinate the work. The
reference is `prod` at `b013c1b`. A branch update does not deploy a release.

## Parallel work

| Workstream | Last reviewed evidence | Next decision or test |
| --- | --- | --- |
| PHP and application flows | `modernize/php84` at `3f086df`. [Lab](tests/lab/README.md) covers manual approval, roles, concurrent cases, mobile links and closure. | Decide how to handle duplicate positions and repeated delivery timestamps. The regression suite deliberately exits 2 while these remain open. |
| Privacy | Integrated through `3f086df`. [Synthetic rehearsal](tests/lab/privacy/README.md) covers contact clearing, application logs and rollback. | Verify access and error logs using test requests. Agree retention and audit requirements before any historical cleanup. |
| Vonage SMS | Separate `fix/nexmo-auth` at `647273a`. Local HTTPS mocks only. | Prioritize before **31 March 2027**. Verify target TLS and CA trust, delivery receipts, balance and rollback. Obtain approval before live SMS. Keep independent of platform cutover. |
| Database compatibility | [Schema](src/db/rescueme.sql) and [migrations](src/db/migrations/) reviewed against private metadata. [Local check](tests/lab/migration/reconcile.py) matched 75 columns and 20 index entries on fresh repository schemas. Five synthetic rows imported under strict mode. [CGI fixture](tests/lab/migration/strict-defaults.sql) matched legacy case creation with explicit empty defaults. [Dashboard lab](tests/lab/dashboard/check.py) passed 54 HTTP pairs with generated SQL including a two-operator ranking change. [Local installer](infra/test/local/dashboard.py) passed replay and drift checks. Review deployed SQL and privileges before rollout. | Resolve routine and schema differences. Test strict mode, permissions and logical import on MySQL 8.4. Preserve the existing statistics path as a fallback. |
| Shared statistics | Separate `experiment/shared-statistics` at `c8990c3`. 27 synthetic CLI and 48 loopback HTTP pairs matched with PHP 8.4 and display_errors off. After a queue change, two four-writer runs reconciled all 3,000 operator-day groups each. | Two disconnect drills preserved 400 reports each. Resolve empty last_success deprecation. Lab supervisor restarted PHP under four writers. Both trials drained during writes. Verify service restart and long-run latency. |
| Dependency cleanup | Silex and Twig removed in `00b6387`. Legacy templates and extractor retired in `eb627d7`. | Verify clean builds and manual translation workflows. Review remaining Composer and browser libraries against the candidate. |
| Map and coordinates | UTM conversion restored in `50c4bf8`, HTTPS markers in `e3c4cfd`. Map display confirmed manually on test. | Verify all four layers, settings, geocoding and marker updates on desktop and mobile. |
| Live position polling | Poll duration bounded in `d6a576e`. | Check concurrent sessions, timely updates and recovery from timeouts via Apache and PHP-FPM. |
| Dashboard localization | Locale initialization changed in `37b9b92`. Mixed-language labels observed on test. | Check Norwegian and English labels, rankings and empty states after a clean asset build. |
| Frontend delivery | JSMin fix in `fe2fc35` and five Minify route checks in `8097295`. | Verify CSS, scripts and cache invalidation after release and rollback. |
| Test provisioning | Local Ansible build passed on a fresh lab directory with preinstalled tools. Second pass changed zero tasks. Dashboard, mock SMS and network checks passed. OpenTofu remains separate. | Verify repeatable on-demand setup, network isolation, independent state and the separate removal approval process. |
| Release and rollback | [Test release procedure](infra/test/README.md), emergency edit checks in `d36532e`, HTTPS policy in `c780d1a`. | Rehearse switching and reversing a release with a local emergency edit. Check redirects and certificate renewal. |
| Backup and disaster recovery | [MySQL 8.4 drill](tests/lab/dashboard/restore.py) restored ten encrypted synthetic tables on a second instance, matched nine HTTP responses and isolated a late write. [PITR](tests/lab/dashboard/pitr.py) passed across two local logs. Encrypted local log retry and simulated alert transitions passed. Linode Object Storage selected provisionally. No bucket provisioned. | Validate the inactive [daily timer](tests/lab/dr/rescueme-backup.timer), separate storage, restore and failback in test. Measure recovery time and data loss. Check existing links, delayed writes and duplicate SMS. |
| Application security | Preliminary review kept private. | Verify roles, sessions, tracking links and release dependencies. Triage alerts against the deployed revisions. |
| Network protection | Firewall work and operational monitoring are separate from application changes. | Confirm DDoS coverage, origin exposure, firewall behavior and monitoring continuity before cutover. |
| Independent status page | Local draft for `status.rescueme.io`. Streamdog behavior is the reference. | Confirm code reuse and hosting, preview independently and simulate operator alerts and recovery before DNS changes. |

## Browser libraries and release contents

- Test runs the frontend changes through `experiment/admin-buttons` at `b56a17e`.
  This includes jQuery 3.7.1, validation, property editing, public UI changes
  and a reduced admin Bootstrap bundle. Verify the complete release separately.
- Keep Bootstrap 5 independent of server cutover. The custom tab experiment
  (`experiment/admin-tabs`, `b2fc9d5`) remains unpublished on test. A local
  Bootstrap 5.3.8 prototype needed explicit synchronization of focus, URL,
  active panel and AJAX. Retest keyboard navigation and direct links across
  settings, logs, users and cases before adopting locally hosted assets.
- `experiment/release-assets` starts from `b56a17e`. Commit `0376a8f`
  excludes the disabled Minify builder with jQuery 1.6.3. Commit `77e4e31`
  separately excludes the old PHAR. The operator confirmed retirement.
  Keep the existing file-based rollout. Debian packaging is out of scope.
  Branch `cleanup/retire-phar` at `41ab996` removes both installers and the
  package command. Release checks reject stale downloads. Browser tests
  and release policy passed on a clean checkout. Legacy CLI help works on
  PHP 5.3. PHP 8.4 cannot parse legacy offset syntax in build/inc/build.inc.php
  at line 74. Keep that CLI outside the deployment path. No server changes.
  The clean combined tree passed release-policy.py, minify-etag.php,
  jquery-browser.py and release.sh in the isolated lab. Source switching,
  repeat activation, reversal and hotfix refusal do not cover database
  failback or browser caches across upgrades. Check the actual release
  manifest for stale files before promotion.

## Branch coverage

The GitHub inventory also includes `dev`, `master` and `silex`. Their presence
alone does not establish active work. Track new tasks here even before they
have a branch. Distinguish proposed work from verified commits.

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
