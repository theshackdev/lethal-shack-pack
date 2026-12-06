# Changelog

## 0.4.0 — 2026-12-05

- New layer: casino and gambling. A casino stands at the Company with slot machines, roulette, blackjack, the
  wheel, a bar, a jukebox and an ATM; Casino Plus adds more tables and an arcade room; payouts can be tuned and
  there is a leaderboard. Also a gambling machine at the Company, Emergency Dice, lottery tickets and shotgun
  roulette.
- Worth knowing: Emergency Dice fetches a few lists of joke text from its author's site at the start of every
  round (text only), and it logs one harmless error each time you leave a lobby (see `docs/COMPAT.md`).

Tested on a Steam Deck: all 70 plugins load with no errors, and the scripted in-game run passed on the Company,
Experimentation and Rend with every ship unlockable bought first and every way into the facility used. At the
Company the casino building, its tables and machines appear and are removed again at take-off. Pictures taken by
the test show the hall with slot machines, the wheel, the jukebox and the bar, and the arcade room. The casino
stands 1.2 m from the widened ship without touching it. A second run spawned each of the game's 29 enemy types
with the new layers installed. No errors in the log.
Not tested yet: playing any of the games, payouts and the ATM, the gambling machine, the dice, lottery tickets,
shotgun roulette, walking from the ship into the casino by hand, multiplayer.

## 0.3.0 — 2026-12-05

- New layer: a larger ship. 2-Story Ship adds an upper deck and Wider Ship a side wing with extra rooms; ship
  windows with shutters, and a utility furniture pack (beds, shelves, walls, a ship fire exit and more).
- Ship Windows is set up the way 2-Story Ship asks: the poster beside the right window stays where it is.
- Left out for now: ShipHatch (the roof hatch). Once bought, its hatch is left behind when you quit to the main
  menu and the game then logs an error every frame (see `docs/COMPAT.md`).

Tested on a Steam Deck: all 56 plugins load with no errors, and the scripted in-game run passed on
Experimentation, the Company and Rend with every ship unlockable bought first and every way into the facility
used, the ship's own fire exit included. No errors in the log. Pictures taken by the test show one coherent hull,
the ground floor with its new side rooms, and the upper deck.
Not tested yet: the windows and shutters up close, walking the stairs and ladders by hand, items staying on the
ship, multiplayer.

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
