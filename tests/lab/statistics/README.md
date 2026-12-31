# Shared statistics experiment

Run `bash tests/lab/statistics/run` in the prepared lab with this worktree
at /workspace/stats-prototype. Each run creates fresh local socket-only
databases and keeps its private lab directory. Budget 300 MB per run.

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
