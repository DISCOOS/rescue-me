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

GitHub snapshot before this documentation update. The coordination row
identifies the reviewed parent. Inclusion means Git ancestry only. The test
status below comes from the last recorded deployment.

| Branch | Reviewed tip | In coordination history | Purpose and disposition |
| --- | --- | --- | --- |
| `modernize/php84` | `5f07071` | Yes | Coordination branch. Review the current tree before promotion. |
| `prod` | `b013c1b` | Yes | Production reference. No changes during this review. |
| `master` | `57e1b1b` | Yes | GitHub default and historical ancestor. Revisit after cutover. |
| `dev` | `3aae4b6` | No | Historical divergence. No integration planned. |
| `silex` | `3b25c04` | No | Historical prototype. Outside the migration scope. |
| `modernize/admin-assets-351ceeb` | `af92b8e` | Yes | Already in the coordination history. No separate merge needed. |
| `fix/nexmo-auth` | `647273a` | No | Separate SMS candidate. Keep provider verification independent. |
| `experiment/shared-statistics` | `c8990c3` | No | Optional statistics experiment. Preserve existing calculations. |
| `experiment/jquery-371` | `d1619b5` | No | Frontend stack 1. jQuery and asset versions. |
| `experiment/admin-validation` | `bc5f381` | No | Frontend stack 2. Validation and jQuery UI removal. |
| `experiment/property-editor` | `6f3719d` | No | Frontend stack 3. Settings editor and HTTP response handling. |
| `experiment/public-bootstrap` | `50d5a47` | No | Frontend stack 4. Public JavaScript changes. |
| `experiment/admin-bootstrap` | `05a0752` | No | Frontend stack 5. Reduced admin plugins. |
| `experiment/admin-buttons` | `b56a17e` | No | Frontend stack 6. Last recorded test deployment. |
| `experiment/admin-tabs` | `b2fc9d5` | No | Alternative from stack 6. Parked pending Bootstrap 5 review. |
| `experiment/release-assets` | `77e4e31` | No | Cleanup from stack 6. Excludes Minify builder and PHAR. |
| `cleanup/retire-phar` | `41ab996` | No | Extends release-assets. Includes the frontend stack through buttons. Local checks only. |
| `experiment/tofu-test` | `6e53dd8` | No | Inert Stockholm test examples and two sets of six mock plans. No live provisioning. |

Review the cumulative diff before integrating cleanup. Merging its tip
would bring all six frontend stages. The tabs experiment diverges at
`b56a17e`. Keep it separate. Recheck branch tips with
`git ls-remote --symref origin HEAD 'refs/heads/*'` against the GitHub SSH
remote and verify ancestry with `git merge-base --is-ancestor` after fetching.
Refresh the table when a branch changes. Record planned work above even
before a branch exists.

## Build, test and deployment tooling

Inventory reviewed on the coordination branch and the PHAR cleanup candidate.

| Entry point | Evidence and decision |
| --- | --- |
| `Vagrantfile` | Targets the old precise64 VM. No invocation found in infra or tests. Candidate for retirement after checking any manual use. |
| `rescueme`, `rescueme.php`, `build/cli.php` | Historical CLI for configuration and database operations. The PHP 8.4 syntax check failed in `build/inc/build.inc.php`. Keep database commands out of automation pending review of manual dependencies. |
| `src/classes/RescueMe/Build.php` | Includes the old CLI from its configure method. No direct caller found in the inspected application PHP. Check dynamic and external callers before removal. |
| `src/setup.php` | The configuration template includes this fallback when VERSION is absent. Preserve it and test missing-version behavior separately. |
| `build/installer`, `src/installer`, `src/rescueme.phar` | Retired in the cleanup candidate. Check a fresh release tree and exclude stale downloads when switching versions. |
| `infra/test/local/build`, `infra/test/local/run` | Retain the local Ansible rehearsal and synthetic checks. The build script here is distinct from the old PHP CLI. |
| `tests/lab/setup`, `tests/lab/run` | Retain the prepared regression lab. See [lab prerequisites](tests/lab/README.md) before running. |
| `infra/test/package.py`, `infra/test/stage.py`, `tests/lab/stage.sh` | Retain file packaging and staging checks. These operate on the application files independently of PHAR distribution. |
| `tests/lab/release.sh`, `infra/test/release-lab.yml`, `infra/test/activate-lab` | Retain local source switching, repeat activation, reversal and hotfix protection. Database recovery has its own drill. |

The [OpenTofu rehearsal](https://github.com/DISCOOS/rescue-me/tree/6e53dd8/infra/test/opentofu)
covers SSH-only creation and a separate operator web access profile.
The override matched the operator file byte for byte. Six mock plans passed
per profile and four altered web rules were rejected. The creation validator
accepts only port 22. Keep it in place. Confirm live rules, attachments and
address selection in a separately approved read-only review before any
change. No Linode calls were made.
The root ignore rule for `test` also matches `infra/test`. Check new files
explicitly and keep credentials, state, plans and local settings private.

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
