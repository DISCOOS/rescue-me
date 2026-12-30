#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
lab=$(mktemp -d /workspace/release-lab.XXXXXXXX)
echo "$lab"
export HOME="$lab"
export ANSIBLE_REMOTE_TEMP="$lab/tmp"
export PYTHONPATH=/workspace/infra/tools/ansible-lib
activate(){
 "$PYTHONPATH/bin/ansible-playbook" -i localhost, infra/test/release-lab.yml -e "lab=$lab revision=$1" >"$lab/run.log" || return 1
 grep "changed=$2 " "$lab/run.log"
 test "$(readlink "$lab/current")" = "$1"
}
first=b013c1bc57ef54d50b06149fc19e02a6fb8d1930
second=$(git rev-parse HEAD)
activate "$first" 1
activate "$second" 1
activate "$second" 0
activate "$first" 1
touch "$lab/current/hotfix"
if activate "$second" 1; then exit 1; fi
grep -q 'Local changes' "$lab/run.log"
test "$(readlink "$lab/current")" = "$first"
echo 'PASS rollback and drift refusal'
