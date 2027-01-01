# Test release runbook

This branch contains local Ansible tests and staging tools. The live test host still requires operator-managed configuration and an Apache restart. The full OpenTofu environment and private settings are outside this checkout.

## Prepare and stage

1. Run the [lab checks](../../tests/lab/README.md). Record the exact commit from the build's VERSION file. Check the Git history for any emergency edits.
2. Run `bash infra/test/source-manifest` from the Git root. Feed the output to `check-source.py` from the source directory being compared. It checks selected tracked files only. Review extra files, configuration, dependencies and excluded SMS adapters separately.
3. With WORK set to the successful lab directory, run `python3 infra/test/package.py "$WORK/84/src" > "$WORK/release.pkg"`. Keep the package private. It includes bundled files and hashes and needs matching source files on the destination.
4. On the verified test host only, run the reviewed stage.py from the pilotrun working directory with the package on standard input. It reads the reference tree at `84/src` and verifies `releases/<commit>`. Repeat the check before activation. Stop on unexpected differences. Never write runtime files into the verified tree.
5. Prepare a private runtime copy under a separate directory with its own cache outside the document root. Supply test configuration locally. Keep existing test sessions and the mock outbox available across switches. Confirm that Drill is selected and external delivery is blocked. The presence of a mock class alone is insufficient.

## Activate and reverse

Save the active Apache configuration and check both configurations with Apache's syntax test. Preserve TLS, IP restrictions and denied paths. Point both DocumentRoot and Directory at the runtime copy. Preview over loopback HTTPS using the test hostname and certificate validation. Verify VERSION, the home page, operator login and all five asset routes.

Replace the test Apache configuration atomically, restart only the test web service and repeat the checks from both the host and an allowed client. A restart can briefly refuse connections. On failure restore the saved configuration, restart the same service and verify the previous VERSION. Stop if the previous application cannot safely read the current schema.

The Stockholm rehearsal used application commit `80972951818adc3531821aabdf389e15d9755f4e` and staging tooling from `50a438c`. The previous VERSION was `synthetic`. Activation, rollback and reactivation passed the HTTP checks. One client connection was refused during restart. This exercised code rollback against the same test database. Before production, verify authenticated sessions, active links, incoming positions and delayed receipts through the switch.

## Production boundary

A DNS reversal cannot reconcile new writes. The last simple abort point is before the target accepts its first write while the source remains authoritative. After that point, stop writes, account for new cases, positions, receipts and SMS side effects, and verify reconciliation before reopening either side. Never replay an SMS merely because a receipt is missing. Require a separate production migration decision.

## Active release regression record

Application revision `8097295` was exercised through the test HTTPS routes after the rollback rehearsal. A separate read-only database check confirmed the resulting state.

- An anonymous request to create a case redirected. Two synthetic operators could sign in. Settings and the existing case returned HTML.
- A synthetic exercise produced one mock tracking message. A different operator attempted to close it and the exercise remained open.
- The recipient link opened. Three reports were acknowledged. The repeated device timestamp produced two rows and a report 60 seconds older produced one row. The delayed delivery callback populated the receipt field.
- The owner closed the exercise and the mobile field was cleared. The earlier exercise remained open and its link still worked. The mock outbox grew by two entries in total, including exactly one tracking link.
- Scope was HTTP and database state. This did not exercise a physical handset, browser geolocation, real SMS or continuity of an authenticated session across a release switch.

Keep duplicate handling open for a product decision. An HTTP success alone cannot establish that a state transition occurred.

## Test HTTPS policy

Apply [session-pool.conf](session-pool.conf) once inside the dedicated test FPM pool and [https-headers.conf](https-headers.conf) once in the HTTPS server configuration. Keep both outside the document root. Preserve the directives when changing release paths. Older Apache snapshots may predate these controls.

Back up both active configurations and validate the candidate files with the service account, the same PHP ini, php-fpm8.4 -t and apache2 -t. Schedule a brief test interruption for restarting both services. Restore both saved files and restart if health checks fail. A browser can retain the HSTS policy for up to five minutes after rollback.

Use host-only HSTS for 300 seconds during testing. Verify automated certificate renewal before extending it. Keep SameSite=Lax for top-level navigation from SMS and limit cross-origin referrers to the origin for map compatibility. Existing session cookies need reissuance before the new attributes apply.

Run the [release checks](../../tests/lab/README.md) and verify fresh login, protected pages, logout, existing tracking links and all five asset MIME types. Verify map rendering in a browser before promotion.

## Local dashboard installation

The local runner installs the dashboard after the synthetic application
fixture and checks all three HTTP endpoints before and after the second
Ansible pass. The installer requires the isolated MySQL 8.4 socket lab.
It generates compatible routines from v1, assigns a locked schema-scoped
definer and adds three procedure grants to the local synthetic account.
The database account is for a private lab only. Dynamic SQL runs with definer
rights. Review grants and input handling before any external deployment.

A local marker records generated SQL and routine and trigger metadata.
A matching replay skips DDL. Missing markers with existing objects, partial
installations or changed definitions require manual inspection. The marker
does not verify grants or table definitions. Preserve the lab on failure.
Do not use this installer on a live database.
