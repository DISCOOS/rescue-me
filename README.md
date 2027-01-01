# RescueMe

RescueMe lets an approved operator request a person's location by SMS. The recipient opens a link and can share a position through the browser. The operator follows the case on a map.

## Branches and environments

[Modernization tracker and release decisions](MODERNIZATION.md)

| Branch | Purpose |
| --- | --- |
| `prod` | Legacy production reference. The regression baseline is `b013c1bc57ef54d50b06149fc19e02a6fb8d1930`. |
| `modernize/php84` | Migration candidate under test. Production approval is pending. |
| `fix/nexmo-auth` | Separate Vonage SMS authentication change. Mock tests only. |
| `experiment/shared-statistics` | Local statistics prototype. See the tracker for evidence and open tests. |

The on-demand test environment is in Stockholm. The existing production service is in London. Keep their databases, credentials and infrastructure state separate. Use synthetic data and the local SMS mock in test.

## Get the candidate

```sh
git clone --branch modernize/php84 https://github.com/DISCOOS/rescue-me.git
cd rescue-me
git rev-parse HEAD
```

The HTTP installer and RescueMe PHAR distribution have been retired. Keep both downloads outside the web root. The old Vagrant instructions are obsolete. This branch uses PHP files directly on the host. It requires no container image.

## Tested stack

- Debian 13, Apache 2.4 with TLS and URL rewriting, PHP 8.4 FPM and CLI, MySQL 8.4.
- PHP short tags and the extensions used by the lab, including mysqli with mysqlnd, mbstring, gettext, bcmath, SOAP, ctype and tokenizer. The CLI build also uses Phar and iconv.
- Composer dependencies pinned in [src/composer.lock](src/composer.lock). PHP views remain in use. Twig and Silex have been removed from this candidate.
- Bundled Minify for CSS and JavaScript. Google Maps requires an authorized website referrer. Check geocoding separately before changing any shared API restrictions.

To install the PHP dependencies in a clean development checkout with Composer available, run

```sh
composer install --working-dir=src --no-dev --no-plugins --no-scripts --no-interaction
```

This installs dependencies only. The application also needs a VERSION file, environment-specific configuration, a database with the required routines, a writable session location and a private Minify cache. Never expose a partially configured checkout to the Internet.

## Verification and operations

- [Lab setup and test commands](tests/lab/README.md)
- [Test release, activation and rollback](infra/test/README.md)
- [Schema](src/db/rescueme.sql) and [historical migrations](src/db/migrations/)

Keep code, comments and documentation in English. Preserve localized user-facing text and Unicode test fixtures. Never commit credentials, real case data, database dumps, state files or deployment plans. Capture emergency server edits in Git before the next deployment.
