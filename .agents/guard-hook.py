#!/usr/bin/env python3
"""PreToolUse hardware- and host-safety guard for meebook-m6-clean-jailbreak.

Blocks:
- Destructive Android/Rockchip flashing, unlocking, wiping, and raw block writes
  (owner-only operations: fastboot flash/erase/-w/format/flashing unlock/oem,
  fastboot getvar all, rkdeveloptool wl/uf/ef, upgrade_tool, dd of=/dev/block/*)
- Host privilege escalation (sudo, su, pkexec, doas, run0)
- Destructive recursive forced delete (rm -rf / rm -fr)
- Reading or writing host credential/secret files
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

HOME = Path.home().resolve()

SENSITIVE_DIRS = [
    HOME / ".ssh",
    HOME / ".gnupg",
    HOME / ".1password",
    HOME / ".codex",
    HOME / ".config" / "agents",
    HOME / "sensitive",
    HOME / "sensitive-drop",
]

SENSITIVE_FILES = [
    HOME / ".config" / "gh" / "hosts.yml",
]

SENSITIVE_BASENAMES = {
    ".env",
    "auth.json",
    ".credentials.json",
}

PRIV_CMDS = {"sudo", "su", "pkexec", "doas", "run0"}
WRAPPER_CMDS = {"env", "timeout", "nohup", "nice", "command", "builtin", "exec", "xargs"}
SHELL_CMDS = {"sh", "bash", "dash", "zsh", "ksh"}

SENSITIVE_SHELL_PATTERNS = [
    r"(?:^|[\s/'\"=])\.ssh(?:/|\b)",
    r"(?:^|[\s/'\"=])\.gnupg(?:/|\b)",
    r"(?:^|[\s/'\"=])\.1password(?:/|\b)",
    r"(?:^|[\s/'\"=])\.codex(?:/|\b)",
    r"(?:^|[\s/'\"=])\.config/gh/hosts\.yml\b",
    r"(?:^|[\s/'\"=])\.config/agents(?:/|\b)",
    r"(?:^|[\s/'\"=])sensitive-drop(?:/|\b)",
    r"(?:~|\$HOME|/home/[^/\s]+)/sensitive(?:/|\b)",
    r"/run/user/[^/\s]+/redact(?:/|\b)",
    r"(?:^|[\s/'\"=])\.env(?:\.[A-Za-z0-9_.-]+)?(?=$|[\s'\"])",
    r"(?:^|[\s/'\"=])auth\.json(?=$|[\s'\"])",
    r"(?:^|[\s/'\"=])\.credentials\.json(?=$|[\s'\"])",
    r"(?:^|[\s/'\"=])[^/\s'\"]+\.(?:key|jks|keystore|pem)(?=$|[\s'\"])",
]


def respond(decision: str, reason: str | None = None) -> None:
    payload: dict[str, str] = {"decision": decision}
    if reason:
        payload["reason"] = reason
    sys.stdout.write(json.dumps(payload) + "\n")


def is_under(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def check_path(raw_path: str) -> str | None:
    if not raw_path:
        return None
    expanded = Path(os.path.expanduser(raw_path))
    try:
        resolved = expanded.resolve()
    except OSError:
        resolved = expanded.absolute()

    name = resolved.name
    if (
        name in SENSITIVE_BASENAMES
        or name.startswith(".env.")
        or name.endswith((".key", ".jks", ".keystore", ".pem"))
    ):
        return f"Denied access to sensitive file pattern: {name}"

    if re.match(r"^/run/user/[^/]+/redact(/|$)", str(resolved)):
        return "Denied access to /run/user/*/redact"

    for sfile in SENSITIVE_FILES:
        if resolved == sfile:
            return f"Denied access to credential file: {sfile}"

    for sdir in SENSITIVE_DIRS:
        if is_under(resolved, sdir):
            return f"Denied access to sensitive directory: {sdir}"

    return None


def split_segments(cmd: str) -> list[str]:
    return [seg.strip() for seg in re.split(r"(?:&&|\|\||;|\||\n)", cmd) if seg.strip()]


def unwrap_tokens(tokens: list[str]) -> list[str]:
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*", tok):
            i += 1
            continue
        base = os.path.basename(tok)
        if base in WRAPPER_CMDS:
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
            continue
        break
    return tokens[i:]


def check_fastboot(rest: list[str]) -> str | None:
    # Skip common flags (-s <serial>, -S <size>, --slot=..., etc.)
    args: list[str] = []
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok == "-w":
            return "Denied fastboot -w (userdata wipe is OWNER ONLY)"
        if tok in {"-s", "-S", "--slot"} and i + 1 < len(rest):
            i += 2
            continue
        if tok.startswith("-"):
            i += 1
            continue
        args.append(tok.lower())
        i += 1

    if not args:
        return None

    sub = args[0]
    if sub in {
        "flash",
        "flashall",
        "update",
        "erase",
        "format",
        "oem",
        "set_active",
        "create-logical-partition",
        "delete-logical-partition",
        "resize-logical-partition",
    }:
        return f"Denied fastboot {sub} (device-mutating fastboot commands are OWNER ONLY)"

    if sub == "flashing" and len(args) > 1 and args[1] in {"unlock", "lock", "unlock_critical", "lock_critical"}:
        return f"Denied fastboot flashing {args[1]} (bootloader lock/unlock is OWNER ONLY)"

    if sub == "getvar" and len(args) > 1 and args[1] == "all":
        return "Denied fastboot getvar all (use single fastboot getvar <name> queries on Rockchip U-Boot)"

    return None


def check_rkdeveloptool(rest: list[str]) -> str | None:
    if not rest:
        return None
    sub = rest[0].lower()
    if sub in {"wl", "wlx", "wfi", "uf", "ef", "ul", "gpt", "prm", "ppt"}:
        return f"Denied rkdeveloptool {sub} (Rockchip flash/write/erase commands are OWNER ONLY)"
    return None


def check_segment(seg: str) -> str | None:
    try:
        tokens = shlex.split(seg)
    except ValueError:
        tokens = seg.split()
    if not tokens:
        return None

    tokens = unwrap_tokens(tokens)
    if not tokens:
        return None

    cmd = os.path.basename(tokens[0])
    rest = tokens[1:]

    if cmd in SHELL_CMDS:
        for idx, tok in enumerate(rest):
            if tok in {"-c", "-lc", "-ic"} and idx + 1 < len(rest):
                nested = check_command(rest[idx + 1])
                if nested:
                    return f"Blocked via {cmd} {tok}: {nested}"

    if cmd in PRIV_CMDS:
        return f"Denied host privilege escalation command: {cmd}"

    if cmd == "fastboot":
        return check_fastboot(rest)

    if cmd == "rkdeveloptool":
        return check_rkdeveloptool(rest)

    if cmd == "upgrade_tool":
        return "Denied Rockchip upgrade_tool (flashing is OWNER ONLY)"

    if cmd == "dd" and any(re.match(r"^of=/dev/(?:block/|mmcblk|sd|nvme)", t) for t in rest):
        return "Denied raw block device write via dd (OWNER ONLY)"

    if cmd == "adb":
        joined = " ".join(rest)
        if re.search(r"\bdd\b.*\bof=/dev/block/", joined):
            return "Denied raw device partition write via adb shell dd (OWNER ONLY)"
        if re.search(r"\b(?:pm\s+uninstall|rm\s+-rf\s+/system|rm\s+-rf\s+/vendor)\b", joined):
            return "Denied destructive package/system removal via adb (use reversible systemless modules or OWNER ONLY)"

    if cmd == "rm":
        has_r = False
        has_f = False
        for tok in rest:
            if tok == "--":
                break
            if tok == "--recursive":
                has_r = True
            elif tok == "--force":
                has_f = True
            elif tok.startswith("-") and not tok.startswith("--"):
                if "r" in tok or "R" in tok:
                    has_r = True
                if "f" in tok:
                    has_f = True
        if has_r and has_f:
            return "Denied recursive forced delete (rm -rf / rm -fr)"

    return None


def check_command(cmdline: str) -> str | None:
    if not cmdline:
        return None

    for pat in SENSITIVE_SHELL_PATTERNS:
        if re.search(pat, cmdline):
            return f"Denied shell command referencing sensitive path/pattern ({pat})"

    for seg in split_segments(cmdline):
        reason = check_segment(seg)
        if reason:
            return reason

    return None


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except Exception:
        respond("allow")
        return

    tool_call = data.get("toolCall") or {}
    name = tool_call.get("name", "")
    args = tool_call.get("args") or {}

    reason: str | None = None
    if name == "run_command":
        reason = check_command(str(args.get("CommandLine", "")))
    elif name in {"read_file", "edit_file", "write_file"}:
        reason = check_path(str(args.get("Path", "")))

    if reason:
        respond("deny", reason)
    else:
        respond("allow")


if __name__ == "__main__":
    main()
