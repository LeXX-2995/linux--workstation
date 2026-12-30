# Linux workstation

Reproducible, deliberately minimal Ubuntu 26.04 LTS workstation for .NET development.

## Supported hardware

- Profile `elitebook`: HP EliteBook 840 G10 (Intel Raptor Lake, amd64; base and MAUI debugging validated on a real workstation).
- Profile `thinkpad-p14s`: Lenovo ThinkPad P14s Gen 6 AMD (Ryzen AI 9 HX PRO 370 / Radeon 890M, amd64; pending real-hardware validation). All profiles use the current Ubuntu OEM kernel family with a Generic fallback. The P14s uses AMD microcode and Mesa graphics without Intel media drivers or thermald.
- Profile `thinkpad-x1-yoga-g8`: Lenovo ThinkPad X1 Yoga Gen 8 (Intel Core i7-1365U / Iris Xe, 14-inch touchscreen convertible, 32 GB RAM, 512 GB SSD, LTE; pending hardware validation). Adds ModemManager and IIO sensor integration only on this profile. Android emulator installation and KVM setup are disabled; Android SDK and MAUI remain available for physical devices. Claude Desktop and its APT repository, Node.js and its bundled npm/npx, and the local PostgreSQL server are also skipped. LTE modem support, any vendor-required FCC unlock, SIM/APN setup, touchscreen, rotation, tablet mode and pen must be verified on the actual machine.
- Profile `thinkpad-p1-g5`: Lenovo ThinkPad P1 Gen 5 (Core i7-12800H / Intel Iris Xe / NVIDIA GeForce RTX 3070 Ti Laptop, AX211 Wi-Fi/Bluetooth, Goodix MOC 27c6:6594; internal graphics and s2idle validated, external monitors and docks pending validation). Full development stack; enables the tested NVIDIA S0ix option and installs the Ubuntu driver-selection utility, with NVIDIA driver installation performed separately after the first OEM-kernel boot.
- Ubuntu Server 26.04.1 LTS amd64, installed normally on the target machine.
- OEM kernel `linux-oem-7.3` plus Ubuntu Generic fallback; keep Secure Boot and the existing boot settings.
- Plasma Wayland with SDDM, NetworkManager, PipeWire, KWallet, fingerprint authentication, printing and scanning, and the individually approved applications.

This is a post-install configurator, **not** a disk partitioner, ISO builder or unattended OS installer. It does not erase drives, change Secure Boot, reboot automatically, or import secrets.

## Clean installation

1. Confirm the correct target disk in the Ubuntu Server installer. Existing data on the chosen disk is erased if you choose to use the entire disk. Keep any SSH/key backups outside that disk and accessible.
2. Boot in UEFI mode, keep Secure Boot as it is, install the standard Ubuntu Server system. Use a regular sudo-capable user (e.g. `lexx`). Do not select optional featured server snaps. Arrange working internet access; Ethernet or USB tethering is useful if Wi-Fi is not available in the installer.
3. Reboot, remove the installation USB and log in locally. This repository is public; no GitHub authentication is needed for an HTTPS checkout.
4. Install the minimal approved checkout tools if needed and clone the repository:

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends git openssh-client ca-certificates
git clone https://github.com/LeXX-2995/linux--workstation.git ~/linux--workstation
cd ~/linux--workstation
```

If using SSH instead of HTTPS, follow GitHub's official host-key verification process. Do not disable host-key checking or put access tokens in shell commands. A local copy of this repository can also be transferred from a USB drive if needed; no application data or keys should be included.

## Recommended first deployment

Install the base system first:

```bash
bash bootstrap.sh --base-only
```

The script uses sudo, installs only the approved bootstrap packages, invokes Ansible syntax validation, simulates the selected official Ubuntu package install without removals, then applies the roles. It logs to `/var/log/linux-workstation-bootstrap.log`.

**After the base stage succeeds**, reboot manually:

```bash
sudo reboot
```

In Plasma, check network connectivity, the session type and the OEM kernel:

```bash
uname -r
echo "$XDG_SESSION_TYPE"
nmcli general status
nmcli device status
powerprofilesctl get
```

On the EliteBook, the base stage also disables the obsolete systemd-networkd boot wait if no local or Netplan-generated networkd interface configuration remains. It leaves NetworkManager's wait-online service and the running network untouched.

Plasma should report `wayland`. Verify Wi-Fi, sound and the login screen. The Generic kernel remains available in GRUB's advanced options.

Install all approved developer and everyday applications from Konsole:

```bash
cd ~/linux--workstation
bash bootstrap.sh --apps-only
```

Alternatively, `bash bootstrap.sh` applies **all** roles in one run; the two-stage approach is preferable for a first deployment because desktop access does not wait for SDK and IDE downloads.

## Local PostgreSQL 18

The EliteBook, ThinkPad P14s and ThinkPad P1 Gen 5 profiles install PostgreSQL 18 during the normal or apps-only deployment. The X1 Yoga profile installs client tools only, including when the server role is selected explicitly. To apply just the server role on an enabled profile:

```bash
bash bootstrap.sh --profile thinkpad-p14s --tags postgresql_server
```

The role is excluded from base-only deployments and disabled on X1 Yoga. It uses Ubuntu's PostgreSQL 18 packages, enables automatic startup of cluster 18/main, and restricts listening to localhost on port 5432. It creates a login role matching the desktop user with CREATEDB but without superuser or role-administration privileges, and a same-named database. Existing databases and passwords are preserved. The role verifies both socket and TCP connections without password prompts. For DataGrip, use 127.0.0.1:5432 and the desktop username as both user and initial database, leaving the password empty.

The local TCP trust rule is limited to the development role and IPv4 loopback: **any local process can impersonate that role**. Use this only on a trusted personal development workstation, never on a shared or production server. Prefer peer authentication over the local Unix socket for CLI tools. Do not point agents or tests at production; use separate disposable databases for each project. Test connectivity with `PGCONNECT_TIMEOUT=5 psql -X -w -d "$USER" -c 'SELECT current_user'` before attempting migrations.

## Other deployment options

```bash
bash bootstrap.sh --syntax-check
bash bootstrap.sh --list-tags
bash bootstrap.sh --tags dotnet,android
bash bootstrap.sh --tags ide
bash bootstrap.sh --tags daily_apps
bash bootstrap.sh --tags opencloud
bash bootstrap.sh --tags wallpapers
bash bootstrap.sh --tags wireguard
bash bootstrap.sh --tags printing
bash bootstrap.sh --tags wallet
bash bootstrap.sh --tags deb_installer
```

When necessary, choose the target user explicitly with `--user lexx` and hardware profile with `--profile elitebook` (the default), `--profile thinkpad-p14s`, `--profile thinkpad-x1-yoga-g8` or `--profile thinkpad-p1-g5`. On a ThinkPad pass the profile explicitly for every invocation:

```bash
bash bootstrap.sh --profile thinkpad-p14s --base-only
# Reboot manually and verify hardware before installing applications.
bash bootstrap.sh --profile thinkpad-p14s --apps-only
```

For the X1 Yoga Gen 8:

```bash
bash bootstrap.sh --profile thinkpad-x1-yoga-g8 --base-only
# Reboot manually and test tablet mode and WWAN.
bash bootstrap.sh --profile thinkpad-x1-yoga-g8 --apps-only
```

Check the modem with `mmcli -L` and `nmcli device status`; check rotation sensors with `monitor-sensor`. Configure mobile broadband in NetworkManager after verifying modem support. No automatic FCC unlock, APN, SIM PIN, or custom power tuning is applied.

Before relying on the ThinkPad P14s profile, validate AMD graphics and video acceleration, Wi-Fi/Bluetooth, audio, fingerprint/password login, suspend and battery drain, and the USB-C dock/external display. No kernel parameters, NPU software or hardware-specific power tuning are applied.

### ThinkPad P1 Gen 5: hybrid graphics

Before installing Ubuntu, keep UEFI and the existing Secure Boot setting. Use Hybrid Graphics in the firmware (Config → Display → Graphic Devices) instead of Discrete Graphics. The standard Intel graphics, firmware, thermald and fingerprint roles remain in use. The only NVIDIA power override is the tested S0ix option. No forced sleep mode, CUDA toolkit or NVIDIA driver branch is configured by the bootstrap.

```bash
bash bootstrap.sh --profile thinkpad-p1-g5 --base-only
sudo reboot
```

After reboot, confirm the OEM kernel, display session, both GPUs and Secure Boot state before installing a driver:

```bash
uname -r
echo "$XDG_SESSION_TYPE"
lspci -nnk | grep -EA3 'VGA|3D|Display'
mokutil --sb-state
ubuntu-drivers devices
```

Use Ubuntu's recommended desktop NVIDIA driver rather than a vendor runfile, PPA or a server GPU driver. With official Ubuntu restricted and updates repositories available, run the following in a local terminal once the recommended driver has been reviewed:

```bash
sudo ubuntu-drivers install --recommended
sudo reboot
```

If the package installation requires MOK enrollment for Secure Boot, complete the enrollment at the next boot; do not disable Secure Boot. Keep the generic kernel as a recovery option. Driver selection and installation are a separate, manual step because the recommended driver and matching signed/prebuilt or DKMS modules depend on the running kernel and available packages. Do not assume the generic fallback already has a working NVIDIA module. If the driver cannot be installed for the OEM kernel, stop and inspect package availability rather than forcing a driver or removing the fallback kernel.

```bash
nvidia-smi
lspci -nnk | grep -EA3 'VGA|3D|Display'
cat /sys/power/mem_sleep
powerprofilesctl list
fprintd-enroll
fprintd-verify
```

Validate the internal display, external HDMI/USB-C monitors and dock, GPU offload, idle battery drain and repeated automatic suspend/resume. The firmware advertises S0 low-power idle rather than S3; do not force deep sleep. The Goodix fingerprint reader is listed by upstream libfprint, but enrollment and password fallback must be tested locally.

#### NVIDIA S0ix power management

Only the P1 profile enables `NVreg_EnableS0ixPowerManagement=1` in
`/etc/modprobe.d/99-workstation-nvidia-s0ix.conf`. The graphics role updates
initramfs for installed kernels when this file changes. It does not change
PRIME mode, Runtime D3 settings or NVIDIA suspend services, and does not
reboot automatically.

On the tested P1 (OEM 7.3.0-1008, NVIDIA 620.85.02, PRIME on-demand,
s2idle), the Intel PMC S0ix counter advanced by about 4 h 56 min during a
4 h 56 min suspend. Average battery drain was approximately 1.69 W over
the 4 h 58 min measurement interval, compared to approximately 2.74 W
during an earlier 30-minute test without this option. These are individual
measurements, not guaranteed battery performance. External displays and
docks have not yet been tested.

To apply the graphics role on an existing P1 installation:

```bash
bash bootstrap.sh --profile thinkpad-p1-g5 --tags graphics
# Reboot manually if the configuration changed.
```

After reboot, verify the NVIDIA S0ix setting and compare the Intel PMC
counter before and after suspend:

```bash
cat /proc/driver/nvidia/gpus/0000:01:00.0/power
grep -i S0ix /proc/driver/nvidia/params
sudo cat /sys/kernel/debug/pmc_core/slp_s0_residency_usec
```

If a driver update causes a regression, temporarily remove the managed
configuration, rebuild initramfs and reboot to test the previous default:

```bash
sudo rm /etc/modprobe.d/99-workstation-nvidia-s0ix.conf
sudo update-initramfs -u -k all
sudo reboot
```

The graphics role will restore the option if it is run again on the P1
profile; avoid reapplying it until the regression is understood. If an
initramfs update fails, resolve the error and rerun
`sudo update-initramfs -u -k all` before rebooting.

Once the base and graphics are verified:

```bash
bash bootstrap.sh --profile thinkpad-p1-g5 --apps-only
```

Use `bash bootstrap.sh --help` for available options. Run Android after .NET, and app roles after the base system. Re-run failed roles using the same command after fixing the error. Do not run directly in the installer environment or on Fedora.

## First-login checks and remaining manual tasks

- Wallpapers: the base stage installs the native TraceIQ Plasma wallpaper package into `/usr/share/wallpapers/TraceIQ/`. Original light and dark PNGs are included at 3840×2400 (16:10) and 3840×2160 (16:9). Select TraceIQ in Plasma's wallpaper settings on each display and choose the light/dark mode there. Plasma selects an appropriate image for the screen. No additional packages, services or user configuration changes are needed. TraceIQ logos remain the property of their respective owners.

- Local DEB files: Dolphin opens the approved terminal installer in Konsole, which runs sudo and APT with normal confirmation. The installer tab closes on success and waits for Enter on failure so the diagnostic output remains visible. Only install packages from trusted sources. The role does not install GDebi, PackageKit or Discover.
- Emoji: Plasma explicitly installs `fonts-noto-color-emoji` on all profiles. After adding the font to an existing installation, run `fc-cache -f` as the desktop user and fully restart applications that were already running. Verify with `fc-match emoji`.
- GTK integration: Plasma installs the Breeze GTK theme and KDE GTK configuration module and sets the desktop user's GTK window buttons to minimize, maximize and close. Fully restart Chrome, VS Code and other affected applications after applying the role. A logout/login enables the newly installed integration module.
- KWallet: log out and back in after installing the wallet role, then let Plasma create or unlock the encrypted wallet. Use the login password if automatic unlocking is desired; fingerprint-only login may require manual wallet unlock. Do not use an empty wallet password.
- Fingerprint: run `fprintd-enroll`, then `fprintd-verify` as the desktop user. Test password fallback, sudo, PolicyKit, SDDM and screen lock. KWallet may still request a password after fingerprint-only login.
- Check `dotnet --list-sdks` and `dotnet workload list`; on Node.js-enabled profiles, also check `node --version` and `npm --version`. SDK 8.0.428 and 10.0.400 and MAUI workload set 10.0.405.2 are pinned.
- All profiles persist and apply the inotify limits `fs.inotify.max_user_watches = 1048576` and `fs.inotify.max_user_instances = 1024` via `/etc/sysctl.d/99-workstation-inotify.conf`. This supports IDEs and file synchronization tools without a reboot. Verify with `sysctl fs.inotify`.
- All profiles install Ubuntu's `postgresql-client` package for `psql`, `pg_dump`, `pg_restore` and related client tools. No PostgreSQL server is installed by this role. Verify with `psql --version` and `pg_dump --version`.
- The Android SDK lives at `~/Android/Sdk` and remains user-owned. OpenJDK 17 is installed system-wide from Ubuntu's `openjdk-17-jdk-headless` package at `/usr/lib/jvm/java-17-openjdk-amd64` and receives updates through APT. The legacy `~/Android/jdk` path is a compatibility symlink; migration preserves the old JDK as `~/Android/jdk.before-system`. Close IDEs and any running emulator before re-running `bash bootstrap.sh --tags android` to migrate, then log out and back in to refresh the session environment. Command-line tools 19.0 and 24.0 are installed for compatibility with the MAUI extension; 24.0 is selected for the shell and, where enabled, AVD setup. The X1 Yoga profile skips the emulator package, system image, AVD creation and configuration, emulator PATH entry, KVM setup and emulator checks. VS Code's automatic Android setup can independently install emulator components and add `MAUI_Emulator_API_36`; avoid that automatic emulator setup on the X1 Yoga if it is not needed. If an unwanted AVD already exists, stop it and manually remove that AVD and its API 36 system image, not the API 36 compilation platform. The role never deletes user AVDs. On emulator-enabled profiles, the AVD `Zebra_TC15` uses Android 11 / API 30, x86_64, 720×1600, 280 dpi, 4 GiB RAM, four vCPUs and physical keyboard input (`hw.keyboard=yes`). Log out/in after KVM group changes before running `emulator -accel-check` or `emulator -avd Zebra_TC15`.
- VS Code is installed without managing extensions or editor preferences. The IDE role sets `"password-store": "kwallet6"` in the user’s `~/.vscode/argv.json` to select the native encrypted KDE Wallet backend explicitly, preserving other runtime arguments and comments. Close VS Code before re-running `bash bootstrap.sh --tags ide` and restart it afterwards. Sign in and use Settings Sync to restore extensions and preferences, including the BuildX setting. For a MAUI project that does not automatically expose Android debugging, select Zebra (on emulator-enabled profiles) or a connected physical Android device in `.NET MAUI: Pick Android Device`, and add a project-local `.vscode/launch.json` configuration with `"type": "maui"` and `"request": "launch"`; do not use the generic CoreCLR launcher. Project files are not modified by this role.
- Rider and DataGrip are installed per user in `~/.local/opt/jetbrains/` with native executable launchers (`bin/rider` and `bin/datagrip`, not the shell scripts) exposed in `~/.local/bin/` and the KDE application menu. Re-running the IDE role updates the managed symlinks and desktop entries in place without reinstalling existing IDEs. They can use their built-in updater without sudo. After migrating from an earlier system-wide installation, close both IDEs and run `bash bootstrap.sh --tags ide`; the role copies the existing pinned installations and leaves the old `/opt/jetbrains` application directories intact for recovery. Log out/in if `~/.local/bin` was newly created and is not yet in PATH. IDE settings remain in their existing user configuration directories.
- OpenCloud Desktop 5.0.0 is installed as the official SHA-256-verified x86_64 AppImage in `/opt/workstation-apps/opencloud/`, with a KDE menu entry and the `opencloud` command. The AppImage uses Ubuntu's `libfuse2t64` library, not AppImageLauncher or the legacy FUSE package. Launch as your regular desktop user and configure your server, account and synchronization folders manually. Updates are deliberate: change the pinned release URL, checksum and executable/link target in the role. No credentials or sync data are imported. The same role builds the official Dolphin KF6 overlay and context-menu plugins plus icons from pinned upstream revisions against Ubuntu's installed libraries. Approved CMake, Qt 6 and KF6 development packages remain installed; temporary build files are removed. Install manifests are kept in the application directory. Restart Dolphin after installation and, if necessary, enable the OpenCloud integration in Dolphin settings. Test sync badges and sharing with a connected account; no KDE processes are restarted automatically.
- Sign in to GitHub, JetBrains, Chrome, ChatGPT, Claude (where enabled), Telegram, Mailspring, Postman and other apps yourself. No account or application data is migrated.
- Import the internal WireGuard configuration into NetworkManager manually. AmneziaVPN and E-IMZO Next are intentionally manual installations; no work GitLab URLs, keys or credentials are committed.
- Add printers in Plasma System Settings and scan documents with Skanpage. CUPS, IPP-over-USB and SANE AirScan are installed; model-specific drivers are added only if needed. Printer sharing is not enabled by the role.
- AnyDesk is installed for outgoing sessions under Wayland. Its incoming sessions require Xorg. No unattended remote-access credentials are configured.

## Recovery

If something fails, first keep the existing local console and inspect:

```bash
sudo tail -n 100 /var/log/linux-workstation-bootstrap.log
```

For a failed GUI login, switch to another VT (Ctrl+Alt+F3), log in with a password, and use:

```bash
sudo journalctl -b -u sddm --no-pager
sudo systemctl set-default multi-user.target
```

The latter changes the next boot target only. After repairing the greeter, set the default back to `graphical.target`.

If the new Netplan renderer prevents connectivity, use a **local console** and inspect the existing YAML. The role leaves the installer YAML untouched and does not apply the new renderer live. To roll back its drop-in, after verifying it is the managed file:

```bash
sudo mv /etc/netplan/99-workstation-network-manager.yaml /root/
sudo systemctl enable systemd-networkd-wait-online.service
sudo netplan generate
sudo netplan apply
```

Do not apply this rollback over a remote-only connection. If the OEM kernel fails, select the retained Generic kernel in GRUB.

To disable fingerprint authentication if it causes problems:

```bash
sudo pam-auth-update --disable fprintd
```

The initial common-auth backup is at `/root/common-auth.before-workstation-fingerprint`. Use password/recovery access if sudo itself is affected.

## Reproducibility and testing

Ubuntu packages use the configured signed repositories and their currently available updates. The developer SDKs and selected upstream application releases are version-pinned; some vendor applications use their official stable/latest channel (Chrome, ChatGPT, Claude, AnyDesk, Telegram and Postman). Rider and DataGrip are pinned only for initial installation; re-running the role preserves existing user installations and their in-app updates. Other system-owned standalone installations need deliberate updates. The script never performs a full distribution upgrade, firmware update or automatic power tuning.

Docker, KDE Connect, KDE PIM/Akonadi, a second office suite, Snap/Flatpak applications and Toolbox are not installed by these roles. Existing packages from the Ubuntu Server installer are not removed automatically.

Static checks were performed on the source YAML and Bash. The Ansible syntax check and APT simulation run on the installed Ubuntu target before configuration. The EliteBook has completed the base deployment and MAUI debugging in Rider and VS Code. The newest role revisions, sleep/energy and peripheral checks, plus the full ThinkPad deployment still require target-hardware validation.
