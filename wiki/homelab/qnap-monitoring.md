# Monitoring the QNAP (`ts-hive`)

_Last modified: 2026-12-30_

Prometheus on `nire-cube` polls the QNAP over SNMPv3 and raises alerts on
what it reads. This page covers setting up the NAS side, checking that it
works, and what to do when an alert fires. How it is built and why is in
[monitoring](../config-structure/categories/monitoring.md). Written
2026-11-09; the NAS had not been queried yet, so the "first check" section
is the part still to confirm.

## Contents

- [Quick facts](#quick-facts)
- [What it does](#what-it-does)
- [NAS side](#nas-side)
- [Credentials](#credentials)
- [First check after a switch](#first-check-after-a-switch)
- [Alerts](#alerts)
- [Adding a disk or RAID status alert](#adding-a-disk-or-raid-status-alert)
- [See also](#see-also)

## Quick facts

- Run every check on `nire-cube`: only cube has the `udp:161` grant to
  `ts-hive`.
- The credentials are in the sops key `snmp-exporter-env`. After a change,
  `just switch` on cube restarts the exporter.
- A request timeout while `tailscale ping ts-hive` works means the tailnet
  grant is missing. An authentication failure means the credentials differ.
- To test a login by hand, use the block in
  [First check after a switch](#first-check-after-a-switch). Never put an SNMP
  password on a command line.

## What it does

- cube's `snmp-exporter` asks the NAS for disk, RAID, storage-pool, fan,
  power and temperature readings once a minute.
- Prometheus rules (`qnap-alerts.nix`) alert on a few of them. Alertmanager
  receives the alerts. Grafana shows them under **Alerting**.
- No notification channel is set up yet, so an alert is visible in Grafana
  and goes nowhere else.

## NAS side

1. Control Panel → Network & File Services → SNMP: enable the SNMP service on
   port 161.
2. Use SNMPv3: a read-only user, authentication SHA, privacy DES (the only
   privacy protocol this NAS offers). Leave the trap settings empty.
3. In the NAS's firewall, allow UDP 161 from cube's tailnet address only. cube
   reaches the NAS as `ts-hive` over the tailnet.
4. In the tailnet policy, the grant from `tag:homelab-cube` to `ts-hive` must
   include `udp:161` (`acl-diff-applied.hujson` in
   `reverse-proxy/tailscale-services/`). A port missing there is dropped by
   Tailscale before it reaches the NAS: the poll times out while `tailscale
   ping ts-hive` still works. Apply an edited file with
   `flake/scripts/tailscale-acl.py apply <file>`.
5. The same page has a **Download SNMP MIB** button. The file is `NAS.mib`
   (`QTS-MIB`, enterprise 55062). It is not stored in the repo; the exporter's
   OIDs were copied from it.

## Credentials

The three SNMP values live in one sops key, `snmp-exporter-env`, an env file
stored as a multi-line string:

```yaml
snmp-exporter-env: |
    QNAP_SNMP_USER=<user>
    QNAP_SNMP_AUTH_PASS=<auth password>
    QNAP_SNMP_PRIV_PASS=<privacy password>
```

Edit it with `sops` on `secrets.yaml`. Do not quote the values, and avoid
spaces, `#` and `$` in them: systemd parses the file. To change a password,
change it on the NAS and in this key, then `just switch` on cube; the switch
restarts the exporter, which reads the file only at start. Check the
key exists with `just read-sops-names`, which prints names only.

## First check after a switch

Run these on cube.

```sh
systemctl status prometheus-snmp-exporter
curl -s '127.0.0.1:9116/snmp?module=qnap&auth=qnap_v3&target=ts-hive' | grep -c '^storagepoolStatus'
```

- The exporter should be `active`. If it is not, read its journal
  (`journalctl -u prometheus-snmp-exporter`). The scrape error says where it
  stopped:
  - `request timeout (after 3 retries)`: nothing came back. With
    `tailscale ping ts-hive` working, this is the tailnet policy: check the
    `udp:161` grant above before anything on the NAS.
  - `incoming packet is not authentic, discarding`: the NAS answered, but its
    reply fails the exporter's authentication check. The auth protocol (SHA)
    or the auth password differs from the NAS's, or the value the exporter
    got is not the one entered on the NAS.
- To tell a NAS-side mismatch from a problem in the secret, query the NAS
  directly from cube with the passwords typed at a prompt, which skips sops
  and the env file:

  ```sh
  (
    conf=$(mktemp -d "${XDG_RUNTIME_DIR:?}/snmp.XXXXXX") || exit 1
    trap 'rm -rf "$conf"' EXIT
    echo 'SNMP user:';        read -r snmp_user
    echo 'Auth password:';    read -rs auth_pass
    echo 'Privacy password:'; read -rs priv_pass
    printf '%s\n' 'defVersion 3' 'defSecurityLevel authPriv' \
      'defAuthType SHA' 'defPrivType DES' "defSecurityName $snmp_user" \
      "defAuthPassphrase $auth_pass" "defPrivPassphrase $priv_pass" > "$conf/snmp.conf"
    SNMPCONFPATH=$conf nix shell nixpkgs#net-snmp -c snmpget ts-hive 1.3.6.1.2.1.1.3.0
  )
  ```

  Paste the block as it is and type the values at its prompts. Do not pass the
  passwords with `-A` and `-X`: arguments show in the process list, and typed
  values stay in the shell history. The block gives them to `snmpget` in a
  config file that only your user can read, and deletes the file when it ends.

  An uptime means the NAS accepts those credentials, so look at what the
  secret holds. An authentication failure means the NAS side needs fixing.
  Run it on cube: only cube has the `udp:161` grant.
- The count should be at least 1. A reply with `sysUpTime` but no
  `storagepoolStatus` means the NAS answers but not under the `QTS-MIB` tree
  (`1.3.6.1.4.1.55062`). The `QnapMetricsMissing` alert fires after 15
  minutes in that state. Walk the NAS to see what it serves:
  run the block above with the exporter's credentials and
  `snmpwalk ts-hive 1.3.6.1.4.1` in place of
  `snmpget ts-hive 1.3.6.1.2.1.1.3.0`, then fix the OIDs in
  `snmp-exporter.nix`.
- Prometheus should show the target up:
  `curl -s 127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="qnap"}'`.

## Alerts

`curl -s 127.0.0.1:9090/api/v1/rules | jq -r '.data.groups[].name'` lists
`qnap` once the rules load. They did not until 2026-12-16
(`runner-alerts.nix` says why).

| Alert | Fires when | First thing to look at |
|---|---|---|
| `QnapUnreachable` | the scrape fails for 5 minutes | the NAS is on, SNMP is enabled, the allow list still has cube, the sops key is current |
| `QnapMetricsMissing` | the NAS answers but QNAP's storage metrics are absent for 15 minutes | the walk in "First check" |
| `QnapStoragePoolUnhealthy` | a pool's status is negative (error, not ready, warning) for 5 minutes | the NAS's Storage & Snapshots page. Positive statuses such as scrubbing do not alert. |
| `QnapStoragePoolAlmostFull` | a pool is over 90% full for 15 minutes | free or expand space before cube's restic backups fail |
| `QnapDiskHot` | a disk is over 55 °C for 10 minutes | fans and airflow. Raise the threshold for SSDs. |
| `QnapPowerFailed` | the power status is failed for 2 minutes | the NAS's power supplies |

## Adding a disk or RAID status alert

`diskStatus` and `raidStatus` are text in the MIB, and the MIB lists no
values, so there is no rule on them yet. To add one:

1. Read the real strings:
   `curl -s '127.0.0.1:9116/snmp?module=qnap&auth=qnap_v3&target=ts-hive' | grep -E '^(diskStatus|raidStatus)'`
   The string appears as a label, for example `diskStatus{diskStatus="…"} 1`.
2. Note the value for a healthy disk or array.
3. Add a rule to `qnap-alerts.nix` that fires for any other value, such as
   `diskStatus{job="qnap",diskStatus!="<healthy string>"}`, and update this
   table.

## See also

- [monitoring](../config-structure/categories/monitoring.md): how the stack is
  built.
- [Using Grafana](grafana.md): where the alerts show.
- [Backup runbook](backup-runbook.md): restic backs cube up to the same NAS.
