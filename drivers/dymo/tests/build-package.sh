#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")/.." && pwd)
S="$D/fihri-printer-setup"
OUT="$D/out"
PKG="$OUT/fihri-printer-setup_1.1.0_all.deb"

find "$S" -type d -exec chmod 0755 {} +
find "$S" -type f -exec chmod 0644 {} +
chmod 0755 "$S/usr/bin/fihri-printer-setup" "$S/DEBIAN/postinst" "$S/DEBIAN/prerm" "$S/DEBIAN/postrm"
install -m 0644 "$D/CHANGELOG.md" "$S/usr/share/doc/fihri-printer-setup/changelog"
gzip -9n -c "$S/usr/share/doc/fihri-printer-setup/changelog" > "$S/usr/share/doc/fihri-printer-setup/changelog.gz"
rm "$S/usr/share/doc/fihri-printer-setup/changelog"
bash -n "$S/usr/bin/fihri-printer-setup"
python3 "$D/tests/test_printer_setup.py"
mkdir -p "$OUT"
rm -f "$PKG"
dpkg-deb --build --root-owner-group "$S" "$PKG" >/dev/null
dpkg-deb -f "$PKG" Package Version Architecture Depends
for path in \
    usr/bin/fihri-printer-setup \
    usr/lib/systemd/system/fihri-printer-hotplug.service \
    usr/lib/udev/rules.d/99-fihri-dymo.rules \
    usr/share/applications/fihri-printer-setup.desktop \
    usr/share/doc/fihri-printer-setup/changelog.gz \
    usr/share/doc/fihri-printer-setup/copyright; do
    dpkg-deb -c "$PKG" | grep -F " ./$path" >/dev/null || {
        echo "Missing package path: $path" >&2
        exit 1
    }
done
test "$(stat -c %a "$S/usr/bin/fihri-printer-setup")" = 755
test "$(stat -c %a "$S/DEBIAN/postinst")" = 755
sha256sum "$PKG"
echo "FIHRI_DYMO_PACKAGE_BUILD_PASS"
