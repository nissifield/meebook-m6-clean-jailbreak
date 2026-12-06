# Meebook M6 — Firmware, Prior Art & REA Tooling Research

> **Evidence boundary:** Every item below is compiled from public documentation and sibling RK3566 Meebook projects (M6C, E6, Q78) prior to connecting a physical M6. All hardware/firmware properties must be verified on the target M6 via [`scripts/recon.sh`](../scripts/recon.sh) before any write operation.

---

## 1. Platform & Firmware Characteristics (RK3566 / Haoqing Android 11)

Sibling Haoqing RK3566 e-readers share these architectural traits:

- **SoC / OS:** Rockchip RK3566 (`ro.board.platform=rk356x`), Android 11 (SDK 30), Linux 4.19 Rockchip baseline, Rockchip EBC (`ebc-dev`) + vendor `hwcomposer.rk30board.so`.
- **Partition scheme:** A/B slots (`boot_a` / `boot_b`) + dynamic logical partitions inside physical `super` (`system`, `vendor`, `product`, `system_ext`, `odm`).
- **Irreplaceable `waveform` partition:** Panel-specific E-Ink waveform calibration lives in the first 32 MiB of eMMC alongside GPT, `idbloader`, `security`, and `uboot`. Always dump `LBA 0..65536` before any flashing.
- **Bootloader / AVB behavior:**
  - Sibling units commonly ship with `ro.boot.flash.locked=0` and `ro.boot.verifiedbootstate=orange`, allowing unsigned/Magisk-patched boot images to boot on an A/B slot.
  - Rockchip's `fastboot getvar unlocked` may still report `no` (tracking efuse secure-boot rather than flash-lock), and Haoqing strips `PersistentDataBlockService` / `frp` (so a missing UI "OEM Unlocking" toggle is typically moot).
  - Never run `fastboot getvar all` blindly on Rockchip U-Boot (single `fastboot getvar <name>` calls are safer on some builds).
- **Rockchip 32 MiB readback limit (`RKUSB_READ_LIMIT_ADDR`):**
  - Rockchip U-Boot/MaskROM blocks `rkdeveloptool rl` reads past 32 MiB (`65536` sectors), returning `0xCC` filler.
  - Because `boot_a` typically starts past ~40 MiB, `rkdeveloptool` **can** back up GPT + `waveform` (first 32 MiB) but **cannot** dump `boot_a`.
- **Obtaining stock `boot.img`:**
  1. **Official OTA `payload.bin`:** Meebook OTAs are served per-serial from `api.haoqingtech.com` (or via support/community archives) and can be unpacked with `payload-dumper-go` or Python A/B payload extractors.
  2. **DSU dump (no OTA package needed):** Android 10+ Dynamic System Updates (DSU) installs a temporary rooted userdebug GSI into dynamic space without modifying `boot`/`system`/`vendor`, enabling `adb root` + `dd` dump of `boot_a`, followed by a clean reboot back to stock.
- **Fastboot buffer limit:** Some stock boot images embed a large factory-test `pcba/` directory in the ramdisk that exceeds fastboot's 64 MiB download buffer; stripping `pcba/` and fixing the boot header SHA-1 ID resolves flashing errors (verify actual `boot` size on M6 first).

---

## 2. Known Haoqing OEM Gotchas (To Verify on M6)

Documented on sibling RK3566 builds (`arpan2711/meebook-m6c-jailbreak`, `zzzyygh/meebook-e6-root`):

| Area | Known Behavior on Sibling Units | Safe Handling |
|---|---|---|
| `com.haoqing.wallpaper` | Draws E-Ink sleep and power-off screens; removing it crashes `system_server` on shutdown | Keep installed |
| `/data/haoqing/haoqing_whitelist.conf` | Third-party apps default to `0 0 0` and get killed aggressively on resume (blank KOReader) | Whitelist reading apps as `pkg 1 1 1` |
| `config_enableWallpaperService=false` | Disabled in stock framework, causing third-party launchers to render black backgrounds | Enable via static RRO overlay + white default wallpaper |
| Sleep screen image | `path_standby` setting ignored; wallpaper service reads `/data/haoqing/standby.png` / `standby_1.png` | Verify in M6 `HaoqingWallpaper` APK before modifying |
| Standby battery drain | `composer@2.1-service` / `libebook.so` (`EBookCvtCommit`) busy-wait loop + Doze off + `zram` unconfigured on E6 | Measure `/proc/stat` & `top` on M6 during sleep before patching |
| Network telemetry | Settings fetches `files.haoqingtech.com` over plain HTTP on Wi-Fi connect; updater/SDK refs to `api.haoqingtech.com`, `connect.rom.miui.com`, Qiniu, Skyhook | Audit M6 APKs + live socket capture; block via systemless Magisk `hosts` |
| `ro.adb.secure=0` | Some stock builds ship unsecured ADB | Verify on M6 and enforce ADB key auth after rooting |
| KOReader resume black screen | Subprocess `exit()` triggers Mali `eglTerminate` disconnecting shared window surface | Apply subprocess safe-exit Lua patch if reproduced on M6 |

---

## 3. REA (`morluto/rea`) Tooling Role

[REA (Reverse Engineer Anything)](https://github.com/morluto/rea) exposes a local CLI and MCP server (`npx -y rea-agents@7.0.0 mcp`) that complements standard Android/Rockchip flashing tools:

- **Boot & firmware artifacts (`android-boot-image`, `android-dtbo`, `devicetree`, `fit-images`):** Safe read-only parsing of dumped `boot.img`, kernel cmdline, ramdisk layout (e.g. checking for `pcba/`), and DTBO/DTB.
- **APK / Java analysis (`android`, `apktool`, `apkSignature`, JADX MCP):** Decompile pulled `com.haoqing.*` system APKs to verify exact package dependencies before debloating, map E-Ink refresh/frontlight broadcasts, and inspect OTA/telemetry endpoints.
- **Native binary & live analysis (`ghidra`, `rizin`, `adb`, `frida`, `pcap`):** Inspect `/vendor/lib64/libebook.so` and `hwcomposer.rk30board.so` for standby busy-wait loops or refresh hooks without guessing.

### Complementary Host Tools (Not Replaced by REA)
- `adb` / `fastboot` (`android-tools`) — device recon, DSU staging, slot switching, flashing
- `rkdeveloptool` — first-32 MiB backup (`waveform`, GPT, `uboot`, `security`) in Rockchip Loader/MaskROM mode
- `magiskboot` / Magisk — patching verified stock `boot` image
- `payload-dumper-go` — extracting partitions if an official A/B OTA `payload.bin` is obtained
