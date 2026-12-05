# Changelog

## 0.1.0 — 2026-12-05

Pre-release. Foundation only: this build makes the game faster and lets more than four players join, and adds no
new content yet.

- Foundation layer: mod loader, core libraries, performance and stability fixes, big-lobby support (30 mods,
  42 packages with dependencies).
- AsyncLoggers' database log is switched off, which stops a first-launch download of `sqlite3.dll`.
- Build tooling (`tools/shackpack.py`), full planned mod list, compatibility notes and test checklists.

Tested: automated boot on a Steam Deck (game v81, Proton). All 32 plugins load with no errors.
Not tested yet: importing the `.r2z` into r2modman, anything past the Online / LAN screen, multiplayer.
