# Meebook M6 Ponytail Agent Team

Workspace-scoped 3-agent team for Antigravity (`agy`), automatically discovered when opening this repository.

| Agent | Role | Tools | File |
|---|---|---|---|
| `m6-planner` | Plans the smallest complete, reversible step with preflight, rollback, and owner-only gates | Read-only (`read_file`, `send_message`) | [m6-planner.md](agents/m6-planner.md) |
| `m6-operator` | Executes one approved `PLAN: READY` record with `cp -pn` backups and sanitized evidence | Edit + shell (`read_file`, `edit_file`, `write_file`, `run_command`, `send_message`) under [hooks.json](hooks.json) guards | [m6-operator.md](agents/m6-operator.md) |
| `m6-reviewer` | Audits plan match, device safety, rollback, privacy/IP hygiene, and honest claims | Read-only (`read_file`, `send_message`) | [m6-reviewer.md](agents/m6-reviewer.md) |

Supporting files:
- [skills/m6-team/SKILL.md](skills/m6-team/SKILL.md) — 5-step coordinator workflow (`Plan → OK → Do → Check → Review`).
- [hooks.json](hooks.json) + [guard-hook.py](guard-hook.py) — `PreToolUse` safety hook blocking destructive Android/Rockchip flashing (`fastboot flash`/`erase`/`-w`/`flashing unlock`/`getvar all`, `rkdeveloptool wl`/`uf`/`ef`, `upgrade_tool`, raw `dd of=/dev/block/*`), host `sudo`, `rm -rf`, and credential file access.
- [../change-records/TEMPLATE.md](../change-records/TEMPLATE.md) — change record template.

## Attribution

Agent team structure and minimalism conventions are styled after **ponytail** by DietrichGebert (MIT License).
