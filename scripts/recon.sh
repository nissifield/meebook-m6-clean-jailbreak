#!/usr/bin/env bash
# Strictly read-only ADB reconnaissance for a connected Meebook M6.
# Writes output to ./local-recon/<timestamp>/ (gitignored) and redacts
# serial numbers and obvious network identifiers from the summary report.
set -euo pipefail

if ! command -v adb >/dev/null 2>&1; then
  echo "error: adb not found in PATH" >&2
  exit 1
fi

serial_arg=()
if [ -n "${ANDROID_SERIAL:-}" ]; then
  serial_arg=(-s "$ANDROID_SERIAL")
fi

# Ensure exactly one target device is reachable
mapfile -t devs < <(adb devices | awk 'NR>1 && $2=="device" {print $1}')
if [ "${#devs[@]}" -eq 0 ]; then
  echo "error: no authorized ADB device detected (enable USB Debugging and authorize this host)" >&2
  exit 1
fi
if [ "${#devs[@]}" -gt 1 ] && [ "${#serial_arg[@]}" -eq 0 ]; then
  echo "error: multiple ADB devices connected; set ANDROID_SERIAL=<id> and retry" >&2
  exit 1
fi

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
stamp="$(date +%Y%m%d-%H%M%S)"
out_dir="$repo_root/local-recon/$stamp"
mkdir -p "$out_dir"

adb_sh() {
  adb "${serial_arg[@]}" shell "$@"
}

echo "Collecting read-only device facts into $out_dir ..."

# Targeted, non-identifying property subset for the shareable summary
props=(
  ro.product.manufacturer
  ro.product.brand
  ro.product.model
  ro.product.device
  ro.product.name
  ro.board.platform
  ro.hardware
  ro.build.display.id
  ro.build.version.release
  ro.build.version.sdk
  ro.build.version.incremental
  ro.build.type
  ro.build.tags
  ro.build.ab_update
  ro.boot.slot_suffix
  ro.boot.dynamic_partitions
  ro.boot.flash.locked
  ro.boot.verifiedbootstate
  ro.boot.vbmeta.device_state
  ro.oem_unlock_supported
  ro.adb.secure
  ro.product.cpu.abi
  ro.product.cpu.abilist
  sys.oem_unlock_allowed
)

{
  echo "# Meebook M6 Read-Only Recon Summary ($stamp)"
  echo
  echo "## Key Build & Boot Properties"
  for p in "${props[@]}"; do
    val="$(adb_sh getprop "$p" | tr -d '\r')"
    printf "%-32s = %s\n" "$p" "${val:-<unset>}"
  done
  echo
  echo "## Kernel"
  adb_sh uname -a | tr -d '\r'
  echo
  echo "## Storage & Dynamic Partitions (df -h)"
  adb_sh df -h / /system /vendor /product /data 2>/dev/null | tr -d '\r' || true
  echo
  echo "## Block Device Map (by-name)"
  adb_sh ls -la /dev/block/by-name 2>/dev/null | tr -d '\r' || true
  echo
  echo "## OEM Packages (haoqing / boyue / meebook / eink)"
  adb_sh pm list packages -f | tr -d '\r' | grep -iE "haoqing|boyue|meebook|eink|rockchip|ebook" | sort || true
  echo
  echo "## DSU / Dynamic Partition Support Check"
  adb_sh cmd dynamic_system 2>&1 | head -n 5 | tr -d '\r' || true
} > "$out_dir/summary-sanitized.txt"

# Full local-only dumps (stay in gitignored local-recon/)
adb_sh pm list packages -f | tr -d '\r' | sort > "$out_dir/packages-all.txt"
adb_sh cat /proc/partitions | tr -d '\r' > "$out_dir/proc-partitions.txt"
adb_sh cat /proc/meminfo | head -n 20 | tr -d '\r' > "$out_dir/meminfo.txt"
adb_sh cat /proc/cmdline | tr -d '\r' | sed -E 's/androidboot\.serialno=[^ ]+/androidboot.serialno=<REDACTED>/g' > "$out_dir/cmdline-sanitized.txt"

echo "Done. Review:"
echo "  $out_dir/summary-sanitized.txt"
echo "  $out_dir/cmdline-sanitized.txt"
echo "  $out_dir/packages-all.txt"
