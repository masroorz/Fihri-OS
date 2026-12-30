fihri-printer-setup (1.1.0) stable; urgency=medium

  * Correct DYMO mapping to printer-driver-dymo.
  * Detect USB printers when unprivileged lpinfo is forbidden.
  * Preserve CLI arguments through sudo re-exec.
  * Add asynchronous DYMO USB hotplug setup and already-connected sweep.
  * Install the driver from the Fihri stable suite and match exact PPDs.
  * Create idempotent queues without changing the default destination.

 -- Fihri OS packaging <support@abisinaai.com>  Wed, 30 Dec 2026 15:00:00 +0000
