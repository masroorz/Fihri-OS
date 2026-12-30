# DYMO printer support for Fihri OS

This directory is the self-contained source and validation area for DYMO
support. Build products stay in `out/`; nothing is dumped into the repository
root or an unrelated source module.

## Supported driver source

`upstream/1.4.0-12build2/` contains the GPL-2+ source corresponding to Ubuntu
Noble's `printer-driver-dymo` binary. The CUPS dynamic driver explicitly lists
LabelWriter 300/310/315/320/330/400/450 variants, 4XL, SE450, LabelManager and
LabelPoint models. LabelWriter 550/550 Turbo/5XL support is **not claimed**:
unknown models fail closed instead of receiving an incompatible PPD.

## Fihri integration

`fihri-printer-setup/` builds `fihri-printer-setup 1.1.2`. It corrects the old
DYMO package mapping, handles CUPS USB permission restrictions, and installs
an asynchronous vendor-specific udev/systemd hotplug path. The service installs
`printer-driver-dymo` from Fihri's signed `stable` suite, selects an exact model
match, and creates an idempotent CUPS queue without changing the default
printer. It never runs apt from a udev process and never guesses an unsupported
model. Existing queues and the DYMO driver are left in place if the Fihri
integration package is removed.

The active graphical user receives best-effort notifications for detection,
driver search, installation, configuration, readiness, and failure. Messages
contain only the model, never USB URIs or serial numbers. Notification failure
never stops setup. `--notify-test` verifies delivery without changing printer
state; hotplug setup retries delayed CUPS discovery up to eight times.


## Validate and build

Run from this directory:

```sh
python3 tests/test_printer_setup.py
bash -n fihri-printer-setup/usr/bin/fihri-printer-setup
./tests/build-package.sh
```

For a physical print test, use CUPS's test-page action only after the operator
confirms that consuming one label is acceptable. Queue creation alone does not
print anything.

To test desktop delivery without changing printer state:

```sh
sudo fihri-printer-setup --notify-test
```
