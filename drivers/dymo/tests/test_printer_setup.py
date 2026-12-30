#!/usr/bin/env python3
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "fihri-printer-setup/usr/bin/fihri-printer-setup"
URI_450 = "usb://DYMO/LabelWriter%20450%20Turbo?serial=TEST450"
URI_550 = "usb://DYMO/LabelWriter%20550%20Turbo?serial=TEST550"
DRIVER_LIST = '''"dymo:0/cups/model/lw450.ppd" en "DYMO" "DYMO LabelWriter 450" "MFG:DYMO;MDL:DYMO LabelWriter 450;"
"dymo:0/cups/model/lw450t.ppd" en "DYMO" "DYMO LabelWriter 450 Turbo" "MFG:DYMO;MDL:DYMO LabelWriter 450 Turbo;"
"dymo:0/cups/model/lw4xl.ppd" en "DYMO" "DYMO LabelWriter 4XL" "MFG:DYMO;MDL:DYMO LabelWriter 4XL;"
'''


class PrinterSetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="fihri-dymo-test-")
        self.base = Path(self.temp.name)
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.log = self.base / "commands.log"
        self.driver = self.base / "dymo-driver"
        self.queue = self.base / "queue"
        self.uri = self.base / "uri"
        self.ppd = self.base / "ppd"
        self.ppd.mkdir()
        self.notifications = self.base / "notifications.tsv"
        self.write_executable(self.driver, "#!/bin/bash\n[ \"$1\" = list ] && cat <<'DRIVER_EOF'\n" + DRIVER_LIST + "DRIVER_EOF\n")
        self.driver.chmod(0o644)
        self.write_stub("apt-cache", "exit 0")
        self.write_stub("apt-get", """
if printf '%s\\n' \"$*\" | grep -q '^install '; then
    chmod +x \"$FIHRI_PRINTER_DYMO_DRIVER\"
fi
exit 0
""")
        self.write_stub("sudo", """
[ \"${1:-}\" = -n ] && shift
export FIHRI_STUB_PRIVILEGED=1
exec \"$@\"
""")
        self.write_stub("lpinfo", """
if [ \"${1:-}\" = -v ]; then
    if [ \"${FIHRI_STUB_NEEDS_PRIVILEGE:-0}\" = 1 ] && [ \"${FIHRI_STUB_PRIVILEGED:-0}\" != 1 ]; then
        echo 'lpinfo: Forbidden' >&2
        exit 1
    fi
    printf 'direct %s\\n' \"$FIHRI_STUB_URI\"
fi
exit 0
""")
        self.write_stub("lpstat", """
if [ -s \"$FIHRI_TEST_QUEUE_FILE\" ]; then
    q=$(cat \"$FIHRI_TEST_QUEUE_FILE\")
    u=$(cat \"$FIHRI_TEST_URI_FILE\")
    case \"${1:-}\" in
        -v) printf 'device for %s: %s\\n' \"$q\" \"$u\" ;;
        -p) printf 'printer %s is idle. enabled now\\n' \"$q\" ;;
    esac
fi
exit 0
""")
        self.write_stub("lpadmin", """
q= u= d=
while [ \"$#\" -gt 0 ]; do
    case \"$1\" in
        -p) q=$2; shift 2 ;;
        -v) u=$2; shift 2 ;;
        -D) d=$2; shift 2 ;;
        *) shift ;;
    esac
done
printf '%s' \"$q\" > \"$FIHRI_TEST_QUEUE_FILE\"
printf '%s' \"$u\" > \"$FIHRI_TEST_URI_FILE\"
printf '*Product: "(%s)"\\n' \"$d\" > \"$FIHRI_PRINTER_PPD_DIR/$q.ppd\"
exit 0
""")

    def tearDown(self):
        self.temp.cleanup()

    def write_executable(self, path, text):
        path.write_text(text)
        path.chmod(path.stat().st_mode | stat.S_IXUSR)

    def write_stub(self, name, body):
        self.write_executable(self.bin / name,
            "#!/bin/bash\nprintf '%s %s\\n' \"$(basename \"$0\")\" \"$*\" >> \"$FIHRI_TEST_LOG\"\n" + body)

    def env(self, uri=URI_450):
        result = os.environ.copy()
        result.update({
            "PATH": str(self.bin) + os.pathsep + result["PATH"],
            "FIHRI_TEST_ROOT": "1",
            "FIHRI_TEST_NO_LOGGER": "1",
            "FIHRI_TEST_LOG": str(self.log),
            "FIHRI_TEST_QUEUE_FILE": str(self.queue),
            "FIHRI_TEST_URI_FILE": str(self.uri),
            "FIHRI_STUB_URI": uri,
            "FIHRI_PRINTER_LPINFO": str(self.bin / "lpinfo"),
            "FIHRI_PRINTER_LPSTAT": str(self.bin / "lpstat"),
            "FIHRI_PRINTER_LPADMIN": str(self.bin / "lpadmin"),
            "FIHRI_PRINTER_APT_GET": str(self.bin / "apt-get"),
            "FIHRI_PRINTER_APT_CACHE": str(self.bin / "apt-cache"),
            "FIHRI_PRINTER_DYMO_DRIVER": str(self.driver),
            "FIHRI_PRINTER_PPD_DIR": str(self.ppd),
            "FIHRI_TEST_NOTIFY_FILE": str(self.notifications),
        })
        return result

    def run_setup(self, arg, uri=URI_450, env=None):
        return subprocess.run([str(SCRIPT), arg], env=env or self.env(uri),
                              text=True, capture_output=True, timeout=20)

    def test_dymo_recommendation_is_correct(self):
        command = "FIHRI_PRINTER_SETUP_LIBRARY_ONLY=1; source \"$1\"; suggest_pkg_for \"$2\""
        result = subprocess.run(["bash", "-c", command, "_", str(SCRIPT),
                                 "DYMO LabelWriter 450 Turbo"],
                                text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.strip(), "printer-driver-dymo")

    def test_detection_uses_privileged_usb_fallback(self):
        env = self.env()
        env["FIHRI_STUB_NEEDS_PRIVILEGE"] = "1"
        result = self.run_setup("--detect", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("direct " + URI_450, result.stdout)
        self.assertNotIn("none found", result.stdout)

    def test_auto_450_installs_from_stable_and_selects_exact_ppd(self):
        result = self.run_setup("--auto-dymo")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        log = self.log.read_text()
        self.assertIn("apt-get install -y -t stable printer-driver-dymo", log)
        self.assertIn("dymo:0/cups/model/lw450t.ppd", log)
        self.assertIn("-p DYMO-LabelWriter-450-Turbo", log)
        self.assertNotIn("lpadmin -d ", log)
        self.assertEqual(self.queue.read_text(), "DYMO-LabelWriter-450-Turbo")
        self.assertIn("system default unchanged", result.stdout)

    def test_second_hotplug_is_idempotent(self):
        first = self.run_setup("--auto-dymo")
        self.assertEqual(first.returncode, 0)
        before = self.log.read_text().count("lpadmin ")
        second = self.run_setup("--auto-dymo")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(self.log.read_text().count("lpadmin "), before)
        self.assertIn("already configured", second.stdout)

    def test_existing_wrong_driver_queue_is_repaired_in_place(self):
        self.queue.write_text("Apollo-2100")
        self.uri.write_text(URI_450)
        (self.ppd / "Apollo-2100.ppd").write_text('*Product: "(Apollo 2100)"\n')
        self.driver.chmod(0o755)
        result = self.run_setup("--auto-dymo")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        log = self.log.read_text()
        self.assertIn("-p Apollo-2100", log)
        self.assertIn("dymo:0/cups/model/lw450t.ppd", log)
        self.assertIn("REPAIRED", result.stdout)
        self.assertEqual(self.queue.read_text(), "Apollo-2100")
        self.assertIn("DYMO LabelWriter 450 Turbo", (self.ppd / "Apollo-2100.ppd").read_text())
        self.assertNotIn("lpadmin -d ", log)

    def test_unsupported_550_never_guesses_a_ppd(self):
        result = self.run_setup("--auto-dymo", uri=URI_550)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no exact supported DYMO PPD", result.stdout + result.stderr)
        self.assertNotIn("lpadmin ", self.log.read_text())
        self.assertFalse(self.queue.exists())


    def notification_stages(self):
        return [line.split("\t", 1)[0]
                for line in self.notifications.read_text().splitlines()]

    def test_notification_progress_is_complete_and_secret_free(self):
        result = self.run_setup("--auto-dymo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.notification_stages(),
                         ["detected", "searching", "installing", "configuring", "ready"])
        text = self.notifications.read_text()
        self.assertIn("DYMO LabelWriter 450 Turbo", text)
        self.assertNotIn("TEST450", text)
        self.assertNotIn("usb://", text)

    def test_already_ready_reconnect_does_not_reinstall(self):
        self.queue.write_text("Apollo-2100")
        self.uri.write_text(URI_450)
        (self.ppd / "Apollo-2100.ppd").write_text(
            '*Product: "(DYMO LabelWriter 450 Turbo)"\n')
        self.driver.chmod(0o755)
        result = self.run_setup("--auto-dymo")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.notification_stages(), ["detected", "already-ready"])
        self.assertNotIn("apt-get install", self.log.read_text())
        self.assertNotIn("lpadmin ", self.log.read_text())

    def test_unsupported_model_notifies_failure_without_changes(self):
        self.driver.chmod(0o755)
        result = self.run_setup("--auto-dymo", uri=URI_550)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.notification_stages(),
                         ["detected", "searching", "unsupported"])
        self.assertNotIn("TEST550", self.notifications.read_text())
        self.assertNotIn("lpadmin ", self.log.read_text())


    def test_notification_failure_does_not_block_setup(self):
        script = """FIHRI_PRINTER_SETUP_LIBRARY_ONLY=1
FIHRI_TEST_NOTIFY_FILE=
FIHRI_PRINTER_NOTIFY_SEND=/bin/false
source \"$1\"
notify_stage ready \"test printer\"
"""
        result = subprocess.run(["bash", "-c", script, "_", str(SCRIPT)],
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_hotplug_retries_delayed_cups_discovery(self):
        self.driver.chmod(0o755)
        counter = self.base / "lpinfo-count"
        stub = self.bin / "lpinfo"
        stub.write_text("""#!/bin/bash
n=0
[ ! -f \"$FIHRI_TEST_DISCOVERY_COUNT\" ] || n=$(cat \"$FIHRI_TEST_DISCOVERY_COUNT\")
n=$((n+1))
printf '%s' \"$n\" > \"$FIHRI_TEST_DISCOVERY_COUNT\"
if [ \"$n\" -lt 2 ]; then exit 0; fi
printf 'direct %s\\n' \"$FIHRI_STUB_URI\"
""")
        stub.chmod(0o755)
        env = self.env()
        env["FIHRI_PRINTER_DISCOVERY_DELAY"] = "0"
        env["FIHRI_TEST_DISCOVERY_COUNT"] = str(counter)
        result = subprocess.run([str(SCRIPT), "--auto-dymo", "--retry-discovery"],
                                env=env, text=True, capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(counter.read_text(), "2")
        self.assertIn("ready", self.notification_stages())

    def test_hotplug_is_async_and_vendor_scoped(self):
        root = ROOT / "fihri-printer-setup"
        rules = (root / "usr/lib/udev/rules.d/99-fihri-dymo.rules").read_text()
        unit = (root / "usr/lib/systemd/system/fihri-printer-hotplug.service").read_text()
        self.assertIn('ATTR{idVendor}=="0922"', rules)
        self.assertIn("SYSTEMD_WANTS", rules)
        self.assertNotIn("RUN+=", rules)
        self.assertIn("ExecStart=/usr/bin/fihri-printer-setup --auto-dymo --retry-discovery", unit)
        self.assertIn("TimeoutStartSec=420", unit)


if __name__ == "__main__":
    unittest.main(verbosity=2)
