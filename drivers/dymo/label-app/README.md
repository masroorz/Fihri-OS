# gLabels — DYMO label designer for the Fihri App Store

This is an **opt-in application** for users of supported DYMO printers. It is
separate from the DYMO driver/hotplug module: connecting a printer never forces
this application onto a device.

## Why gLabels

Ubuntu 24.04's `glabels 3.4.1-4build3` provides a GTK label designer with 19
DYMO template formats, text, images, barcodes and CSV merge. It prints through
CUPS and can export a label as PDF. The application was launched through
Deepin's Application Manager and its batch renderer produced a non-blank,
54 x 101 mm PDF with text and a Code39 barcode. No physical label was printed.

Upstream gLabels 4 is not selected because it is still a development version
with no official release. gLabels 3 is a legacy branch, so its actual launch,
template and PDF behavior on Fihri is tested before publication.

## App Store behavior

The App Store card is `glabels-3.0.desktop` and installs the native `glabels`
package. Apt resolves the mirrored dependencies `glabels-data`, `barcode` and
`libiec16022-0`. The DEP-11 generator accepts an optional `package:` override
for native packages and safe nested pool paths; existing `fihri-*` recipes are
unchanged. Packaged icons take precedence, with catalog assets as a fallback.

Users search for **gLabels Label Designer**, then choose Install. Nothing is
installed automatically with the printer driver. No support is claimed for
DYMO 550/5XL models merely because the app is available; the CUPS driver/model
check remains authoritative.

## Layout and validation

- `catalog/apps/glabels.yml` — native package recipe.
- `catalog/assets/glabels/` — upstream 48 px and 64 px icons.
- `fihri-dep11` — tested generator with the backward-compatible overrides.
- `upstream/` — GPL source packages and signed upstream metadata for all four
  mirrored packages.
- `dymo-99014-test.glabels` — valid legacy-format test document.
- `test_store.py` — generator, source checksum and Store install-plan tests.
- `verify-apps-feed.sh` — signed apps-feed and package-download verification.
- `out/` — local builds and test evidence; ignored except for its `.gitignore`.

Run:

```sh
python3 test_store.py
./verify-apps-feed.sh
```
