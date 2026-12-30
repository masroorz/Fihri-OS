# DYMO rollout and update-center pin

## Validation completed before rollout

- `printer-driver-dymo 1.4.0-12build2`: Ubuntu Noble payload, GPL-2+ source
  included, SHA-256 verified, exact 450 Turbo PPD confirmed.
- `fihri-printer-setup 1.1.1`: seven offline tests pass, including repair of
  an existing `Apollo-2100` queue with a DYMO URI and wrong PPD.
- `fihri-mod-update-center 1.4.5`: changes only the printer pin to 1.1.1 and
  its validated payload hash, the generated pin data, and a regression test.
- All three packages pass signed local apt index/download verification.

The source patch `update-center-pin-1.4.5.patch` applies to `fihri-os-src`
commit `2f37830d83db3f9f346a64af3d99ba4e1745cd1b`. Build with:

```sh
python3 release/gen-modules-json.py
release/build-module.sh update-center 1.4.5
release/check-modules.py --files \
  modules/update-center/usr/local/sbin/fihri-sp1-apply \
  modules/update-center/fihri-pins.env \
  modules/update-center/selftest/2970-dymopin.sh \
  modules/update-center/manifest.tsv release/fihri-pins.env modules.json
```

No file in `modules/rdp/` is changed by this rollout. The update-center
rollout package remains unpublished until the T14's exact DYMO queue has been
validated. Older package versions remain in the apt pool for rollback.

## T14 hardware validation (2026-12-30)

On the Lenovo T14 with USB `0922:0021` (LabelWriter 450 Turbo), the signed
GitHub commit artifacts installed successfully. The existing `Apollo-2100`
queue was repaired with `dymo:0/cups/model/lw450t.ppd`; its name and USB URI
were preserved, PDF remained the default, the hotplug service returned
`Result=success`, and a second setup run was idempotent. RDP client/server
hashes were unchanged and `freerdp2-shadow.service` remained active. No
physical test label was printed.
