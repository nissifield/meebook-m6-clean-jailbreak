# YYYY-MM-DD | <title>

- Goal: <one sentence> / Out of scope: <what this change deliberately does not touch>
- Device state assumed vs. confirmed: <distinguish M6-confirmed facts from sibling-device prior art>
- Touches: <every repo file, device path, or partition>
- Owner-only (owner runs): <exact commands and when (before/after step N), or none>
- Preflight: `<read-only cmd>` → <expected output> (include SHA-256 backup prerequisites before any device write)
- Steps:
  1. Backup: `cp -pn <file> <file>.bak-YYYYMMDD-<slug>`
  2. `<exact command>`
- Verify: `<asserting cmd>` → <expected output>
- Rollback: <exact commands and explicit limits of what rollback cannot undo>
- Docs: <README.md / docs/RESEARCH.md section to update>
- Risk: <one line>

PLAN: NEEDS-OWNER: <question or approval needed>
