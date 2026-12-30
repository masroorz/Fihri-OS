#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")/.." && pwd)
REPO=$(git -C "$D" rev-parse --show-toplevel)
APT="$REPO/apt-repo"
PUBKEY=/home/ubuntu/fihri-updates-infra/keys/fihri-updates.gpg.pub
KEYRING="$D/out/fihri-updates-keyring.gpg"
rm -f "$KEYRING"
gpg --no-default-keyring --keyring "$KEYRING" --import "$PUBKEY" >/dev/null 2>&1
gpgv --keyring "$KEYRING" "$APT/dists/stable/InRelease" >/dev/null
gpgv --keyring "$KEYRING" "$APT/dists/stable/Release.gpg" "$APT/dists/stable/Release" >/dev/null
python3 - "$APT" "$D/out" <<'PY'
import gzip
import hashlib
import pathlib
import sys
apt, out = map(pathlib.Path, sys.argv[1:])
wanted = {
    ("printer-driver-dymo", "1.4.0-12build2"): out / "printer-driver-dymo_1.4.0-12build2_amd64.deb",
    ("fihri-printer-setup", "1.1.2"): out / "fihri-printer-setup_1.1.2_all.deb",
    ("fihri-mod-update-center", "1.4.6"): out / "fihri-mod-update-center_1.4.6_all.deb",
}
paras = gzip.open(apt / "dists/stable/main/binary-amd64/Packages.gz", "rt").read().split("\n\n")
found = set()
for para in paras:
    fields = dict(line.split(": ", 1) for line in para.splitlines() if ": " in line)
    key = fields.get("Package"), fields.get("Version")
    if key not in wanted:
        continue
    payload = apt / fields["Filename"]
    assert payload.is_file(), payload
    digest = hashlib.sha256(payload.read_bytes()).hexdigest()
    assert digest == fields["SHA256"], (key, digest, fields["SHA256"])
    assert payload.read_bytes() == wanted[key].read_bytes(), key
    found.add(key)
assert found == set(wanted), (found, wanted)
print("FEED_INDEX_AND_PAYLOAD_HASHES_PASS")
PY
T="$D/out/apt-test"
rm -rf "$T"
mkdir -p "$T/lists/partial" "$T/archives/partial" "$T/downloads"
printf 'deb [signed-by=%s] file://%s stable main\n' "$PUBKEY" "$APT" > "$T/fihri.list"
opts=(
    -o "Dir::Etc::sourcelist=$T/fihri.list"
    -o "Dir::Etc::sourceparts=-"
    -o "Dir::State::lists=$T/lists"
    -o "Dir::Cache::archives=$T/archives"
    -o "Debug::NoLocking=1"
)
apt-get "${opts[@]}" update >/dev/null
(cd "$T/downloads" && apt-get "${opts[@]}" download printer-driver-dymo fihri-printer-setup fihri-mod-update-center >/dev/null 2>&1)
cmp "$D/out/printer-driver-dymo_1.4.0-12build2_amd64.deb" "$T/downloads/printer-driver-dymo_1.4.0-12build2_amd64.deb"
cmp "$D/out/fihri-printer-setup_1.1.2_all.deb" "$T/downloads/fihri-printer-setup_1.1.2_all.deb"
cmp "$D/out/fihri-mod-update-center_1.4.6_all.deb" "$T/downloads/fihri-mod-update-center_1.4.6_all.deb"
echo "SIGNED_LOCAL_APT_DOWNLOAD_PASS"
