# Shared statistics experiment

Run `bash tests/lab/statistics/run` in the prepared lab with this worktree
at /workspace/stats-prototype. Each run creates fresh local socket-only
databases and keeps its private lab directory. Budget at least 450 MB per run.

The runner stages copies of stats.php, trends.php and ranks.php. Both sides
use PHP 8.4 CLI with a lab connection shim and synthetic fixtures. The
reference restores the original procedure names and runs the repository
create_trend_procs.sql on MySQL 5.5.54. The candidate replaces only the
aggregate queries with a shared daily reader on MySQL 8.4.13. It retains
the existing ratios, sorting, calendar null group and range reset behavior.
Only the response generation clock is excluded from JSON comparison.

The worker is simulated by draining pending dates between phases. Reporting
day determines the bucket even for late reports. The pending row is claimed
in the rebuild transaction. The shared table holds counts per operator,
operation type and day. No coordinate or phone fields are copied.

Limits before rollout:
- Verify deployed routine differences, actual HTTP responses, DST, empty
  periods, ranking ties, all operation types and midnight rollover.
- Handle operation reassignment, position edits and removals, bulk imports,
  initial backfill, queue retries, concurrency and freshness monitoring.
- Profile the distinct position subquery and global reads at realistic volume.
  CLI timings include startup and different MySQL versions. They cannot
  isolate the schema effect or predict production throughput.
- Resolve the existing null last-success timestamp warning on PHP 8.4.
- Shadow compare on test before switching reads. Keep the old backend for
  rollback. No removal of old statistics objects is part of this experiment.

## Concurrent writes

The original per-date unique queue caused deadlocks during concurrent position
inserts. The experiment now appends events and groups them by reporting date.
A single worker claims events for one day and refreshes counts in a READ
COMMITTED transaction. An indexed existence check avoids counting duplicate
positions. Monitor queue growth if the worker stops.

After the endpoint checks, run invokes load.py. Each arm uses a separate
synthetic schema with 12,000 cases, 24,000 positions and four writers adding
100 distinct reports each. One arm runs a worker concurrently. Both arms drain
the queue before comparing 3,000 operator-day groups against source data.
Two local runs passed. Insert p95 was 1.24 and 1.33 ms without concurrent
refresh and 1.65 and 2.78 ms with it. These are database timings only.
The worker is single-threaded. Test crash recovery, mixed dates, other write
paths and sustained queue lag before considering integration.

## Interrupted refresh

The last stage runs recovery.py against a fresh synthetic schema on the
socket-only MySQL 8.4 lab. A test trigger pauses refresh_day after it claims
events and clears the previous totals inside its transaction. A separate
connection disconnects only that lab worker. The test checks snapshot visibility,
200 outstanding reports before restart, another 200 during replay, retention
of a late same-day event, an empty queue and agreement with source records.
It exercises database disconnection and a manually started replacement worker.
Automatic process supervision, host failure, HTTP and SMS remain separate tests.

### HTTP comparison

After the CLI fixtures, webcheck.py serves the staged endpoint copies on
loopback with PHP 8.4 and the lab DB shim. It compares HTTP 200, JSON media
type and decoded payloads for 48 pairs across stats, trends and ranks,
ignoring only status.timestamp. Fixed position timestamps keep last_success
comparable. This checks repository SQL against the prototype, without Apache,
production routines or a deployed application.
Keep display_errors off and review both *.http.log files. In the empty
user scope both variants log a strtotime(null) deprecation in stats.php.
Displaying it broke the JSON response in the reference run. Decide the
empty last_success contract separately before changing application behavior.

### Restart under writes

restart.py starts four writers (100 inserts each at 50 ms intervals),
terminates the PHP worker after a refresh and relaunches it after one second.
Require a nonempty backlog at restart, an empty sample while all writers
are active, and an empty queue before a read-only aggregate audit.
Samples count events, including multiple events for the same date.
Time to first empty sample includes process startup and polling. This short
lab exercise uses a Python supervisor. Service manager restart policy,
long-running queue latency and production capacity remain unverified.
