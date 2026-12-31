# Historical log redaction rehearsal

Run `bash tests/lab/run` from the repository root in the prepared lab.
The lab calls this check after the synthetic CGI flows on both databases.
For counts alone, from a running lab directory use
`python3 /workspace/modern/tests/lab/privacy/check.py 55` or replace 55 with 84.
The default query groups fixed labels and emits no payloads or identifiers.

The optional `--rehearse` mode is exclusively for disposable synthetic labs.
It copies lab rows into connection-local temporary tables, replaces known
messages with event labels, clears their entire context, checks totals, and
rolls back. It never updates the persistent logs table. The extra nine-row
fixture checks malformed context, repeat application, rollback and preservation
of unrelated fields. The mock delivery reference contains a synthetic number.
Actual reference formats may differ.

## Before considering a migration

1. Obtain approval for retention and scope. Log rows have no reliable operation
   foreign key. These rules cannot distinguish open cases from closed ones.
   Do not run the lab script against a real database.
2. Require a separately authorized, access-controlled offline restore and a
   verified recovery checkpoint. Inventory by aggregate only. Review matching
   templates, date ranges, case scope, exceptions and counts before any write.
3. Decide separately how to retain location payloads, operator identifiers,
   IP addresses, error logs, backups and audit evidence. Numeric patterns can
   flag dates and miss formatted numbers. Unclassified rows may contain
   sensitive information. This procedure does not establish anonymity.
4. For an approved future transformation, preserve the original checkpoint,
   work on a separate migration copy, reconcile row IDs, timestamps, categories
   and retained fields, rerun detection and test application log views.
   Reject the copy on any discrepancy. Restore from the checkpoint before
   cutover. After new writes, reconcile deltas before any failback.

No production write command is provided.

## Position reporting

The candidate records an internal ID and accuracy in both trace and location
events. The CGI test compares position records before and after both closure
paths. The historical rehearsal replaces both copies of the old formatted
position event and clears the context. Four synthetic reports account for
eight of the seventeen legacy rows changed. No persistent rows are rewritten.

The report URL contains the tracking token and coordinates. Before rollout,
check access logs, error logs, proxies, forwarding and monitoring with synthetic
requests. Exclude request targets, query strings and referrers for sensitive
routes. Check databases and PHP logs separately under simulated insert failure.
The application log assertions cannot establish coverage of those systems.
