# Stockholm test provisioning rehearsal

These inert examples reconstruct the SSH-only baseline for mock tests.
Do not use them against a real state or run apply or destroy. The default
disabled count can plan removals in a populated state. Lifecycle guards
are additional protection and cannot replace independent approval.

Run from this directory in a shell without cloud credentials or state.
Provider installation requires a trusted registry or local mirror.

```sh
set -eu
lab=$(mktemp -d)
for file in main.tf versions.tf server.tftest.hcl .terraform.lock.hcl
do
    cp "$file.example" "$lab/$file"
done
cd "$lab"
tofu init -backend=false -lockfile=readonly
tofu fmt -check
tofu validate
tofu test
```

OpenTofu 1.13.14 with cached Linode provider 3.14.1 passed formatting,
validation and six mock plans. A fresh registry install remains untested.
Inputs use documentation addresses and a dummy key. Validation checks key
shape only. The production exclusion address is a required operator input.
The output assumes one IPv4 address per server. The operator copy uses
flatten instead. Check address selection before using either with real data.

## Operator web access rehearsal

Repeat the instructions above in a fresh directory. Before initialization,
copy `https_override.tf.example` as `https_override.tf` and replace the
scratch copy of `server.tftest.hcl` with `https.tftest.hcl.example`.
The override replaces the SSH rule. Its historical label still says admin-ssh.
The expected rule allows TCP 22, 80 and 443 from one operator IPv4 /32.
Both default policies drop traffic. No outbound exceptions are expected.

Six mock plans passed for each profile. The web assertions also rejected
a /24 source, an extra database port, UDP and a missing web port pair.
This checks planned configuration only. The operator creation check in
ops.py requires port 22 alone. Keep creation SSH-only. Review web access
as a separate change after verifying the existing firewall and attachment.
Do not bypass the creation check or apply this fixture to an existing host.

Before any live work, reconcile the effective configuration, private state,
server identity, firewall associations and current operator address through
an approved read-only review. Resume existing resources when present.
Separate creation, testing and removal. Failures and timeouts only stop.
Removal requires a fresh inventory and a separate destroy plan with names,
IDs, regions, IPs, associations and impact, then explicit approval of that list.
Keep credentials, plans, test and production states outside this repository.
