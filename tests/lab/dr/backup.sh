#!/bin/bash
set -euo pipefail
umask 077
: "${DEST:?}" "${RECIPIENT:?}" "${DB_CNF:?}" "${GNUPGHOME:?}"
[[ $RECIPIENT =~ ^[A-F0-9]{40}$ ]]
if [[ ${DRILL:-0} != 1 ]]; then mountpoint -q "$DEST"; fi
tmp=$(mktemp -d "$DEST/.partial.XXXXXXXX")
trap 'rm -f "$tmp/db.gpg" "$tmp/SHA256SUMS"; rmdir "$tmp" 2>/dev/null || true' EXIT
case "${ENGINE:-mysql}" in
 mysql) dump=(mysqldump "--defaults-file=$DB_CNF" --no-tablespaces --set-gtid-purged=OFF);;
 mariadb) dump=(mariadb-dump "--defaults-file=$DB_CNF");;
 *) exit 2;;
esac
"${dump[@]}" --single-transaction --quick --hex-blob --routines --events --triggers rescueme |
 gzip -c | gpg --batch --no-auto-key-locate --trust-model always --encrypt -r "$RECIPIENT" -o "$tmp/db.gpg"
(cd "$tmp"; sha256sum db.gpg >SHA256SUMS; sha256sum -c SHA256SUMS)
mv -T "$tmp" "$DEST/$(date -u +%Y%m%dT%H%M%SZ)"
trap - EXIT
