#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
: "${BASE:?Absolute MariaDB basedir}" "${SCHEMA:?Absolute src/db/rescueme.sql}"
export PATH="$BASE/bin:$PATH"
d=$(mktemp -d)
export GNUPGHOME="$d/keys" DEST="$d/archive" DB_CNF="$d/db.cnf" ENGINE=mariadb DRILL=1
mkdir "$GNUPGHOME" "$DEST"
pid=''
cleanup(){
 if [[ -n $pid ]]; then kill "$pid" 2>/dev/null || true; wait "$pid" || true; fi
 gpgconf --kill gpg-agent || true
 rm -rf -- "$d"
}
trap cleanup EXIT
gpg --batch --pinentry-mode loopback --passphrase '' --quick-gen-key drill@example.invalid rsa2048 encr 1d
RECIPIENT=$(gpg --with-colons --list-keys | awk -F: '$1=="fpr"{print $10;exit}')
export RECIPIENT
start(){
 local dir="$d/$1"
 mariadb-install-db --no-defaults --basedir="$BASE" --datadir="$dir" > /dev/null
 "$BASE/sbin/mariadbd" --no-defaults --basedir="$BASE" --skip-networking --datadir="$dir" --socket="$dir/socket" --pid-file="$dir/pid" >"$dir/log" 2>&1 &
 pid=$!
 printf '[client]\nsocket=%s/socket\nprotocol=socket\n' "$dir" >"$DB_CNF"
 for i in {1..100}; do [[ -S "$dir/socket" ]] && break; sleep .1; done
 sql -e 'CREATE DATABASE rescueme'
}
sql(){ mariadb --defaults-file="$DB_CNF" "$@"; }
start source
sql rescueme <"$SCHEMA"
sql rescueme -e "INSERT INTO missing(op_id,missing_name,missing_mobile_country,missing_mobile,missing_locale,sms_text) VALUES(1,'Demo','NO','00000000','en_US','Test'); INSERT INTO positions(missing_id,lat,lon,acc,alt,user_agent) VALUES(last_insert_id(),1,2,3,4,'demo');"
bash backup.sh
sql -e shutdown
wait "$pid"
pid=''
start target
cd "$DEST"/*/
sha256sum -c SHA256SUMS
gpg --batch -o "$d/db.gz" -d db.gpg
gzip -t "$d/db.gz"
gzip -dc "$d/db.gz" | sql rescueme
[[ $(sql -N rescueme -e 'SHOW TABLES'|wc -l) == 10 ]]
[[ $(sql -N rescueme -e "SELECT count(*) FROM positions JOIN missing USING(missing_id) WHERE missing_name='Demo' AND lat=1 AND lon=2") == 1 ]]
echo 'OK 10 tables and synthetic position on separate local instance'
printf x >>db.gpg
if sha256sum -c SHA256SUMS >/dev/null 2>&1; then exit 1; fi
echo 'OK damaged copy rejected'
