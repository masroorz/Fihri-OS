fihri-printer-setup (1.1.2) stable; urgency=medium

  * Notify the active graphical user at detection, search, install,
    configuration, ready, and failure stages of automatic DYMO setup.
  * Keep notifications free of USB URIs and serial numbers.
  * Make desktop notification failure non-fatal to driver installation.
  * Retry delayed CUPS USB discovery after a DYMO hotplug event.
  * Add --notify-test for validating the active desktop notification path.

 -- Fihri OS packaging <support@abisinaai.com>  Wed, 30 Dec 2026 16:00:00 +0000

fihri-printer-setup (1.1.1) stable; urgency=medium

  * Repair an existing queue that points to a DYMO URI with the wrong PPD.
  * Preserve the existing queue name and system default during repair.
  * Wait for the active dpkg lock before the post-install hotplug sweep.

 -- Fihri OS packaging <support@abisinaai.com>  Wed, 30 Dec 2026 15:20:00 +0000

fihri-printer-setup (1.1.0) stable; urgency=medium

  * Correct DYMO mapping to printer-driver-dymo.
  * Detect USB printers when unprivileged lpinfo is forbidden.
  * Preserve CLI arguments through sudo re-exec.
  * Add asynchronous DYMO USB hotplug setup and already-connected sweep.
  * Install the driver from the Fihri stable suite and match exact PPDs.
  * Create idempotent queues without changing the default destination.

 -- Fihri OS packaging <support@abisinaai.com>  Wed, 30 Dec 2026 15:00:00 +0000
