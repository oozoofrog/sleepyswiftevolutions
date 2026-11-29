---
type: chronicle
date: "2026-11-30"
---

# Running historical Swift compilers

The creator asked to run an old Swift compiler instead of inferring old behaviour, and chose VMPal on eyedisk. swift.org never shipped macOS toolchains for Swift 2.2. Those came with Xcode 7.3. The official Linux toolchains for Ubuntu 14.04 are still downloadable. [Forum answer](https://forums.swift.org/t/broken-links-for-the-macos-swift-2-2-x-toolchains-are-these-still-supported/82477)

Setup on this Mac:

- VMPal 0.38 is in `/Volumes/eyedisk/Applications`. The VM `swift-legacy` runs Fedora 44 arm64 (4 CPU, 4 GB, 30 GB) at `/Volumes/eyedisk/VMs/VMPal/Virtual Machines/swift-legacy.vmpal`. VMPal lists it under "Virtual Machines on eyedisk". If the list is empty, open the `.vmpal` bundle with VMPal. Do not symlink VMPal's default folders. Its account password is in `/Volumes/eyedisk/VMs/VMPal/swift-legacy.password`.
- Download installer images yourself onto eyedisk and use **Choose File…**. VMPal's own download writes a temporary file to the internal disk, and `TMPDIR` does not redirect it.
- Turn on **AI Agents → Allow agent control of this VM**. Run commands with `/Volumes/eyedisk/VMs/VMPal/vmx.py [--admin] '<command>'`, which calls `VMPalMachine --mcp <VM UUID>` with `vmpal_exec` and `vmpal_exec_result`.
- Inside the VM, podman runs `docker.io/library/ubuntu:14.04` as `linux/amd64` through qemu-user-static. The images `swift22` and `swift30` hold the PGP-verified official toolchains. Swift 2.2 also needs `libedit2`. The 2016 signing keys come from keyserver.ubuntu.com, because swift.org's current key list no longer has them.

First use: [SE-0007 compiler runs](../../episodes/SE-0007/research.md)
