#!/bin/bash
# Stream one successful export into a private, atomically published directory.
set -euo pipefail
umask 077
: "${DEST:?}" "${RECIPIENT:?}" "${GNUPGHOME:?}"
[[ $# -gt 0 && $RECIPIENT =~ ^[A-F0-9]{40}$ ]]
if [[ ${DRILL:-0} != 1 ]]; then mountpoint -q "$DEST"; fi
tmp=$(mktemp -d "$DEST/.partial.XXXXXXXX")
"$@" | gzip -c | gpg --batch --no-auto-key-locate --trust-model always --encrypt -r "$RECIPIENT" -o "$tmp/db.gpg"
test -s "$tmp/db.gpg"
(cd "$tmp"; sha256sum db.gpg >SHA256SUMS; sha256sum -c SHA256SUMS)
final="$DEST/$(date -u +%Y%m%dT%H%M%SZ)"
mv -Tn "$tmp" "$final"
test ! -e "$tmp"
