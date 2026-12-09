# Changelog

## 0.5.2 — 2026-12-09

**The pack now starts on a PC with 16 GB of memory.** The first report from a player: on a 16 GB machine 0.5.1
closed at the Online / LAN screen on every launch, out of memory. Measured since on the test PC: the first
start after an install needed 19 GB, and later starts 11. Three memory mods join the foundation layer:

- **BundleSlimmer** converts the mods' files before the game starts, so the game reads them from disk instead
  of unpacking each one whole into memory. That was the 19 GB of the first start.
- **BaconMemory** keeps long mod sounds compressed, loads short ones when they first play, frees the game's own
  sounds until they play, and unpacks shaders as they are needed. Landings hardly add memory any more.
- **MemoryJanitor**, with only its texture setting on: textures at half resolution, which looks the same at the
  game's low rendering resolution and halves the video memory.

| On the test PC (Linux, Proton) | 0.5.1 | 0.5.2 |
|---|---|---|
| First start after installing or updating, at most | 19.2 GB | 10.5 GB |
| Later starts, at the main menu | 10.9 GB | 8.6 GB |
| After the first landing | 12.4 GB | 9.8 GB |
| Video memory after a landing | 8.0 GB | 4.3 GB |

**The first start after installing or updating takes a few minutes longer.** A console window lists the mods'
files while BundleSlimmer converts them, about 3 minutes on the test PC; do not close it. The game window
opens when it is done. At the main menu BaconMemory then prepares lighter copies of the mods' sounds in the
background (a card shows how far it is), and the game uses them from the second start on. With the converted
files and those copies the profile takes about 17 GB of disk, where the download is 6.3 GB.

All three mods are new and AI-written; their code was read before they went in. BundleSlimmer rewrites the
mods' files in your profile. A mod manager puts the originals back when it updates a mod, and the next start
converts them again. BaconMemory is set to leave Enemy Sound Fixes' sounds alone: that mod lets go of its sound
file early, and without the setting some of its sounds would stay silent through the first sitting.

Tested on the Linux PC from the locked list of 225 packages, a fresh install and a fresh config, so the files
were converted first as on a player's first start: 165 plugins load, and the scripted in-game run passed on
Experimentation, Rend, the Company, Tartarus and Spectralis with all 102 ship unlockables bought, all 125 enemy
types spawned one by one and removed again, and every way into the facility used (13 of 13). Its one failing
step is the known fault with items in a pocket, and the log has no error that is not placed. In that run the
game held 10.5 GB at the main menu and 11.6 GB after the fifth landing, with about 4 GB of video memory. Boot
tests measured the starts in the table above. Not tested: a machine that really has 16 GB (the player who
reported the crash is the test), Windows, and a sitting of more than five landings with these mods.

## 0.5.1 — 2026-12-08

The first version on Thunderstore. Install it from there with a mod manager; new versions are no longer posted
on GitHub. It is 0.5.0 with one addition, and everything under 0.5.0's "Worth knowing" still holds.

- **The pack's own logo on the main menu**, where MoreCompany's used to be. Emblem shows it; Emblem's own menu
  background is switched off, so the rest of the menu looks as before.
- **Checked for security.** Every mod was read for what it does beyond the game. Nothing steals data or hides
  what it does. The pack's readme lists what goes beyond the game: Mirage records voices, the casino's jukebox
  downloads from YouTube with the official yt-dlp, ffmpeg and Node.js, Herobrine looks your Steam name up at
  Mojang, and Emergency Dice fetches two text files.

Tested on the Linux PC from the locked list of 222 packages and a fresh config: 163 plugins load, the logo
shows on the main menu, and the scripted in-game run passed on Experimentation, Rend, the Company, Tartarus and
Spectralis with all 102 ship unlockables bought first, all 125 enemy types spawned one by one and removed again,
and every way into the facility used (13 of 13). Its one failing step is the known fault with items in a pocket,
and the log has no error that is not placed. Not tested yet: everything 0.5.0 lists, and installing the pack
from Thunderstore, which can only be tried once it is there.

## 0.5.0 — 2026-12-07

Everything that was still to come, in one release.

- **Enemies.** About 95 enemy types where the game has 29: Biodiversity, Surfaced, Lethal Anomalies, Scopophobia,
  Herobrine, Siren Head, the Rolling Giant, the Fiend, Moai, a T-rex, mimics, rats, and enemies that copy
  players' voices. Hoarding bugs say yippee. Enemy sizes vary.
- **Vehicles.** The Company Hauler (a five-seat pickup), an explosive Cruiser variant, better driving controls
  and Cruiser additions.
- **Chaos.** Brutal Company's random daily events, malfunctions on the ship, hazards outdoors, phones, a shrink
  ray, needy cats and three more scrap packs.
- **Moons, interiors and weather.** 104 moons where the game has 12: Wesley's fifty, Generic Moons, Tolian's,
  Starlancer's, Bozoros, Ooblterra, Black Mesa and Tartarus, with more than twenty new interiors and new
  weather (LethalElements, LegendWeathers, Wesley's Weathers).

**What it needs.** Measured on the test PC under Linux (Proton), not estimated: the game holds about 12 GB of
memory and 8 GB of video memory before the first take-off, and both grow with every landing: 16 to 22 GB after
26 landings in one sitting, and after 71 without a restart the game crashed. That PC has 62 GB and a 12 GB
card and never ran short; the pack has not been tried with less, and not on Windows. Restart the game between
long sittings. The first start takes several minutes at the main menu while the moons are unpacked. The
download is 6.3 GB.

Worth knowing:

- **No outside music.** A library that Surfaced needs (SolidLib) breaks the game's daytime and evening music.
- **Spectating enemies is gone for now.** SpectateEnemies cannot work next to Brutal Company and is out.
- The Cruiser's radio mod plays only songs you add yourself.
- Biodiversity's Coil Crab is switched off: it makes the game's Giant Sapsucker throw errors on every frame.
- **Wesley's story is not in the pack**: its notes on the moons and its ending. They are only in his 2.4 GB
  bundle, which r2modman cannot install; the pack uses his fifty separate moon packages instead.
- **An item in a pocket cannot be taken or destroyed properly.** Two mods rewrite the same routine of the game
  and one rewrite is left half-made: moons that take an item from you fail to, and after loading the shotgun
  the wrong weight comes off.
- **Players other than the host may see a gambling machine** in two of Wesley's interiors, where the host has
  a key spawner or a nutcracker spawner. Three prefabs share one network slot.
- **A fire exit that does nothing.** On a moon with two fire exits, Wesley's Grand Armory sometimes comes up
  with one inside, and the second door outside then leads nowhere. Generic Interiors' Tower did the same and
  worse, and is switched off in the pack's settings.
- **A landmine can sit at the ship.** The outdoor hazards keep no distance from the enlarged ship: on about one
  landing in seven a mine, once a turret, was inside the ship's bounds.
- Brutal Company's Hell event no longer enlarges the facility. It did so for every later landing of a sitting
  as well, and one moon's interior (Tartarus) could then not be built at all: that landing never ended.
- **The Hell event can spawn an enemy that is not finished**: the Lurker of Welcome To Ooblterra. It stands
  where it spawned and fills the log with errors until the ship leaves (once in 104 test landings). No setting
  of Brutal Company reaches it short of switching that event off.
- In a few interiors (Wesley's deep sewers and Expanded Mineshaft, and the carnival) some lights stay off: the
  game's light switch stops at a light that no longer exists. Counted on every landing of the qualifying runs;
  the worst case was 9 lights left off, in the deep sewers.
- On Linux the moons' preview videos on the ship's monitor stop playing after two or three dozen landings in
  one sitting, and one moon's preview (Tartarus) never plays. Not checked on Windows.
- After a long sitting, and after buying furniture from the Utility Furniture Pack, the game may not close by
  itself when you quit (seen on Linux).
- The game no longer fills an ultrawide screen: LCUltrawide is out. It was in the pack for the Steam Deck,
  which the pack is no longer built for.

Tested on a Linux PC, from the locked list of 221 packages and a fresh config: 162 plugins load, and the scripted
in-game run passed on Experimentation, Rend, the Company, Tartarus and Spectralis with all 102 ship unlockables
bought first, all 125 enemy types spawned one by one and removed again, and every way into the facility used
(13 of 13). Before that every one of the 104 moons that can be landed on was landed on with every entrance
tried, in four sittings of 26: 103 landed at once, in 23 to 74 seconds, and 330 of 339 entrances led in and
back out; of the nine that did not, two were the Tower's and seven were not reached because the test's player
had died inside. Those sittings found the Tower's dead fire exits and the Hell event's two faults (the landing
on Tartarus that never ended, and an unfinished enemy it spawned), which the settings above cure; the moons
concerned were landed on again afterwards, Tartarus once more with the Hell event forced. The log of the final run has no
error that is not placed: every message on the allowlist carries its reason in `pack/log-allowlist.txt`. r2modman
imported and started the whole pack from the `.r2z` (the night before, with one mod more).
Not tested yet: anything with more than one player, which is where the gambling machine above, ten prefabs of
Generic Interiors and Wesley's Interiors with a networked object inside them, and everything about staying in
sync would show; playing a table, driving a vehicle or living through an event by hand; Windows; a PC with
less memory; the eight extra moon sets that were tried and left out (58 more moons, see `docs/COMPAT.md`);
installing the pack as a Thunderstore package.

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
