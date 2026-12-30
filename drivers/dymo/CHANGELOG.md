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
