#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")/.." && pwd)
REPO=$(git -C "$D" rev-parse --show-toplevel)
APT="$REPO/apt-repo"
KEYID=support@abisinaai.com
DYMO_POOL="$APT/pool/main/d/dymo-cups-drivers"
SETUP_POOL="$APT/pool/main/f/fihri-printer-setup"
UC_POOL="$APT/pool/main/f/fihri-mod-update-center"
install -D -m 0644 "$D/out/printer-driver-dymo_1.4.0-12build2_amd64.deb" "$DYMO_POOL/printer-driver-dymo_1.4.0-12build2_amd64.deb"
install -D -m 0644 "$D/out/fihri-printer-setup_1.1.2_all.deb" "$SETUP_POOL/fihri-printer-setup_1.1.2_all.deb"
install -D -m 0644 "$D/out/fihri-mod-update-center_1.4.6_all.deb" "$UC_POOL/fihri-mod-update-center_1.4.6_all.deb"
for deb in \
    "$DYMO_POOL/printer-driver-dymo_1.4.0-12build2_amd64.deb" \
    "$SETUP_POOL/fihri-printer-setup_1.1.2_all.deb" \
    "$UC_POOL/fihri-mod-update-center_1.4.6_all.deb"; do
    if ! gpg --batch --verify "$deb.asc" "$deb" >/dev/null 2>&1; then
        gpg --batch --yes --default-key "$KEYID" -abs --output "$deb.asc" "$deb"
    fi
done
BINDIR="$APT/dists/stable/main/binary-amd64"
mkdir -p "$BINDIR"
(cd "$APT" && dpkg-scanpackages -m pool/main /dev/null > "$BINDIR/Packages")
gzip -9c "$BINDIR/Packages" > "$BINDIR/Packages.gz"
python3 - "$APT/dists/stable/Release" "$BINDIR" <<'PY'
import datetime
import hashlib
import pathlib
import re
import sys
release = pathlib.Path(sys.argv[1])
bindir = pathlib.Path(sys.argv[2])
values = {}
for name in ("Packages", "Packages.gz"):
    data = (bindir / name).read_bytes()
    values[f"main/binary-amd64/{name}"] = {
        "MD5Sum": hashlib.md5(data).hexdigest(),
        "SHA1": hashlib.sha1(data).hexdigest(),
        "SHA256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
    }
now = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S UTC")
section = None
out = []
for line in release.read_text().splitlines():
    if line == "Date:":
        line = "Date: " + now
    match = re.match(r"^(MD5Sum|SHA1|SHA256):$", line)
    if match:
        section = match.group(1)
        out.append(line)
        continue
    match = re.match(r"^ [0-9a-f]+ (\d+) (main/binary-amd64/Packages(?:\.gz)?)$", line)
    if match and section in ("MD5Sum", "SHA1", "SHA256"):
        path = match.group(2)
        line = f" {values[path][section]} {values[path]['size']} {path}"
    out.append(line)
release.write_text("\n".join(out) + "\n")
PY
gpg --batch --yes --default-key "$KEYID" --clearsign -o "$APT/dists/stable/InRelease" "$APT/dists/stable/Release"
gpg --batch --yes --default-key "$KEYID" -abs -o "$APT/dists/stable/Release.gpg" "$APT/dists/stable/Release"
echo "FIHRI_DYMO_FEED_UPDATED"
