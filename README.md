# meebook-m6-clean-jailbreak

Research, read-only recon scripts, and reproducible workflow for turning a **Meebook M6** (Haoqing / Rockchip **RK3566**, Android 11) into a clean, rooted, debloated e-reader.

> **Status: Research & scaffold stage.** No flashing or root procedure has been executed on an M6 unit from this repository yet. All technical notes in [docs/RESEARCH.md](docs/RESEARCH.md) distinguish prior art from sibling RK3566 Meebook devices (M6C, E6, Q78) vs. items still to be verified on the M6 hardware itself.
>
> **Non-distribution & safety:** This repository will **never** include proprietary Meebook/Haoqing firmware images, vendor binaries, APKs, or device-unique `waveform` calibration dumps. Flashing modified boot/system images can brick your device or wipe data — always run read-only recon and back up the first 32 MiB (`waveform`, GPT, `uboot`, `security`) plus user books before any write.

## Target Direction

Rather than flashing a generic GSI (which frequently breaks proprietary Rockchip E-Ink refresh controllers, frontlight control, and waveform calibration), the planned approach is **rooted, systemlessly debloated stock Android 11**:

1. **Phase 0 — Read-only recon:** Verify exact M6 build string, `ro.boot.flash.locked`, AVB verified-boot state, A/B slot layout, dynamic `super` slack, and installed OEM packages via [`scripts/recon.sh`](scripts/recon.sh).
2. **Phase 1 — Safe backups & `boot.img` acquisition:**
   - Capture the first 32 MiB (`LBA 0..65536`) via Rockchip Loader/MaskROM (`rkdeveloptool`) to preserve GPT, `uboot`, `security`, and the irreplaceable factory `waveform` partition.
   - Obtain stock `boot` image either from an official OTA `payload.bin` or via a temporary, non-destructive Android **DSU** session (bypassing Rockchip's 32 MiB `RKUSB_READ_LIMIT_ADDR` readback cap).
3. **Phase 2 — Reversible root (inactive A/B slot first):**
   - Magisk-patch the verified stock `boot` image and test on the inactive A/B slot first so `fastboot set_active` remains an instant rollback path.
   - Harden `adb` if the stock build ships `ro.adb.secure=0`.
4. **Phase 3 — Firmware & telemetry audit (with REA) + clean reader setup:**
   - Use **[REA (`morluto/rea`)](https://github.com/morluto/rea)** to audit pulled `com.haoqing.*` APKs (telemetry endpoints, E-Ink refresh/frontlight intents, OTA client) and native vendor libraries (`/vendor/lib64/libebook.so` / `hwcomposer.rk30board.so` standby drain).
   - Apply a reversible systemless Magisk debloat + `hosts` blocklist, clean e-ink launcher + wallpaper RRO fix, KOReader integration + whitelist fix, and Doze/zram/standby tuning.

## Quick Start (Phase 0 — Strictly Read-Only)

With USB Debugging enabled on the M6 and `adb` installed on your host:

```sh
./scripts/recon.sh
```

Output is written into `local-recon/` (gitignored) with serial numbers stripped from the summary file so nothing device-identifying is ever committed.

## Layout

| Path | Purpose |
|---|---|
| [`docs/RESEARCH.md`](docs/RESEARCH.md) | Prior art on sibling RK3566 Meebook devices, firmware quirks, and REA tooling notes |
| [`scripts/recon.sh`](scripts/recon.sh) | Read-only ADB device reconnaissance script (writes to gitignored `local-recon/`) |
| [`.agents/`](.agents/README.md) | Workspace ponytail 3-agent team (`m6-planner`, `m6-operator`, `m6-reviewer`), coordinator skill (`m6-team`), and hardware-safety `PreToolUse` hook |
| [`change-records/`](change-records/TEMPLATE.md) | Sanitized change-record log and template for every M6 step |

## Agent Team (Ponytail Workflow)

Opening this repo in Antigravity (`agy`) automatically loads the workspace agent team in [`.agents/`](.agents/README.md):
- **`m6-planner`** (read-only) plans the smallest reversible step into `change-records/YYYYMMDD-<slug>.md` with preflight checks, rollback, and `OWNER ONLY` gates.
- **`m6-operator`** carries out one `PLAN: READY` record under `.agents/hooks.json` (`guard-hook.py` blocks destructive `fastboot`/`rkdeveloptool`/`dd` flashes, `sudo`, `rm -rf`, and secret access).
- **`m6-reviewer`** (read-only) audits plan match, device safety, rollback, and public-repo privacy/IP hygiene.

Agent workflow conventions are styled after **ponytail** (MIT License, DietrichGebert).

## Prior Art & Tooling

- [arpan2711/meebook-m6c-jailbreak](https://github.com/arpan2711/meebook-m6c-jailbreak) — Meebook M6C (RK3566, Android 11) Magisk root, systemless debloat, `InkHome`, RRO wallpaper fix, KOReader patches, and OEM network audit.
- [zzzyygh/meebook-e6-root](https://github.com/zzzyygh/meebook-e6-root) — Meebook E6 (RK3566, Android 11) DSU-based `boot_a` dump bypassing Rockchip's 32 MiB readback limit, Magisk flashing, and `libebook.so` screen-off busy-wait root-cause analysis.
- [carlosemiliobooker/MeeBook-Q78-Android16](https://github.com/carlosemiliobooker/MeeBook-Q78-Android16) — MeeBook Q78 (RK3566) LineageOS GSI study documenting Rockchip E-Ink vendor dependencies and risks.
- [morluto/rea](https://github.com/morluto/rea) — Reverse Engineer Anything (CLI + MCP server for Android boot images, APKs/JADX, native binaries, Ghidra/Rizin, ADB/Frida).

## License

MIT — see [LICENSE](LICENSE).
