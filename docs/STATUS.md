# Status

Last rewritten 2026-12-09 (night), on the Linux PC: 0.5.2 (memory for 16 GB machines) is on Thunderstore and tagged. This page is the handoff between sessions
and between machines: rewrite it at the end of every session. How to work is in [CLAUDE.md](../CLAUDE.md); a
machine that has not run the tests yet starts with [SETUP.md](SETUP.md).

## Where things stand

**0.5.2 is on Thunderstore** (uploaded on 2026-12-09 at the owner's word, "yes upload it"). It adds three memory
mods so the pack starts on a 16 GB machine (the first player report: 0.5.1 closed at the Online / LAN screen on a
16 GB Steam Machine, out of memory). The owner said yes to all three the same day ("Yes, add all three"). The
qualifying run passed (below). `v0.5.2` is tagged on `abeb298` and its release check passed; a build of that
commit, the zip that was uploaded and the zip Thunderstore serves are byte for byte the same (sha256
`ce9ecfd2...`). The API lists 0.5.2 as the latest version, active, 225 dependencies, Modpacks and AI Generated,
review status "unreviewed". **Not done yet: installing it with r2modman** (left for the next session), and the
player with the 16 GB machine trying it.

**0.5.1 went up first**: [TheShackDev / Lethal_Shack_Pack](https://thunderstore.io/package/TheShackDev/Lethal_Shack_Pack/),
uploaded on 2026-12-08 at the owner's word ("Yes, upload it"), in the categories Modpacks and AI Generated. The
package Thunderstore serves is byte for byte the one that was built and qualified. Its review status was
"unreviewed" right after the upload, which is how a new package starts; it is listed and installable. It is
0.5.0, the last GitHub pre-release, plus the menu logo.

**No 1.0 yet** (the owner, 2026-12-08): "release this first version of the pack, get some feedback from some
people", fix what they find, and only then 1.0. Until then the versions go on in the 0.x scheme. Do not propose
v1.0.0 as the next step again.

**The pack's own logo on the main menu**, where MoreCompany's was (the owner's request, 2026-12-08, with the
owner's own art). Emblem shows it; it is in the lock (222 packages). It is what 0.5.1 adds.

**Thunderstore only, from 0.5.1 on** (the owner, 2026-12-08): no more copies on GitHub's Releases page;
players are sent to Thunderstore; both readmes point there. The release workflow ("Release check") only checks
a version tag: it matches the pack's version, the changelog has its section, the package builds. It publishes
nothing. `v0.5.1` is tagged on `a52d282`, whose build is byte for byte the uploaded package; its check passed
and no GitHub release was made. Before that the owner asked for a security audit of the pack and of the
GitHub repository. Both were made on 2026-12-08: the mods' part is in [COMPAT.md](COMPAT.md), "Security audit of
the mods"; the repository (every file and commit in its history, the releases, the settings) holds no secret
and no personal detail. The upload still waits for the owner's go-ahead at that time.

Four decisions of the owner on 2026-12-07 shaped 0.5.0, the last one after the release:

- **One release for everything that was left** ("just make it one release"). Enemies, vehicles, chaos and moons
  went out together; there was never a tag without the moons.
- **No Steam Deck target** ("remove anything you have for steam deck compatibility"). The pack is for PCs.
  Nothing waits for a Deck, nothing is tuned for one, and a release qualifies on the PC. One mod that was in the
  pack for the Deck's sake went out with it: LCUltrawide, and with it the game's ultrawide support.
- **Two faults accepted** ("accept both"): a second fire exit that does nothing, in two interiors, and outdoor
  hazards inside the enlarged ship's bounds.
- **The Hell event stays on** ("Leave it on"), although it can spawn an unfinished enemy ("Known in 0.5.0").

Released on GitHub as pre-releases, before the pack moved to Thunderstore:

| Tag | What it added |
|---|---|
| `v0.1.0` | foundation: loader, libraries, performance, big lobbies |
| `v0.2.0` | inventory, terminal on a controller, social |
| `v0.3.0` | large ship (2-Story Ship and Wider Ship, windows, furniture) |
| `v0.4.0` | casino and gambling |
| `v0.5.0` | enemies, vehicles, chaos, and 104 moons with their interiors and weather |

Layers in `pack/modlist.toml` (version `0.5.2`; the lock holds 225 packages, 6.3 GB):

| Layer | Mods (use / on trial) | State |
|---|---|---|
| foundation | 33 / 0 | Released in v0.1.0. LCUltrawide went out in 0.5.0; Emblem (the menu logo) came in with 0.5.1; BundleSlimmer, BaconMemory and MemoryJanitor (memory) with 0.5.2 |
| qol | 15 / 4 | Released in v0.2.0. BetterUtilitySlot (fails next to DawnLib) and SpectateEnemies (cannot register enemies next to Brutal Company) are on trial |
| ship | 6 / 2 | Released in v0.3.0. ShipHatch is on trial (leaves its hatch behind at the main menu) |
| casino | 10 / 4 | Released in v0.4.0. Nobody has played a table |
| enemies | 26 / 4 | Released in v0.5.0. Biodiversity's Coil Crab is switched off (it breaks the game's Giant Sapsucker) |
| vehicles | 6 / 2 | Released in v0.5.0. Nothing has bought or driven a vehicle |
| chaos | 9 / 0 | Released in v0.5.0. Brutal Company's Hell event no longer enlarges the facility |
| moons | 72 / 9 | Released in v0.5.0. Generic Interiors' Tower is switched off. Eight more moon sets were tried and stay on trial; Dantor's unofficial port waits for the owner's yes |

**What the pack ships besides mods** (`pack/config/`, each explained in [COMPAT.md](COMPAT.md)):

| File | What it sets | Why |
|---|---|---|
| `AsyncLoggers/Config.cfg` | its database off | It downloaded `sqlite3.dll` at first launch |
| `com.github.biodiversitylc.Biodiversity.cfg` | the Coil Crab off | The Giant Sapsucker throws on every frame near one |
| `nomnomab.rollinggiant.cfg` | the mod's own defaults | The Rolling Giant does not start on a new install without the file |
| `TestAccount666.ShipWindows.cfg` | the windows as chosen for the big ship | |
| `LethalSponge.cfg` | reflection atlas 2048 x 2048 | Nyx ran out of room in the smaller one and dropped frames |
| `LethalLevelLoader.cfg` | the Tower interior at weight 0 everywhere | It came up without fire exits (three dead ones in five landings) |
| `BrutalCompanyMinusExtraReborn/VanillaEvents.cfg` | the Hell event's facility size at 1 | The size stuck for the rest of a sitting, and Tartarus could not be built at 1.8 times: a landing that never ended |
| `BrutalCompanyMinusExtraReborn/AllEnemies.cfg` | the Lurker's weight at 0 in the mod's all-enemies features | The Lurker of Welcome To Ooblterra is unfinished and throws on every frame. This keeps it out of those features (off by default). It does **not** keep the Hell event from spawning one: see "Known in 0.5.0" |
| `lcmemfix.BundleSlimmer.cfg` | its sound switch off (`FixAudio = false`) | BaconMemory does the sounds, and better: BundleSlimmer's switch would make every unpacked sound compressed, short ones too |
| `lcmemfix.MemoryJanitor.cfg` | only half-resolution textures on; its sound sweep and unused-asset unload off | BaconMemory and LethalSponge do those; the textures halve video memory |
| `baconmemory.cfg` | EnemySoundFixes' bundle left alone | That mod unloads its bundle early, and BaconMemory's copy would leave some of its sounds silent through the first sitting |
| `Darkbrewery.Emblem.cfg` | the pack's logo on the main menu, at 22 % from the top and scale 70; Emblem's own background off | The owner's request (2026-12-08). Out of the box Emblem would also swap the menu background for its own pictures |

`LethalLevelLoader.cfg`, the two Brutal Company files and Emblem's hold only the lines they change; the mods write
the rest of their files back by themselves. The others are whole files as the mods write them, with the one change.

**And one picture** (`pack/plugins/`, the only file the pack puts under `BepInEx/plugins`, and never code): the
logo, `Emblem/LethalShackPack/HeaderLethalShackPack.png`, cropped from the owner's art. The `.r2z` carries it as
`BepInEx/plugins/Emblem/...` (r2modman's import puts every file of the archive into the profile, `config/`
into `BepInEx/config`); the Thunderstore package carries it as `plugins/Emblem/...`, which a mod manager installs
into `BepInEx/plugins/TheShackDev-Lethal_Shack_Pack/Emblem/...`. Emblem finds it in either place.

**What it needs, from 0.5.2.** Measured on the PC (62 GB of memory, a 12 GB NVIDIA card, Proton GE), read from
outside the game: at most 10.5 GB on the first start after an install (0.5.1: 19.2), 8.6 GB at the main menu on
later starts (10.9), 9.8 GB after the first landing (12.4), and about 4 GB of video memory (8). The first start
after an install or update converts the mods' bundles for about 3 minutes before the game opens; the profile takes
about 17 GB of disk after it. Both readmes and the changelog say this: **a PC with 16 GB**. Long sittings with the
memory mods are not measured yet; before them the game grew to 16 to 22 GB over 26 landings and crashed after 71,
mostly beneath the game in the layer that runs it on Linux. The numbers are in [COMPAT.md](COMPAT.md),
"Measurements" and "A player's first launch on a 16 GB machine".

## What ran last: 0.5.2 qualified (2026-12-09, on the PC)

The three memory mods went into the foundation layer at the owner's word, with their settings in `pack/config/`
(the table above). Every number and finding is in [COMPAT.md](COMPAT.md), "A player's first launch on a 16 GB
machine" and the smoke-test table.

- **A player's first launch**, from a fresh install and fresh config with the bundle cache set aside
  (`boot-test --fresh-config --first-launch --memory-every 30 --menu-wait 300`): BundleSlimmer converted 320 of
  323 bundles in 165 s (the BepInEx console lists them; the game window does not exist yet), the menu came up
  after 274 s, the game held at most 10.5 GB and 10.3 GB at the menu, video memory 3.5 GB. Clean boot. BaconMemory
  then copied 213 bundles at the menu in 97 s (7.7 GB). The profile takes 16.3 GB.
- **The second start** (`boot-test --no-install`): at most 8.8 GB, 8.6 GB at the menu, the menu after 86 s. Clean.
- **Two landings on the second start** (`smoke-test --no-install --moons Polarus Rend`): 8.8 GB at the menu, 9.8
  after the first landing, 10.0 after the second; video 4.3 to 4.4 GB. Passed; no new message.
- **The qualifying run**, from the lock with a fresh install and config, as a player's first sitting:
  `smoke-test --fresh-config --moons Experimentation Rend Gordion Tartarus Spectralis --enemies --furnish
  --all-entrances --photos q-052 --timeout 3000`. **Passed with the one accepted fault (`pocket-item`)**: 165
  plugins, 102 unlockables, 125 of 125 enemy types, 5 of 5 landings, 13 of 13 entrances, 110 pictures in
  `dist/photos/q-052`. 10.5 GB at the menu, 11.6 after the fifth landing, video 3.7 to 4.1 GB (0.5.1's run: 11.2,
  12.7, 7.2 to 7.9). The scan had one new error, placed: the game's own Cadaver Growths found no tile to start on in
  Wesley's Expanded Facility, a slip in the game's routine (allowlisted, with the reading). The game did not close
  by itself afterwards (the furniture, as before).
- **One fix after it**: BaconMemory warned that EnemySoundFixes unloads its bundle early, which leaves some of that
  mod's sounds silent through a player's first sitting. `baconmemory.cfg` now leaves that bundle alone; a run from a
  fresh install on Experimentation and Rend passed with a clean scan and no warning.
- **New in the tool**: the boot test and the smoke test see BundleSlimmer converting (its `.slimming` files) and
  wait for it instead of giving up after `--start-timeout`; the run's time limit grows by the time it took.
- Runs on the PC: `~/.cache/shackpack/runs/052-first`, `052-second`, `052-warm`, `q-052`, `052-esf`.

## Before that: memory on a 16 GB machine (2026-12-08, evening, on the PC)

**The first player report: 0.5.1 does not start on a 16 GB machine.** On a 16 GB Steam Machine (SteamOS) the game
closed at the Online / LAN screen on every launch; the system's low-memory guard ended it. Measured here since
(details and every number in [COMPAT.md](COMPAT.md), "A player's first launch on a 16 GB machine"):

- **A player's first launch needs 19.2 GB** (the game's own memory), later ones 10.9 to 11.3 GB. On a cold cache
  DiFFoZ's patcher lets LZMA bundles load unpacked and only queues their conversion, and LethalLevelLoader keeps
  them loaded. No earlier run here saw this: the bundle cache in the game folder had been built on 2026-12-05.
- **What the 11 GB is:** 1.4 GB of sounds unpacked at the menu (3.7 GB more unpack as they play, and stay), 206
  copies of the main HDRP shader, and 2.2 million objects from the prefabs of every interior and moon. Generic
  Interiors' Bunker alone is 29% of the prefab objects.
- **Three mods tried in trial selections** (code read first, all clean): BaconMemory (sounds and shaders) took the
  menu from 10.9 to 8.8 GB and growth per landing from 0.2 to 0.6 GB down to 0.04. MemoryJanitor with only its
  texture setting halved video memory (7.1 to 3.5 GB). BundleSlimmer took the first launch from 19.2 to 10.5 GB,
  after 259 s of converting with nothing on screen, and rewrites other mods' bundle files in place.
- The owner said yes to all three on 2026-12-09.
- New in the tool: `boot-test --memory-every N` and `--first-launch`, `smoke-test --memory-report`. A report
  draft for DiFFoZ's patcher is in [UPSTREAM.md](UPSTREAM.md).

## Before that: 0.5.1 installed from Thunderstore (2026-12-08, on the PC)

About 20 minutes after the upload the package was in Thunderstore's bulk index. r2modman 3.2.21, in a new
profile, installed it from its Thunderstore link (`ror2mm://v1/install/thunderstore.io/TheShackDev/Lethal_Shack_Pack/0.5.1/`):
223 packages, the pack and its 222 dependencies. That profile, compared file by file with the qualified one,
holds the same mod files; the differences are what mods write at their first start (full config files, the
hook libraries, LethalCasinoPlus's rewrite of LethalCasino), one licence text, and the pack's own files, which a
mod manager puts into `BepInEx/plugins/TheShackDev-Lethal_Shack_Pack/` (the logo one folder deeper). A boot of
a copy of that profile, started by `boot-test` with its helper: clean, and Emblem loaded the logo from the
pack's folder; it shows on the menu (behind the game's one-time "Welcome to Version 80" notice, which a fresh
setup shows). Picture: `dist/photos/menu-logo/thunderstore-install.png`; log: `~/.cache/shackpack/runs/ts-install/`.
r2modman copied BepInEx's loader files into the game folder when it installed, as on 2026-12-06; `cleanup`
removed them. The r2modman profile "Shack Pack Thunderstore check" was left in place: it is a working 0.5.1.

## Before that: the qualifying run of 0.5.1 (2026-12-08, on the PC)

`smoke-test --fresh-config --moons Experimentation Rend Gordion Tartarus Spectralis --enemies --furnish
--all-entrances --photos q-051 --timeout 2100`, from the lock with Emblem (222 packages). **Passed with the one
accepted fault (`pocket-item`) and a clean log scan**: 163 plugins, 102 ship unlockables bought, 125 of 125
enemy types spawned and removed, 5 of 5 landings, 13 of 13 entrances, and Emblem put the logo up. 1,484 s, of
which 1,418 s in the game. Files: `~/.cache/shackpack/runs/q-051/` on the PC; 118 pictures in
`dist/photos/q-051`. Rend had a landmine inside the ship's bounds (the accepted fault).

## Also on 2026-12-08: the security audit

- **The mods:** all 222 packages of the lock, read for programs they start, internet access, the registry,
  native code, user folders, Steam tickets, the clipboard and obfuscation; every flagged package's code read.
  Nothing malicious. The three programs LethalCasinoPlus ships match the official builds. What reaches the
  internet: the casino's YouTube jukebox (on a player's request), Herobrine (looks Steam names up at Mojang),
  Emergency Dice (two text files from its author's site). [COMPAT.md](COMPAT.md), "Security audit of the mods".
- **The repository:** gitleaks over all 46 commits on every branch and tag (no findings), a search of every
  version of every file and of the commit metadata for personal details (none), the pictures' metadata (none;
  the cover carries OpenAI's "made with ChatGPT" content credential, which names no one), the five releases
  and their files (only what the repository holds), and the settings: only the owner has access, no deploy keys,
  webhooks or stored secrets, GitHub's secret scanning and push protection on with no alerts, the workflows'
  token read-only except where the release job publishes.

## Also on 2026-12-08: three boots with the menu logo

`boot-test` with the lock as it is now (0.5.0 and Emblem), pictures of the main menu taken with the desktop's
screenshot tool while the menu was up. All three: clean boot, no errors in the scan. Emblem logged that it found
the picture and replaced the header. The first placement cut off the logo's top edge, so it is smaller and lower
now; the third boot shows the whole logo above the menu. The pictures are in `dist/photos/menu-logo/` on the PC
(not in the repository). In the game the logo's orange reads a little redder than in the art.

No smoke test was run for this: Emblem changes only the menu.

## Earlier: the qualifying of 0.5.0 (2026-12-07, all on the PC)

Everything from the lock and the pack's own settings; the test profile on the PC holds that selection now.

- **The run that qualifies the release**, last of all, from a fresh config: `smoke-test --fresh-config --moons
  Experimentation Rend Gordion Tartarus Spectralis --enemies --furnish --all-entrances --photos q-final`.
  **Passed with the one accepted fault (`pocket-item`) and a clean log scan.** 162 plugins, 102 ship unlockables
  bought, all 125 enemy types of the sweep spawned and removed (the unfinished Lurker left out, as
  `pack/sweep-skip.txt` says), 5 of 5 landings, 13 of 13 entrances. Every shipped setting was still in place
  after the mods had written their files anew.
- **Every moon, in four sittings of 26** with every entrance and pictures (`--moons NAME ... --all-entrances
  --photos q-moons-N --surface 5`): 103 of the 104 landed at once, in 23 to 74 s, and 330 of 339 entrances led in
  and back out (two were the Tower's dead fire exits; seven were not reached because the test's player had died
  inside). Two sittings passed outright. The other two each found a fault that is now cured by a setting:
  - part 1: on Humidity the Tower came up with no fire exit inside. The owner had accepted the Tower's second
    fire exit, not this, so it was not entered as accepted: the Tower is switched off. Humidity was landed on
    again, with every entrance working.
  - part 4: the landing on Tartarus never ended, and 2,201 errors came from one enemy on Spectralis. Both were
    Brutal Company's Hell event. Tartarus and Spectralis were landed on again in the final run, and once more
    with the Hell event forced: the facility stayed at its own size and both landed. The event still tries to
    spawn that enemy, the unfinished Lurker; no setting reaches that ("Known in 0.5.0").
- **The first qualifying run**, before those settings existed, with the same options on three moons: passed,
  clean scan.
- Before the qualifying: the open messages of the night before were placed from the mods' and the game's code,
  measured, or left out with a reason; the eight moon sets on trial were tried (below).
- **What the smoke test learned on the way**: it reports the game's memory and Unity's own counters, counts the
  facility's lights after every landing, names the interior behind a dead door, lists prefabs with a networked
  object inside, leaves out of the sweep what `pack/sweep-skip.txt` names, and does not count a door against
  itself when the player was killed at it ([TESTING.md](TESTING.md)).

The night before (2026-12-06), with the moons layer as a trial selection: a first run over every moon that the
game did not survive (a crash after 71 landings, from memory), the runs that placed it, r2modman importing and
starting the whole pack, and the owner's acceptance of the two faults of the boot. All of it is in
[COMPAT.md](COMPAT.md).

## Known in 0.5.0

The release notes ([CHANGELOG.md](../CHANGELOG.md)) tell players all of this.

**Accepted by the owner** (entries in `pack/accepted-faults.txt` or the allowlist; take them out when a fixed
mod is in the lock):

- DawnLib next to DestroyItemInSlotFix: an item in a pocket cannot be destroyed properly (the failing
  `pocket-item` step).
- Three prefabs without a network id: other players may see a gambling machine in two of Wesley's interiors.
- A second fire exit that does nothing with Wesley's Grand Armory on a moon with two (and with the Tower,
  which is off now).
- Outdoor hazards inside the enlarged ship's bounds, on about one landing in seven.
- SolidLib, which Surfaced needs, stops the game's outside music.

**Changed by a setting, and the owner can have each back** (the table above): the Coil Crab, the Tower, the
Hell event's facility size, LethalSponge's atlas.

**Known and not cured**:

- **Brutal Company's Hell event can spawn the unfinished Lurker** of Welcome To Ooblterra. It adds every
  registered enemy by itself, at a fixed weight that no setting of the mod reaches. A Lurker stands where it
  spawned and throws on every frame until the ship leaves: 2,201 log lines in 32 seconds, once in 104
  landings. A log scan of a run in which it happens fails, on purpose. The one setting that would stop it is
  switching the Hell event off. **The owner decided on 2026-12-07 to leave the event on** ("Leave it on"), so
  a scan that fails on a Lurker which Hell spawned is this known thing and not a new finding.

**Placed, allowlisted, and still worth knowing**:

- The game's light switch stops at a light that no longer exists, in Wesley's deep sewers, Expanded Mineshaft
  and Grand Armory and in the carnival: up to 20 lights gone from the game's list, up to 9 left off. The test
  counts both on every landing.
- On Wesley's own moons with his Expanded Mineshaft, places that enemies listed when they appeared are removed
  after the interior is built: one enemy's search stops, and Herobrine threw five times. Seen and placed, not
  explained.
- Ten prefabs of Generic Interiors and Wesley's Interiors have a networked object inside them, which is not
  sent to the other players. What they miss needs a second player to see.
- Moai Enemy logs nine errors per Moai per ground check once the moons layer is in (tens of thousands of lines
  on a landing with many Moai). Nothing goes wrong in the game.
- On Linux the moons' preview videos stop after two or three dozen landings in one sitting.
- After a long sitting, and after buying the furniture pack's furniture, the game may not close by itself.
- A bee hive that the enemy sweep left in the ship could not be written to the save by DawnLib. Whether an
  ordinary hive has the same trouble was not tried.

## Waiting for the owner

None of this blocks anything. Each is a yes or a no whenever the owner likes.

1. **The Tower**: it is off by a setting of mine, because what it did went beyond what was accepted. Leave it
   off, or accept its dead fire exits and delete `pack/config/LethalLevelLoader.cfg`.
2. **The eight moon sets on trial** (Rosie's, Beanie's, Kenji's, Skelaah's, Harvest, sfDesat's Orion, Aquatis
   and Celest): tried together on 2026-12-07. They load, and the twelve of their 58 moons that were landed on
   work. They cost 1.4 GB more before anyone lands; Beanie's Atrophy alone takes 75 s and 5.8 GB; Rosie's brings
   a second copy of a plugin Wesley's moons use. Each set's row in [COMPAT.md](COMPAT.md), "Unproven on v81",
   says where it stands. Adding one is a line in the mod list and its moons in a qualifying run.
3. **Dantor's Mental Hospital, the unofficial v81 port**: not tried. It needs the owner's yes, because it is a
   port by someone else with no stated permission.
4. **LCUltrawide**: it went out with the Deck. It also let the game fill an ultrawide screen; one line in the
   mod list brings it back.
5. **The Utility Furniture Pack**: once its furniture has been bought the game does not close on the PC. One
   check says whether it is this PC's Proton: `smoke-test --moons none --furnish` after switching Lethal Company
   from Proton GE to Valve's Proton in Steam.
6. **The reports**: 23 drafts in [UPSTREAM.md](UPSTREAM.md), none sent.

## Next steps

**Decided by the owner on 2026-12-06:** balancing and the multiplayer shakedown are the owner's own, done by
playing, and are not steps of this plan. What the owner reports from play is fixed here when it comes in.

1. **Install 0.5.2 from Thunderstore with r2modman** (a new profile, or update the one from 0.5.1) and boot a
   copy of it with the test tool, as was done for 0.5.1 ("Before that: 0.5.1 installed from Thunderstore"). It
   checks that r2modman puts the three new settings files in place before the first start. Then hear from the
   player with the 16 GB machine (a first start takes about 3 minutes in the console before the game opens).
   After that, the next 0.x release gathers what players report.
   How an upload is made (0.5.1 and 0.5.2 both went up this way):
   - **The account and the listing exist**: the team `TheShackDev`, the package `TheShackDev-Lethal_Shack_Pack`.
   - **The upload can be made from the PC.** The owner's Valheim project there has a publishing script that
     calls Thunderstore's command-line tool (`tcli` 0.2.4) and reads the token from a file of the owner's by
     itself. Running that script is how those packages go up; the token is never opened, printed or copied by
     anyone else, which is how the rule in [CLAUDE.md](../CLAUDE.md) is kept. The script only looks in the
     Valheim project's folders, so this pack's publish file and zip have to be put there for it, or the owner
     runs the one upload command. The local handoff on the PC has the paths.
   - **The publish file** for `tcli`, written by `build`: namespace `TheShackDev`, name `Lethal_Shack_Pack`, the
     version, the description and website from `pack/modlist.toml`, `communities = ["lethal-company"]`, and
     `[publish.categories] lethal-company = ["modpacks", "ai-generated"]` (both slugs exist there; checked
     against Thunderstore's own category list).
   - **The Code of Conduct** was re-read on 2026-12-08: the `AI Generated` tag is set, the pack ships no code
     and no fix uploads, its links go to the GitHub repository only. (LethalCasinoPlus rewriting LethalCasino's
     DLL is what its rule on other mods' files discourages; that is the mod's own listing, not ours.)
   - **The order**: the version and changelog, the qualifying run, commit, push, CI green; `git tag -a vX.Y.Z`
     and push it (the release check must pass); `build`; copy the zip and `dist/Lethal_Shack_Pack.toml` into the Valheim project's
     `modpack/dist/` and `modpack/publish/` (tell the owner), `shack-publish Lethal_Shack_Pack`, take both
     copies out again; download the package back and compare it byte for byte; install it with a mod manager.
     For 0.5.1 the script ran without a refusal and Thunderstore answered "Successfully published".
   - The permission check of the session may refuse the upload, as it did the first time for the Valheim pack.
     Then the owner runs the one command.
2. **Feedback from players, then 1.0.** What people report from play is fixed here and goes out in 0.x
   releases; 1.0 comes when the owner says the pack is solid.
3. **With a second player, the things one player cannot see** (optional, the owner's): the gambling machine in
   two of Wesley's interiors (the ones in the bundles `atlanticdungeoninterior` and `toystoreinterior`); the
   blast doors of Generic Interiors' bunker checkpoints, its storehouse garage door and the tentacle of Wesley's
   lab; staying in sync in general. A host's log and a client's log can be checked with `scan-log --file`.
4. **Bridges, only for conflicts that testing or play reproduced** (optional). One plugin, `src/ShackBridges`,
   one module per conflict, each loaded only when both mods are present and switchable in config. Released on
   GitHub only; a mod that needs a bridge to work at all stays out of the Thunderstore pack. Candidates:
   DawnLib's fifth step next to DestroyItemInSlotFix, and the prefabs without a network id.
5. **Later:** the controller mod, and original mods for gaps nobody fills.

For reference, what balancing covers: spawn weights and scrap per moon (LunarConfig), event weights (Brutal
Company), casino payouts (CasinoBalanceTweaks), lobby size (MoreCompany), join timeout (LobbyControl). Aim: a
competent crew makes quota most runs.

## What the owner can do now

- Tell the friend with the 16 GB machine that 0.5.2 is up: update the pack in r2modman (or install it fresh) and
  start it once; the first start converts for a few minutes in a console window, and must not be closed.
- Install the pack from Thunderstore in r2modman (new profile, search "Lethal Shack Pack") and play. It is how
  friends install the pack.
- Join with one friend, and look for the things in "Next steps", point 3.
- Look at the pictures the tests took (they are not in the repository). On the PC, `dist/photos/q-moons-1` to
  `q-moons-4` and `dist/photos/q-final` hold the ship landed on every moon, and every spot where a landmine or
  a turret reached into the ship's bounds is pictured by itself.
- Play a casino table and use the ATM; throw a die; drive the Hauler; live through a Brutal Company event.
- Walk the big ship: stairs, ladders, windows and shutters, the reserved item slots.

## Not verified yet

- Anything with more than one player.
- The pack on Windows, and on a PC that really has 16 GB (the player who reported the crash will be the first).
  Every number is from the PC, which never ran short.
- A long sitting with the memory mods (more than five landings), and how the memory grows over one.
- Half-resolution textures, judged by eye (MemoryJanitor): the pictures in `dist/photos/q-052` on the PC were
  taken with them.
- What holds the memory that grows with every landing. It is not Unity's own objects; that it is the
  Direct3D-to-Vulkan layer or the graphics driver is a deduction. A reading of the process's memory map at two
  points of a run would say what kind of memory it is.
- Whether another Brutal Company event enlarges the facility, and the Hell event on moons other than the two
  it was forced on. What a spawned Lurker does to the frame rate.
- Importing the `.r2z` through r2modman's own file dialog (on 2026-12-06 the path was handed to it by script),
  and a game started from r2modman past the Online / LAN choice.
- Starting the game from r2modman's own button with the pack installed from Thunderstore (the install check
  below started it through the test tool, on a copy of r2modman's profile).
- `smoke-test --online` has never been run.
- Starting the game through a Flatpak or Snap Steam (see [SETUP.md](SETUP.md)).
- Anything a person has to do or judge: a gamble's payout, how the ship feels to walk, whether a room is dark.
- Five reserved-slot add-ons are from before v80 (the resolver warns about them). They load and the slot count
  went up, but nobody has used them in a game.

## Machines

A Steam Deck made every run up to 0.4.0. The Linux PC was set up on 2026-12-05 (ordinary Steam install,
Proton GE 11-7, .NET SDK 10 from the distribution) and has made every run since; it is the machine the tests
and the qualifying runs are made on.
