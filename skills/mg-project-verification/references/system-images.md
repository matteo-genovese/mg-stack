# System images and Linux ISOs

Read this only for image/build/boot/install verification. Determine the actual distribution, build system, target architecture and requested behavior from the repository. Do not assume Arch, a particular ISO builder, QEMU flags, or an installer.

Keep these layers distinct and exercise the layers affected by the task:

- **Build:** run the repository's build procedure; retain the source revision, configuration, toolchain and build logs. Identify the produced image by path and checksum. Building an existing artifact or inspecting an old image is not verification of the current source.
- **Boot/live environment:** use the project's supported VM harness or derive one from its documented requirements. Attach the actual image under test; record architecture, firmware and relevant VM configuration. Capture a serial log when supported or inspect the console. Assert an observable usable state and the requested behavior; a running VM process alone is insufficient.
- **Installation/persistence:** when installation is in scope, install only onto a disposable virtual disk owned by the run. Boot that disk without the ISO attached and check the requested installed-system behavior and persistence. A working live session does not establish successful installation.

Test BIOS, UEFI, Secure Boot, architectures, network behavior, or hardware variants only when required by the change or project support contract. Record what ran and what remains unverified. VM results cannot establish compatibility with physical hardware that was not exercised.

Use isolated output directories, guest disks, ports and state for concurrent runs. Never attach a host block device or write to a physical disk as an implicit verification step. Follow existing authorization for privilege, host configuration changes and external effects. Missing virtualization, firmware or permissions is a documented blocker, not permission to alter the host or silently skip the boot test.

Bound build/boot waits, preserve failure logs, and clean up only the VMs, mounts and scratch disks owned by the run. Keep build and boot evidence outside disposable state so teardown cannot erase it.
