---
name: m6-team
description: >-
  Use for any Meebook M6 recon, backup, DSU staging, Magisk root, REA firmware/APK
  analysis, debloat module, or customization work in this repository. Runs the
  ponytail 3-agent workflow (m6-planner, m6-operator, m6-reviewer) with change
  records in change-records/ and hardware-safety PreToolUse hooks.
---

<!-- Style after ponytail (MIT, DietrichGebert). -->
# Meebook M6 Ponytail Agent Team Workflow

Three specialized agents run every change in ponytail style: smallest complete change, reversible/systemless first, verified backups before writes, and zero proprietary blobs or personal identifiers in git.

| Role | Agent | Capabilities |
|---|---|---|
| Planner | `m6-planner` | Read-only (`read_file`, `send_message`); writes a minimal change plan |
| Operator | `m6-operator` | Edit + shell, unprivileged; executes one `PLAN: READY` record under `.agents/hooks.json` guards |
| Reviewer | `m6-reviewer` | Read-only (`read_file`, `send_message`); audits plan match, device safety, and privacy/IP hygiene |

## 5-Step Flow

1. **Plan**
   - Gather read-only facts (e.g., `./scripts/recon.sh` or REA read-only inspection on local dumps in gitignored `local-recon/` / `firmware/`).
   - Invoke `m6-planner` (`invoke_subagent` with `TypeName: "m6-planner"`) with the goal and sanitized facts.
   - Save its output to `change-records/YYYYMMDD-<slug>.md` ending in `PLAN: READY` or `PLAN: NEEDS-OWNER: <question>`.
2. **OK (Owner Gate)**
   - Stop and ask the owner whenever the plan ends in `PLAN: NEEDS-OWNER: …` or includes any `Owner-only` step (device flashing/unlocking/wiping, host `sudo`, `git push`, `gh`, or deleting files).
   - Never proceed past an owner-only prerequisite until the owner confirms it ran.
3. **Do**
   - Invoke `m6-operator` (`invoke_subagent` with `TypeName: "m6-operator"`) pointing to the exact `PLAN: READY` change record.
   - Confirm it appended sanitized `## Evidence (operator)` and ended with `RESULT: DONE`.
4. **Check (Independent Verification)**
   - As coordinator, re-run every `Verify` command independently.
5. **Review**
   - Invoke `m6-reviewer` (`invoke_subagent` with `TypeName: "m6-reviewer"`) with the change record, independent Verify output, changed files, and `.bak-*` backups.
   - On `VERDICT: CHANGES-REQUIRED`, return to step 1 for `## Plan revision N`.
   - On `VERDICT: APPROVE`, report done (keep `git push` under owner control).
