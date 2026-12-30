#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$D/../../.." && pwd)
APT="$REPO/apt-repo"
PUBKEY=/home/ubuntu/fihri-updates-infra/keys/fihri-updates.gpg.pub
KEYRING="$D/out/fihri-updates-keyring.gpg"
rm -f "$KEYRING"
gpg --no-default-keyring --keyring "$KEYRING" --import "$PUBKEY" >/dev/null 2>&1
gpgv --keyring "$KEYRING" "$APT/dists/stable/InRelease" >/dev/null
gpgv --keyring "$KEYRING" "$APT/dists/stable/Release.gpg" "$APT/dists/stable/Release" >/dev/null
T="$D/out/apps-apt-test"
rm -rf "$T"
mkdir -p "$T/lists/partial" "$T/archives/partial" "$T/downloads"
printf 'deb [signed-by=%s] file://%s stable apps\n' "$PUBKEY" "$APT" > "$T/fihri.list"
opts=(
  -o "Dir::Etc::sourcelist=$T/fihri.list"
  -o "Dir::Etc::sourceparts=-"
  -o "Dir::State::lists=$T/lists"
  -o "Dir::Cache::archives=$T/archives"
  -o "Debug::NoLocking=1"
)
apt-get "${opts[@]}" update >/dev/null
(cd "$T/downloads" && apt-get "${opts[@]}" download glabels glabels-data barcode libiec16022-0 >/dev/null 2>&1)
for deb in "$D"/out/debs/*.deb; do
    cmp "$deb" "$T/downloads/$(basename "$deb")"
    gpg --batch --verify "$REPO/apt-repo/apps-pool/glabels/$(basename "$deb").asc" "$deb" >/dev/null 2>&1
done
python3 - "$APT/dists/stable/apps/dep11/Components-amd64.yml.gz" <<'PY'
import runpy,sys
u=runpy.run_path('/home/ubuntu/fihri-os-src/modules/update-center/usr/local/bin/canlinux-updater', run_name='verify_label_store')
u['read_fihri_apps_cache'].__globals__['FIHRI_APPS_DEP11']=(sys.argv[1],)
parsed=u['read_fihri_apps_cache']()
assert parsed['glabels']['name']=='gLabels Label Designer'
assert parsed['glabels']['desktop']=='glabels-3.0.desktop'
plan=u['plan_appstore_section']([('glabels',None,'3.4.1-4build3',False,0)],parsed)
assert plan[0]['appstore']==('glabels','gLabels Label Designer','None','3.4.1-4build3')
assert plan[0]['checked'] is True
print('APP_STORE_INSTALL_PLAN_PASS',plan[0])
PY
echo "SIGNED_APPS_FEED_AND_DOWNLOAD_PASS"
