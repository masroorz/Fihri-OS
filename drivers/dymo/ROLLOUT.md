# DYMO rollout and update-center pin

## Validation completed before rollout

- `printer-driver-dymo 1.4.0-12build2`: Ubuntu Noble payload, GPL-2+ source
  included, SHA-256 verified, exact 450 Turbo PPD confirmed.
- `fihri-printer-setup 1.1.2`: twelve offline tests cover exact driver choice,
  wrong-driver repair, idempotence, delayed CUPS discovery, and secret-free
  desktop notifications at every automatic setup stage.
- `fihri-mod-update-center 1.4.6`: advances only the printer pin to 1.1.2,
  its validated payload hash, generated pin data, and regression test.
- All three packages pass signed local apt index/download verification.

The source patch `update-center-pin-1.4.6.patch` applies to `fihri-os-src`
commit `59517bb`. Build with:

```sh
release/build-module.sh update-center 1.4.6
release/check-modules.py --files \
  modules/update-center/usr/local/sbin/fihri-sp1-apply \
  modules/update-center/fihri-pins.env \
  modules/update-center/selftest/2970-dymopin.sh \
  modules/update-center/manifest.tsv release/fihri-pins.env
```

No file in `modules/rdp/` is changed by this rollout. Older package versions
remain in the apt pool for rollback.

## T14 hardware validation (2026-12-30)

On the Lenovo T14 with USB `0922:0021` (LabelWriter 450 Turbo), the signed
GitHub commit artifacts installed successfully. The existing `Apollo-2100`
queue was repaired with `dymo:0/cups/model/lw450t.ppd`; its name and USB URI
were preserved, PDF remained the default, the hotplug service returned
`Result=success`, and a second setup run was idempotent. RDP client/server
hashes were unchanged and `freerdp2-shadow.service` remained active. No
physical test label was printed.

The notification update `fihri-printer-setup 1.1.2` and rollout
`fihri-mod-update-center 1.4.6` were then installed on the same T14. The
privileged `--notify-test` returned `NOTIFICATION_DELIVERED`, the actual
hotplug service emitted detected/already-ready notifications and returned
`Result=success`, and the update-center gate remained PASS. PDF remained the
default and RDP hashes/service were unchanged.
