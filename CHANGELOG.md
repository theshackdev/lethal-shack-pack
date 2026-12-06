# Changelog

## 0.3.0 (unreleased)

- New layer: a two-storey ship (2-Story Ship), ship windows with shutters, a utility furniture pack and a
  buyable roof hatch.
- Ship Windows is set up the way 2-Story Ship asks: the poster beside the right window stays where it is.

Tested on a Steam Deck: automated boot (all 54 plugins load with no errors) and the scripted in-game run on
Experimentation, the Company and Rend, with no errors in the log. Pictures taken by the test show the two-storey
hull, the usual ground floor and the new upper deck with its stair opening.
Not tested yet: the windows, shutters and hatch (they are bought in the store), walking the stairs and ladder by
hand, items staying on the ship, multiplayer.

## 0.2.0 — 2026-12-05

- New layer: reserved item slots (flashlight, walkie, weapon, spray paint, key), ship storage chute, Lategame
  Upgrades, a terminal you can drive with a controller, correct controller button icons, emotes, cause-of-death
  reports, spectating enemies, ghosts for dead players, extra suits.
- Left out for now: BetterUtilitySlot, which fails next to DawnLib (see `docs/COMPAT.md`).

Tested on a Steam Deck: automated boot (all 49 plugins load with no errors) and a scripted in-game run that
hosts a lobby, lands on Experimentation, the Company and Rend, enters the facility, spawns each of the game's
29 enemy types once, takes off and leaves. No errors in the log.
Not tested yet: the new features themselves by hand (slots, storage chute, terminal on a controller), importing
the `.r2z` into r2modman, multiplayer.

## 0.1.0 — 2026-12-05

Pre-release. Foundation only: this build makes the game faster and lets more than four players join, and adds no
new content yet.

- Foundation layer: mod loader, core libraries, performance and stability fixes, big-lobby support (30 mods,
  42 packages with dependencies).
- AsyncLoggers' database log is switched off, which stops a first-launch download of `sqlite3.dll`.
- Build tooling (`tools/shackpack.py`), full planned mod list, compatibility notes and test checklists.

Tested: automated boot on a Steam Deck (game v81, Proton). All 32 plugins load with no errors.
Not tested yet: importing the `.r2z` into r2modman, anything past the Online / LAN screen, multiplayer.
