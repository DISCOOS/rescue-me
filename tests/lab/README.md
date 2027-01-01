# Synthetic regression lab

Use a disposable Linux workspace. These scripts start private databases and local HTTP services. Never run them against a live installation.

## Prerequisites

The current harness assumes the checkout is at `/workspace/modern`. A fresh clone alone is insufficient. The prepared lab supplies PHP 5.3 and 8.4, Apache, FPM, MySQL 5.5 and 8.4, MariaDB for the recovery drill, a local certificate authority for mock HTTPS, Composer with a populated offline cache, legacy PSR files and Ansible. It also uses Bash, Python 3, Node.js, Git, GnuPG, curl and strace. See [setup](setup), [run](run) and [the local build](../../infra/test/local/build) for exact paths.

Fetch both candidate branches and the production baseline with history. The test runner archives committed files. Uncommitted edits to application files are excluded. The separate SMS tests use commit `647273a5e33d73aebccfb3b8acc0068acb3389cf`.

## Run from the repository root

| Command | What to check |
| --- | --- |
| `bash tests/lab/map-https.sh` | Red, yellow and green marker URLs use HTTPS before and after JSMin. |
| `bash infra/test/local/run` | Synthetic HTTP flows, five asset routes, unchanged data on a second Ansible run and a network trace limited to local services. Record the printed work directory. |
| `bash tests/lab/release.sh` | Local source switch, repeat activation, rollback and refusal to overwrite a manual change. |
| `bash tests/lab/stage.sh "$WORK/84/src"` | Set WORK to the successful local run directory first. The script copies the build, stages it twice and modifies the disposable copy to test drift detection. |
| `bash tests/lab/run` | Compare PHP versions, exercise logical MySQL import, check UTM coordinates, run recovery and mock SMS tests. |

Investigate any nonzero exit. Exit 2 with the final HOLD message records known behavior. Repeating a position can create two rows and a duplicate receipt can change the delivery timestamp. Matching the legacy behavior does not resolve either issue.

The MariaDB recovery drill verifies a synthetic encrypted backup and rejection of damaged input. Production MySQL recovery, real provider TLS and actual SMS delivery require separate validation. Keep live SMS disabled.

## Browser and dependency release checks

Run `python3 tests/lab/release-policy.py` from a clean candidate checkout. Add `--test-https` only from the authorized test network. The optional check requests the homepage and login page with fresh sessions, validates TLS and never prints cookies. Exit 2 means a release criterion needs review. An unavailable endpoint or interpreter error is a failed test.

The source check covers a reviewed Composer runtime allowlist and legacy jQuery file banners. Run `composer audit --locked --no-dev --no-plugins` in src as a separate step. Reconcile default-branch Dependabot alerts with the exact release manifest and installed packages. Inventory bundled scripts separately. Header presence alone does not verify policy values.

Before rollout, verify session continuity after login, approval, navigation from SMS links and logout. Test referrer policy with restricted map keys. Review certificate renewal before enforcing HSTS and avoid applying it to unrelated subdomains. Validate content types for the five Minify routes. Run the browser workflow with the supported jQuery version and compatible UI, validation and Bootstrap plugins.

### Schema reconciliation

The runner executes migration/reconcile.py against disposable socket databases.
It compares repository column order, types, nullability, defaults and collations
plus index membership, order, prefix length, uniqueness and type. Integer display
widths, utf8mb3 collation aliases and CURRENT_TIMESTAMP parentheses are normalized.
Only the five synthetic INSERT statements from the legacy dump are replayed,
so dump session settings cannot turn off target strict mode. A delayed receipt
is applied directly via SQL. This check excludes deployed schema drift, routines,
application grants, HTTP delivery and real SMS.

### Case creation under strict SQL mode

The CGI flow models mandatory string fields with implicit legacy values on
5.5 and explicit empty defaults on 8.4. A temporary table verifies error 1364
without the SMS defaults. Test both empty and supplied case references and
require the mock provider reference and empty error after sending.
The SQL fixture is for empty lab tables only. Before adoption, review other
writers, explicit NULL values, column attributes and the restore path.

### Dashboard routine rehearsal

The runner tests three PHP endpoints over loopback on PHP 8.4 with a minimal
lab DB adapter. MySQL 5.5 uses the repository v1 SQL and a copy of the PHP
candidate with the original procedure names. MySQL 8.4 uses unchanged endpoint
files and lab-generated SQL. The repository migration alone lacks the three
ui_ procedures (1305). Reusing the original names exposes reserved row and
rows aliases (1064), then strict grouping (1055). The lab quotes both aliases
and uses ANY_VALUE only in the ungrouped variant. Only sum is consumed there.
Do not rely on its distinct user metric or deploy the local installer externally.

Compare JSON excluding generation time after each SQL fixture mutation, and
assert independent category counts. Start with one exercise with a global
90-day and an operator 7-day query. The empty last-success warning remains.
Before release, compare deployed SQL privately, package reviewed routines,
verify grants and review the intended visibility of global rankings.

The second phase adds two open exercises for different operators on the
same day. Check totals and daily trends globally and per operator before
and after a late position changes the leader. Both SQL variants return
global ranks for all three filters and a zero-total group with an empty
identifier. Preserve this observation pending review. This checks 18 more
HTTP pairs with sequential requests, without testing authenticated access
or simultaneous writes.

### MySQL 8.4 dashboard recovery

The dashboard check also starts a second socket-only MySQL 8.4 instance.
It uses mariadb-dump as a client against MySQL, takes a single-transaction
data-only dump of the ten repository tables under a synthetic write freeze,
encrypts it with a disposable public key, checks integrity, decrypts in memory,
loads a new schema and compares the ordered exports byte for byte before
rebuilding routines, grants and derived statistics. It compares nine HTTP
responses ignoring generation time, then applies one delayed position to the
copy and verifies that only the restored dashboard changes. The local timer
starts after decryption and stops after the initial HTTP comparisons.

The private dashboard-dr directory retains unencrypted synthetic data for
inspection. Never supply real data. This small experiment excludes live schema
extensions, historical sequence gaps, off-host storage, binlog
replay, automatic scheduling and the recovery of real user sessions. The
source server remains online for comparison. The duration is not an RTO.

### Daily backup proposal (inactive)

The [timer](dr/rescueme-backup.timer) proposes 02:15 UTC daily with catch-up
after downtime. The [service](dr/rescueme-backup.service) expects both
backup.sh and archive.sh in /opt/rescueme-backup, a dedicated service user,
and /etc/rescueme/backup.env with DEST=/mnt/rescueme-backup, DB_CNF pointing
to a restricted client file, ENGINE=mysql and RECIPIENT set to the verified
40-character encryption fingerprint. Provision only the public key in the
writer keyring. Keep recovery keys independently protected and available
even if the application host is lost. Never reuse disposable lab keys.

Require separately administered storage and verify its identity and recovery
access before enabling. A mount check alone cannot prove off-host isolation.
Only timestamped directories are complete. Investigate partial directories
and missed runs. Alert independently on failures and no completion within
26 hours. A checksum detects accidental corruption, not malicious replacement.
Protect against overwrites independently. No retention deletion is enabled.

The drill uses a separate directory on the same disk and disposable keyrings.
The test archive becomes unreadable when those keys expire or are discarded.
The timer is not installed. Validate system service execution, native MySQL
dump including DDL, definers, triggers and events, recovery on a separate
host and a signed-off retention policy before activation. The lab's data-only
restore is a different path. Daily snapshots alone can lose up to a day of
writes even when every run succeeds. Rehearse point-in-time recovery before
setting a shorter loss target.

### Transaction-boundary recovery

The dashboard drill includes an independent MySQL 8.4 PITR fixture. It
requires exclusive use of the synthetic server and the local 8.4 mysqlbinlog
client. The test freezes writes around an encrypted base export and checks
the log coordinate on both sides. It commits a position, rotates logs,
records a delayed receipt and captures the stop position before an incorrect
closure. A second server restores the base and replays the two closed logs
to that boundary. The test compares case identity, reference, position and
timestamps, and rejects missing or truncated inputs against an in-memory
manifest before replay.

This is a SQL-only fixture without dashboard triggers, provider calls or
concurrent writers. Recovery coordinates, keys and checksums are ephemeral.
The binlogs stay on the same host. Before deployment, test independent
encrypted log shipping, authenticated manifests, snapshot consistency
under writes, lag alarms, complete interval coverage and an isolated restore
after loss of the source. Reconcile valid writes after the chosen boundary
before switching traffic.

### Encrypted log delivery rehearsal

The two closed synthetic logs are encrypted with the same disposable public
key and published to a separate local directory. The test interrupts the
second publication, retries without replacing completed files, checks alert
transitions on a simulated five-minute clock and replays decrypted copies.
Local hard links prevent name replacement during publication only. They do
not enforce retention. This test uses both keyrings on the same host.

### Initial storage choice

Use Linode Object Storage for the first external rehearsal, subject to
separate provisioning approval. Verify the EEA endpoint, cost, processing
terms, retention controls and versioning before creating anything. Use
separate private test and production buckets and credentials. Keep recovery
keys outside Linode. A provider outage or account lockout can affect both
compute and backups. Revisit an independent copy before production.

Implement an S3 upload step after local encryption. The current filesystem
publisher alone cannot deliver objects. Test synthetic uploads, interrupted
retries, protection against overwrite and deletion, independent lag alerts
and a restore with the source offline. Keep test storage independent of
server teardown. Resource deletion requires separate approval by name and ID.
