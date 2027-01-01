#!/bin/bash
set -euo pipefail
umask 077
: "${DEST:?}" "${RECIPIENT:?}" "${DB_CNF:?}" "${GNUPGHOME:?}"
case "${ENGINE:-mysql}" in
 mysql) dump=(mysqldump "--defaults-file=$DB_CNF" --no-tablespaces --set-gtid-purged=OFF);;
 mariadb) dump=(mariadb-dump "--defaults-file=$DB_CNF");;
 *) exit 2;;
esac
exec bash "$(dirname "$0")/archive.sh" "${dump[@]}" --single-transaction --quick --hex-blob --routines --events --triggers rescueme
