# Testing

Each layer in `pack/modlist.toml` goes through the same loop before the next one is enabled. A machine that has
not run these tests yet is set up with [SETUP.md](SETUP.md).

## 1. Boot test (every change)

```
python3 tools/shackpack.py resolve
python3 tools/shackpack.py boot-test
```

`boot-test` needs no mod manager. It downloads the locked packages into `~/.cache/shackpack`, lays them out the
way r2modman would, starts the game through Steam with that profile, waits until every mod has loaded and the log
has gone quiet, closes the game and prints a triage of the log. Expect `RESULT: clean boot`.

**What it changes on the machine** (Linux with Proton):

- Once: adds `"winhttp"="native,builtin"` to the game's Proton prefix (`pfx/user.reg`), which is what lets the
  mod loader start. r2modman makes the same edit. A backup is written beside it as `user.reg.shackpack.bak`.
- During the test only: copies `winhttp.dll`, `doorstop_config.ini` and `.doorstop_version` into the game folder,
  and removes them when the game closes. The vanilla game is untouched afterwards.

**What it proves, and what it does not.** Left alone, the game stops at the Online / LAN choice and waits for
input. `[pack].boot_helpers` in `pack/modlist.toml` names a small test-only mod (SkipLaunchMode) that the boot test
adds to its own profile to get past that screen; it is never part of the lock file, the `.r2z` or the Thunderstore
package. With it the test runs to the **main menu**: every plugin has loaded and patched, and the level loaders
have registered their content. That is where missing dependencies, version mismatches, failed patches and broken
content bundles show up. Nothing inside a lobby or on a moon is exercised; the solo checklist below covers that.

### Finding which mod causes an error

`boot-test` takes a trial selection, which leaves the lock file alone:

```
python3 tools/shackpack.py boot-test --layers none --add Team-ModA              # one mod on its own
python3 tools/shackpack.py boot-test --layers none --add Team-ModA Team-ModB    # a suspected pair
python3 tools/shackpack.py boot-test --layers foundation --add Team-ModA        # one mod on a layer
python3 tools/shackpack.py boot-test --without Team-ModA                        # the pack minus one mod
```

`--add` accepts any Thunderstore mod, including ones that are not in `modlist.toml`.

Warnings do not fail the scan, but they are printed in full. Read them once per layer and record the ones that
matter in `docs/COMPAT.md`. Harmless, understood errors go in `pack/log-allowlist.txt` with a comment saying why.
Everything else gets fixed, or the mod goes back to the test tier.

### Measuring memory, and a player's first launch

```
python3 -u tools/shackpack.py boot-test --memory-every 10                  # memory every 10 s while it starts
python3 -u tools/shackpack.py boot-test --first-launch --memory-every 10   # as on a player's very first start
python3 -u tools/shackpack.py smoke-test --moons Polarus --memory-report   # what Unity holds, by kind of object
```

Every boot test now prints the most memory the game held while it started and what it held once the menu had
settled. `--first-launch` sets aside the bundle cache that DiFFoZ's patcher keeps in `<game>/Cache/AssetBundles`
(put back when the game closes, or by `cleanup` after a run that was cut off) and empties the profile's
`BepInEx/cache`, where LethalLevelLoader keeps the list of scene bundles it may skip. Give it `--timeout 1800` and
`--menu-timeout 900`: a cold start is slow.

**Every install converts first (from 0.5.2).** Each install rebuilds the test profile from the packages, so the
bundles are LZMA again, and BundleSlimmer rewrites them before BepInEx opens its log: several minutes with nothing
on screen and no log. The boot test and the smoke test see its `.slimming` files under `BepInEx/plugins` and wait
for it: the wait for the log starts again while it works, and the run's `--timeout` grows by the time it took. They
print when it started and when the log opened. `--no-install` reuses the converted profile and starts as fast as
before. BaconMemory makes its copies in `BepInEx/cache` at the main menu of the first start, so a test of the
lighter start players get from the second launch on is a `--no-install` run after a boot test that stayed at the
menu for a few minutes (`--menu-wait 300`). `--first-launch` empties that folder and its copies.

`--memory-report` makes the test plugin log, at the main menu, in orbit and after the last landing, Unity's own
figures: objects by kind and by count, the biggest objects and prefabs, sounds by load type (with the size their
samples take unpacked), and shader copies. A release build reports nothing for sounds, shaders and bundles per
object, which is why sounds are sized from their sample counts.

### Checking the file players install

Before a release, also test the real install path once:

1. `python3 tools/shackpack.py export`
2. r2modman → Profiles → Import / Update → From file → `dist/Lethal_Shack_Pack-<version>.r2z`
   (choose "update existing profile" after the first import).
3. Start modded, wait a few seconds at the menu, quit.
4. `python3 tools/shackpack.py scan-log` — expect `RESULT: clean boot`
   (`--profile NAME` for a profile under another name).

r2modman takes only letters, digits, spaces, `_`, `-` and `.` in a profile name, starting with a letter or
digit; `export` refuses a name it would not accept. r2modman leaves its loader files (`winhttp.dll`,
`doorstop_config.ini`, `.doorstop_version`) in the game folder after "Start modded"; `cleanup` removes them.

This has been done once without a person at the mouse (2026-12-06, the whole trial pack): r2modman is an
Electron program, so it can be started with `--remote-debugging-port=PORT` and its window driven over the
DevTools protocol, clicking its own buttons by their ids. The file dialog cannot be driven that way; the script
replaced r2modman's file choice with the path. Starting r2modman opens its window on the desktop, so say so
first. A game started from r2modman stops at the Online / LAN choice (the boot helper is not in the profile).

## 2. In-game smoke test (every layer)

```
python3 tools/shackpack.py smoke-test --moons Experimentation Gordion Rend
```

This plays a scripted run with the test-only plugin in [src/ShackSmoke](../src/ShackSmoke): it hosts a lobby,
lands on each moon named, stays a while, walks through the main entrance and back, takes off, leaves the lobby
and closes the game. About two minutes per moon. It needs the .NET SDK to build the plugin once
(`~/.dotnet` is fine).

- **LAN mode, this machine only.** No Steam lobby is created and nobody can join. `--online` hosts a private
  Steam lobby instead, for the cases where LAN mode behaves differently.
- **Your saves are not touched.** The run plays on its own save file, and the tool copies the game's whole save
  folder aside before every launch and puts every file back afterwards (the last ten copies are kept in
  `~/.cache/shackpack/save-backups`). Mods keep files of their own in that folder too. Any of them named after
  the test save is removed with it, before and after a run: DawnLib's `DawnLib/ContractShackSmokeSave` holds the
  ship unlockables of that save, and left in place it made the next run start with all the furniture already
  owned. Settings files that mods create there (InputUtils, Emergency Dice and others) stay.
- `--moons all` lands on every registered moon.
- `--enemies` also tries every enemy type, one at a time, on the first moon with an interior: spawn it far from
  the ship, let it live four seconds, then end it the way the game would (kill it if it can die and leave the
  body; otherwise destroy it as a sandworm would; plain despawning is the last resort). The report lists each
  enemy that could not be spawned, and each one that brought a new kind of error into the log. An error that
  keeps repeating is charged only to the enemy it started with. The player cannot die while the sweep runs.
  If the roster is too big for one in-game day, the rest carry over to the next moon with an interior, so give
  a large pack several moons.
- The sweep also asks every enemy what it hands to a creature that looks at it as a threat. The game's Giant
  Sapsucker draws a line to the look transform ("eye") of every threat within about 40 m and throws on every
  frame when one has none. The report names each enemy without one, alive or as a body, and for the sapsucker
  itself which of them were in its reach while it was tried. This does not fail the step; the log scan judges
  the errors. Outside enemies are all spawned at the same spot, so a body left there is in reach of every
  outside enemy tried later on the same moon.
- `--enemies NAME NAME` tries only the named types, in that order (names as the report prints them, such as
  `"Coil Crab" GiantKiwi`), and `--together` keeps each one alive until the last has had its turn. That is the
  quick way to ask what one enemy does to another: about three minutes with `--no-facility --surface 5`, where
  the whole roster takes ten. A name that is on no moon's list fails the step.
- Every run destroys an item that sits in a pocket, once with empty hands and once while a heavier item is in
  the hand, and checks that the item is gone and that the right weight came off the player (step
  `pocket-item`, in orbit, under a second). The game does this when a shell is loaded and mods do it when they
  take an item from a player; several mods rewrite the routine, and a rewrite left half applied throws here.
  The items are put into the slots directly, without the grab animation.
- The count names every network prefab that has no id, which of them holds the one slot they all share, and
  which of them dungeon tiles spawn for every player. More than one registered prefab there is a fault that
  only other players see: they are shown the prefab that holds the slot in place of the others.
- `--furnish` buys every ship unlockable before the first landing (furniture, upgrades, suits), one at a time, by
  sending what the terminal sends, without spending credits. Each one then appears where its mod puts it. The
  report lists any that could not be bought or that brought a new kind of error.
- `--all-entrances` goes in and back out through every way into the facility, not only the main entrance: fire
  exits, and doors that mods add.
- After leaving the lobby the test looks for ship objects that are still alive at the main menu, and fails the
  last step if it finds one. A mod that leaves one behind makes the game throw on every frame there.
- When the test has finished it tells the game to quit. If the game's process is still there 60 seconds later
  (`--quit-wait`), the tool closes it and says so in the report. That does not fail the run, but it is a finding:
  a player would see a game that Steam still shows as running after they quit. A run with `--moons none` (host,
  leave, quit; about a minute and a half) is the quick way to ask this question of a selection of mods.
- For every landing the report lists what mods spawned there besides scrap and enemies (the casino and its
  tables at the Company, for example), names any of it that has a solid part inside the ship's bounds and by how
  much, and names what is still there once the ship is back in orbit. None of this fails a step: the ship's
  bounds are a box around hull and catwalk, so a small overlap can be air, and a mod's manager object created on
  the first landing is meant to stay (those are marked "no shape"). Look at the pictures before deciding.
- `--photos NAME` saves pictures of the landed ship after every landing, to `dist/photos/NAME`: the hull from four
  sides and from above, every floor inside from its far corners, and the view around the ship. A building that a
  mod spawned for the landing (the casino) is pictured the same way, outside and on each floor inside, and so is
  any spot where something that arrived reaches into the ship's bounds. They are taken with the game's spectator
  camera, so nothing on screen changes. Use them to look for what a log cannot show: stairs that lead nowhere,
  furniture in a wall, a building that did not appear or that stands in the ship. The step also reports the size
  of the ship's bounds and how many floors it found.
- The report says how far the run got and which step each error happened in. It also counts what the mods
  registered (moons, enemy types, items, vehicles, ship unlockables), which is a quick way to see that a content
  layer actually arrived.
- The report ends with the game's memory, read from outside the game as each step ended: the memory of its
  process, its video memory, all video memory in use on the card, and what the machine has left, at the main
  menu, in orbit, after the first and the last landing, with the average each further landing added and the
  highest of each. An NVIDIA card gives the game's own video memory; an AMD or Intel one gives only the
  card's total. A game that needs more than
  the machine has does not log an error first, so when a run stops in the middle of a step the last reading
  before it went is printed too. Nothing here fails a run; the numbers are for comparing selections and
  machines. Linux only.
- From inside the game the test plugin adds Unity's own counters to every landing, read in orbit before the
  lever is pulled and again after take-off: the memory Unity's objects use, what Unity holds reserved for them,
  and the scripts' heap. The readings from outside cannot tell memory that is still in use from memory Unity
  has freed and kept for later; these can. "Used" that is higher after every take-off is a leak; "reserved"
  that only ever rises is how Unity behaves.
- `pack/sweep-skip.txt` names enemy types that the sweep of every type leaves out, as `Name :: why`: for an
  enemy that is known to be broken and that nothing in the pack as shipped can spawn (the Lurker of Welcome To
  Ooblterra, which is unfinished and throws on every frame). The report lists what was left out and why, and
  `--enemies Name` still tries it, which is how to see whether the reason still holds.
- Five seconds after every landing the test counts the facility's powered lights: how many the game listed,
  how many of those no longer exist, and how many exist but were never switched on although the power is
  on. The game switches them on by walking its list and stops for good at an entry that has been destroyed,
  which logs one exception and may leave rooms dark. The report names every landing where a light was gone
  or left off.
- When an entrance does not let the player in, the step's failure names the interior, because a door without
  another side is the interior's doing; an accepted fault can then be tied to the interior. A player who is
  killed at a door is not counted against that door.
- The count names every network prefab that has another networked object inside it. Unity sends only the
  outer one to the other players when such a prefab is spawned.
- Two enemies are despawned instead of killed in the sweep, and the report says so: the game's Cadaver Bloom and
  the Assimilated Employee of Wesley's moons come out of a player and hand the body back when they die, and one
  that the sweep spawned has no such player. For any other enemy whose removal throws, the report names the
  kind of exception and the code it came from.
- **A long run is also a long session.** `--moons all` with the whole pack is about a hundred landings in one
  sitting of the game, far more than a crew plays, and the game's memory grows with every landing. The first
  such run stopped at landing 72 with a crash inside the game (see [COMPAT.md](COMPAT.md)). To cover every moon,
  split the list over runs of 30 to 40 moons: `--moons NAME NAME ...` takes parts of names.
- The tool looks for a running game by the game's file name in every command line on the machine. A shell
  command that starts a run and also mentions that file name (in a `pgrep`, say) counts as a running game and
  the run refuses to start.

`pack/accepted-faults.txt` is the allowlist's counterpart for steps: a step that fails for a reason the pack
owner has accepted, written as `step :: what its detail has to say`. Such a step is marked `acc.` in the report
and does not fail the run; the headline then reads "PASSED, with N accepted fault(s)". A step that fails with
any other detail, a step that never finished or a run that was stopped early still fails. The step keeps
running, so the report shows the day the fault is gone, and the entry is then taken out.

If a run is cut off (the tool is killed, the machine sleeps), `python3 tools/shackpack.py cleanup` removes the
loader files from the game folder and deletes the test save. It leaves the rest of the save folder alone unless
you add `--restore-saves`, because someone may have played in the meantime.

`pack/log-baseline.txt` holds the warnings and errors the game prints with no mods at all, so the log triage only
shows what mods add. Refresh it after a game update:

```
python3 tools/shackpack.py smoke-test --layers none --add BepInEx-BepInExPack --moons all --save-baseline
```

**What it does not prove.** It cannot tell by itself that something looks wrong (a floating staircase, a
misplaced window); `--photos` gives pictures to judge that from, but someone still has to look at them. It
cannot tell that a gamble pays out the right amount, or that two players stay in sync. Those stay on the
checklists below.

## 3. Solo checklist

Host a lobby alone and tick off whatever the enabled layers add. Items marked ⚙ are covered by the smoke test.

**Foundation**
- The count also names every plugin that BepInEx lists but that was never started (Unity could not create it).
  Such a plugin does nothing, and a mod that walks the list of plugins can fail at it: that is how Wesley's
  Interiors on v81 and LethalModDataLib's start-up error were tied together.
- [ ] Lobby can be created with more than 4 slots (MoreCompany).
- [ ] ⚙ Land on Experimentation and on Rend; enter and leave the facility; take off.
- [ ] In-game mod settings menu (LethalConfig) opens.
- [ ] Frame rate and load time feel no worse than vanilla.

**Inventory, terminal, social**
- [ ] Flashlight, walkie, weapon, spray paint and key go to their reserved slots.
- [ ] Ship storage chute accepts and returns items.
- [ ] Terminal is fully usable with the gamepad only (buy an item, route to a moon).
- [ ] Emote wheel, suit rack paging. (Spectating enemies after death is out since 0.5.0: SpectateEnemies is on trial.)

**Ship**
- [ ] Ship is enlarged; stairs, doors, ladder and windows work; nothing floats or clips
      (`smoke-test --photos ship` gives pictures of the hull and of each floor to check first).
- [ ] Furniture, terminal, charging station, storage chute and monitors are reachable
      (⚙ `--furnish` buys every unlockable; by hand: use a few).
- [ ] ⚙ Take-off and landing on a vanilla and a modded moon. By hand: items stay on the ship.

**Casino and gambling**
- [ ] Casino loads at the Company (⚙ the report lists what was spawned there, and `--photos` pictures the hall); slots,
      roulette, blackjack and the wheel can be played and pay out.
- [ ] You can walk from the ship into the casino: its porch stands 1.2 m from the widened ship's catwalk.
- [ ] ATM deposits and withdrawals change the crew's credits correctly.
- [ ] Gambling machine at the Company; Emergency Dice roll; lottery ticket; shotgun roulette.

**Enemies**
- [ ] Hoarding bug says "yippee".
- [ ] ⚙ Every enemy type spawns without errors (`smoke-test --enemies`). By hand: a few of them move and attack.

**Moons, interiors, weather**
- [ ] ⚙ Moon catalogue lists the new moons; land on every one (`smoke-test --moons all`).
- [ ] Each interior pack generates at least once without a stuck loading screen (the report names the interior
      each landing got).
- [ ] A modded weather type appears and ends.

**Vehicles**
- [ ] Buy the Company Hauler; drive it, carry passengers and scrap, take it back to the ship.
- [ ] Cruiser still works alongside it.

**Chaos**
- [ ] A Brutal Company event triggers and is announced.

## 4. Multiplayer

- [ ] Two players: join, land, loot, sell, complete a quota cycle. No desync, no stuck loading.
- [ ] Full lobby (9+): same run. Late joiners connect; nobody times out on join.
- [ ] Collect `BepInEx/LogOutput.log` from the host and one client; run
      `python3 tools/shackpack.py scan-log --file <path>` on each.

## Trying a test-tier mod

```
python3 tools/shackpack.py boot-test --with-test Team-Name
```

The trial uses the same local test profile and leaves the lock file alone. If the mod passes, change its `tier`
to `"use"` (or remove the `tier` key) and record the outcome in `docs/COMPAT.md`. To hand a trial build to
someone else, `export --with-test Team-Name` writes a separate `…-trial.r2z` with its own profile name.
