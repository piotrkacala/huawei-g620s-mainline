# Mainline Linux on the Huawei Ascend G620S

postmarketOS with Phosh on the msm8916-mainline 6.12 kernel, installed on the internal storage
of a Huawei Ascend G620S-L01 and booting on its own. Huawei's bootloader is bypassed: lk1st
(lk2nd built as a primary bootloader) runs from the `hyp` partition, with DragonBoard 410c
TrustZone firmware in `tz`.

This repository holds what was needed on top of the upstream projects: two lk2nd patches, two
kernel patches, the postmarketOS packages and the build containers. It is a record of a hobby
project from 2026-11-29, tested on one phone. It is not maintained and not submitted upstream.

## How it was made

An AI coding agent (Claude Code) did the technical work: research, reading the stock bootloader
and device trees, writing the device trees, generating the panel drivers, building and writing to
the phone. I set the goal, approved every write to the phone, did the physical steps and checked
the result on the device. I did not review the code line by line.

That is why none of this is sent upstream. postmarketOS does not accept contributions made with
generative AI tools ([AI policy](https://docs.postmarketos.org/policies-and-processes/development/ai-policy.html)),
and the Linux kernel expects the person who signs off a patch to have reviewed all of it
([AI coding assistants](https://kernel.org/doc/html/next/process/coding-assistants.html)).
Please keep that in mind if you build on it.

## Status

Tested on one G620S-L01: board ID 8104 (VB), BOE NT35521 panel, stock EMUI 2.3 on Android 4.4.4
(build `G620S-L01V100R001C09B255`).

Works:

- boot from internal storage without a computer attached;
- display (720×1280) with GPU rendering through freedreno, backlight;
- touch (Synaptics RMI4), clipped to the screen area;
- Phosh with screen rotation (KX023 accelerometer), proximity and light sensor (APDS9930),
  magnetometer (AK09911);
- power and volume keys, vibrator, headset jack detection;
- WiFi on 2.4 GHz (WCN3620) with internet access; Bluetooth adapter up and powered;
- battery and charger reporting (PM8916 linear charger and voltage-mode fuel gauge);
- USB networking (the phone at 172.16.42.1).

A logged-in Phosh session uses about 520 MB of the 962 MB of RAM, with zram swap.

Not working or not tried:

- modem (calls, SMS, mobile data): not attempted;
- cameras, speaker and microphone, Bluetooth pairing: not tested;
- after suspend, USB networking comes back only when the cable is plugged in again;
- the capacitive keys under the screen are not mapped; touches there land on the bottom edge of
  the screen;
- SD card detect (GPIO 38) is unverified;
- stock Android does not start while the DragonBoard firmware is in `tz` and `hyp`.

Other G620S units may differ:

- The panel varies by unit. Huawei's source lists BOE HX8394D, BOE NT35521, CMI OTM1283A and
  Tianma OTM1283A for this platform; only the BOE NT35521 is supported here. On stock Android,
  `/proc/app_info` names the fitted panel without root.
- The lk2nd device tree matches G620S-L01 board IDs 8102 (VA) and 8104 (VB). The G620S-UL00
  (8116, 8117, 8103) and the L02 are not covered.
- The G620S is not the Honor 4X (`cherry`), although some pages treat them as one phone.

## Risks: read before writing anything

You can lose the phone.

- Huawei's fastboot refuses `fastboot boot` and `fastboot flash` even when it reports
  "UNLOCKED". The way in is Qualcomm's emergency download mode (EDL): `adb reboot edl` from stock
  Android, then [edl](https://github.com/bkerler/edl) with the DragonBoard 410c programmer. That
  works only with secure boot off. The test phone accepted the programmer (Sahara reported the
  `PK_HASH` of Qualcomm's default test root).
- Writing `tz` and `hyp` replaces the stock boot chain. Make a full backup over EDL first
  (`edl rl` writes every partition to its own file), read it twice and compare. Stock Android
  starts again once the stock `tz` and `hyp` are written back.
- After that, recovery depends on lk1st starting: its fastboot can write any partition.
  `fastboot oem reboot-edl` does not work with the DragonBoard TrustZone. If lk1st stops
  starting, EDL needs a test point on the board, and where it is on the G620S is not known.
  Test bootloader and display changes with `fastboot boot` of an lk2nd image, which writes
  nothing, before writing `hyp`.
- The test phone's eMMC, made in 2014, returned different data on repeated reads in a few places.

## Boot chain

`sbl1` (Huawei, unchanged) → `tz`: DragonBoard 410c TrustZone, 64-bit → `hyp`: qhypstub with
lk1st bundled → lk1st reads `/extlinux/extlinux.conf` from the ext2 `pmOS_boot` partition
inside `userdata` → Linux 6.12.1-msm8916 with `msm8916-huawei-g620s.dtb`.

The `boot` partition (20 MiB) is not used: the boot image does not fit, and lk1st does not need
it. postmarketOS rewrites `extlinux.conf` itself on kernel upgrades.

To reach lk1st's fastboot, hold Volume Down at power-on, or run
`systemctl reboot --reboot-argument=bootloader` from Linux. Holding Power for about 10 seconds
forces a restart.

## Contents

| Path | What it is |
| --- | --- |
| `lk2nd-patches/` | Device tree for G620S-L01 boards 8102/8104 and the BOE NT35521 panel, for lk2nd tag `23.1` |
| `kernel-patches/` | Device tree and DRM panel driver for the msm8916-mainline kernel `v6.12.1-msm8916` |
| `pmaports/` | `device-huawei-g620s`, `firmware-huawei-g620s` (WiFi/Bluetooth NV file, not included), and the diff that adds the kernel patches to `linux-postmarketos-qcom-msm8916` |
| `docker/` | Build container for lk2nd and qhypstub; pmbootstrap container and its wrapper `pmb.sh` |
| `tools/bootimg_qcdt.py` | Lists the device trees in a stock boot image (Huawei's QCDT holds 424) with board IDs, revision labels and panels, and can extract them; standard library only |

The patches are byte-identical to the ones built for the test phone, so the checksums in the
pmaports diff match. The generated panel drivers keep the generator's `Copyright (c) 2026 FIXME`
placeholder, as the other generated panels in lk2nd and the msm8916-mainline kernel do.

## Rebuilding

In the commands below, `$REPO` is this repository and `$G620S_WORK` a work directory
(default `~/g620s-work`).

### Sources

| Project | Commit | Notes |
| --- | --- | --- |
| [lk2nd](https://github.com/msm8916-mainline/lk2nd) | tag `23.1` (`e9c8b217`) | plus `lk2nd-patches/` |
| [qhypstub](https://github.com/msm8916-mainline/qhypstub) | branch `bundle-aboot` (`19b3ecb`) | |
| [qtestsign](https://github.com/msm8916-mainline/qtestsign) | `0eef3b5` | cloned or linked into the qhypstub directory |
| [linux-mdss-dsi-panel-driver-generator](https://github.com/msm8916-mainline/linux-mdss-dsi-panel-driver-generator) | `28c4df2` (lk2nd), `73eeb11` (kernel) | only to regenerate the panel drivers; newer versions emit an API the 6.12 kernel lacks |
| [pmbootstrap](https://gitlab.postmarketos.org/postmarketOS/pmbootstrap) | tag `3.12.1` | |
| [pmaports](https://gitlab.postmarketos.org/postmarketOS/pmaports) | `a11a5c19c1` | see `pmaports/BASE.txt` |
| [edl](https://github.com/bkerler/edl) | `1cda1a6` | in a virtual environment, dependencies pinned to its `uv.lock` |

### Firmware that is not included

- `tz.mbn` from Linaro's `dragonboard410c_bootloader_emmc_android-88.zip` (rescue 17.09), SHA-256
  `8d2a0cf01e3b0c7ca257333df1adc96d85a4ccda773c8258b8d7395257008171`.
- The EDL programmer `prog_emmc_firehose_8916.mbn` from
  `linux-board-support-package-r1034.2.1.zip`, SHA-256
  `d80f7bbedf895096c912782ed88bb37cf80418a22187b16143f4bbd25e2b6eb2`.
- Linaro's release server is gone; both zips were taken from Wayback Machine copies of Linaro's
  S3 bucket.
- The WiFi/Bluetooth NV file is Huawei's. Take it from the `system` partition of your own backup,
  read-only:

  ```shell
  debugfs -R 'dump /etc/wifi/WCNSS_hw_wlan_nv_g620s_l01_vb.bin WCNSS_qcom_wlan_nv.bin' system.bin
  sha256sum WCNSS_qcom_wlan_nv.bin
  # a673f781991a531f828295b554680c0f7c951290a94acfdea7b1b7e240de2491
  ```

  All G620S variants in the stock image (L01/L02/L03 VB, UL VC) ship this same file. The WCNSS
  firmware itself is read from the phone's `modem` partition at boot by `msm-firmware-loader`.

### Bootloader: lk1st in `hyp`

```shell
docker build -t g620s-build:2 -f $REPO/docker/Dockerfile $REPO/docker
# every build below runs as:
docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $G620S_WORK:/w -w /w/<dir> g620s-build:2 <command>

# in lk2nd:
git checkout 23.1 && git am $REPO/lk2nd-patches/*.patch
make -j8 TOOLCHAIN_PREFIX=arm-none-eabi- lk1st-msm8916 \
    LK2ND_BUNDLE_DTB=msm8916-huawei-g620s-l01.dtb \
    LK2ND_DISPLAY=boe_nt35521_5_720p_video

# in qhypstub, with qtestsign linked as ./qtestsign:
make CROSS_COMPILE=aarch64-linux-gnu- \
    BUNDLE_ABOOT=../lk2nd/build-lk1st-msm8916/lk.bin qhypstub-test-signed.mbn
```

Add `LK2ND_FORCE_FASTBOOT=1` to keep lk1st in its fastboot menu at every start; that is useful
until a system is installed.

Test an lk2nd image from RAM before writing `hyp`:

```shell
make -j8 TOOLCHAIN_PREFIX=arm-none-eabi- lk2nd-msm8916 \
    LK2ND_BUNDLE_DTB=msm8916-huawei-g620s-l01.dtb \
    LK2ND_DISPLAY=boe_nt35521_5_720p_video LK2ND_FORCE_FASTBOOT=1
fastboot boot build-lk2nd-msm8916/lk2nd.img    # writes nothing; hold Power to get out
```

The first write, with stock Android still installed, goes through EDL, after the full backup:
`adb reboot edl`, then `edl w tz tz.mbn` and `edl w hyp qhypstub-test-signed.mbn`. Read each
partition back with `edl r` and compare. Later updates go through lk1st or a RAM-started lk2nd:

```shell
fastboot flash hyp qhypstub-test-signed.mbn
fastboot reboot
fastboot getvar lk2nd:version                    # confirms the new build is running
```

### Kernel and postmarketOS

`docker/Dockerfile.pmbootstrap` and `docker/pmb.sh` run pmbootstrap in a privileged container
as user `pmos`, with passwordless `sudo` inside. `pmb.sh` mounts the host's `/dev`, which
`pmbootstrap install` needs for loop-device partitions. The container is no stronger isolation
than running pmbootstrap with `sudo` on the host, and it registers a `binfmt_misc` handler in the
host kernel.

```shell
docker build -t g620s-pmos:1 -f $REPO/docker/Dockerfile.pmbootstrap $REPO/docker
git clone --branch 3.12.1 https://gitlab.postmarketos.org/postmarketOS/pmbootstrap.git $G620S_WORK/pmbootstrap
mkdir -p $G620S_WORK/pmos-work $G620S_WORK/pmos-config $G620S_WORK/pmos-out
$REPO/docker/pmb.sh init
```

Settings used: device `huawei-g620s`, UI `phosh`, channel edge, `ssh_keys = True` with
`ssh_key_glob = ~/ssh-keys/*.pub`. `pmb.sh` mounts only the key named in `G620S_SSH_KEY` at that
path, so no other key of the host reaches the image.

`pmbootstrap init` clones pmaports. Put the port into it:

```shell
cd $G620S_WORK/pmos-work/cache_git/pmaports
git checkout a11a5c19c12fd7b71a2f561e8beede98298019ca
git apply $REPO/pmaports/linux-postmarketos-qcom-msm8916.diff
cp $REPO/kernel-patches/*.patch device/testing/linux-postmarketos-qcom-msm8916/
cp -r $REPO/pmaports/device-huawei-g620s $REPO/pmaports/firmware-huawei-g620s device/testing/
cp <path>/WCNSS_qcom_wlan_nv.bin device/testing/firmware-huawei-g620s/
```

The diff adds both kernel patches to the package and enables
`CONFIG_DRM_PANEL_HUAWEI_BOE_NT35521_5=m`. The PM8916 charger and fuel gauge drivers the device
tree relies on are already modules in the package config.

```shell
$REPO/docker/pmb.sh checksum device-huawei-g620s linux-postmarketos-qcom-msm8916
$REPO/docker/pmb.sh -y install --password <numeric password>
# boot image: pmos-work/chroot_rootfs_huawei-g620s/boot/boot.img
# rootfs:     pmos-work/chroot_native/home/pmos/rootfs/huawei-g620s.img (sparse)
fastboot boot boot.img                           # from lk1st; writes nothing
fastboot flash userdata huawei-g620s.img         # install
```

Phosh's lock screen opens with a numeric keypad, so a numeric password is the easiest to type.

**Pin the kernel.** postmarketOS's own `linux-postmarketos-qcom-msm8916` has no G620S device
tree. Once the phone is online, `apk upgrade` replaces the local kernel as soon as a higher
package release appears. Pin the installed one on the phone:

```shell
apk add linux-postmarketos-qcom-msm8916=6.12.1-r11
```

To test a kernel or device tree change without writing anything, build the boot image in the
same rootfs chroot that produced the installed image, so its UUIDs match the phone, and start it
from RAM:

```shell
$REPO/docker/pmb.sh build --force linux-postmarketos-qcom-msm8916   # after checksum and pkgrel bump
$REPO/docker/pmb.sh chroot -r -- apk add -u --no-network linux-postmarketos-qcom-msm8916 device-huawei-g620s
$REPO/docker/pmb.sh chroot -r -- mkinitfs                           # skipped by the apk trigger
# then on the phone: systemctl reboot --reboot-argument=bootloader
fastboot boot pmos-work/chroot_rootfs_huawei-g620s/boot/boot.img
```

Once it works, install it without reflashing: copy the new
`pmos-work/packages/edge/aarch64/linux-postmarketos-qcom-msm8916-<version>.apk` to the phone,
run `apk add` on that file there, and pin that version. The image trusts pmbootstrap's local
signing key, so no network is needed.

## Notes for porters

- **Panel brightness in lk2nd.** The stock on-sequence sets DCS brightness to 0 and leaves the
  rest to Android's kernel, so the screen stayed dark after DSI came up. The lk2nd panel ends
  with a brightness command of 250. The Huawei G7 had the same problem.
- **USB.** `pm8916_usbin`, the PMIC's VBUS detection, is disabled in `pm8916.dtsi`; without VBUS
  the phone did not show up on USB. The final device tree reports VBUS through the charger's
  extcon, which uses the same interrupt.
- **Touch.** The controller reports y up to 1900, but the display covers 0–1756; the rest is the
  capacitive keys. `syna,clip-y-high = <1756>` keeps touches where they are tapped.
- **Accelerometer mount matrix.** The convention in the kernel's mount-matrix document gave an
  upside-down screen under Phosh. `iio-sensor-proxy`, which drives rotation, reads the gravity
  vector; in that convention this phone needs `diag(1, 1, -1)`. Test a mount matrix against the
  program that consumes it.
- **Battery.** The stock device tree describes three 2000 mAh cells told apart by the battery ID
  resistor. The test phone read about 10 kΩ, the ATL cell, whose OCV table from the stock device
  tree is used. Charging is limited below stock (4.30 V and about 630 mA instead of 4.38 V and
  1.44 A), because the cells are old and Linux does no thermal mitigation here.
- **WiFi NV file.** `msm-firmware-loader` replaces the firmware path at boot and links only what
  existed then, so a file added later is not seen until a reboot.

## Credits

Built on [msm8916-mainline](https://github.com/msm8916-mainline) (lk2nd, qhypstub, qtestsign, the
kernel fork and the panel driver generator) and [postmarketOS](https://postmarketos.org). The
device tree and device package start from the Huawei Ascend G7 port, the battery description
from the Huawei Y635, and the route around Huawei's bootloader is the one documented for the G7.
Firmware from Linaro's DragonBoard 410c releases; EDL access with
[edl](https://github.com/bkerler/edl).

## License

- `docker/`, `tools/` and this README: MIT, see [LICENSE](LICENSE).
- `kernel-patches/`: GPL-2.0-only, like the kernel.
- `lk2nd-patches/`: the license in each new file's SPDX header (BSD-3-Clause for the device tree,
  GPL-2.0-only for the panel).
- `pmaports/`: GPL-3.0, like pmaports, from which these files are derived.
