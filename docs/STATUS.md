# Status

Last rewritten 2026-12-05, on the Steam Deck. This page is the handoff between sessions and between machines:
rewrite it at the end of every session. How to work is in [CLAUDE.md](../CLAUDE.md); a machine that has not run
the tests yet starts with [SETUP.md](SETUP.md).

## Where things stand

`main` is the released 0.4.0 plus documentation and one tool change (the tool now finds Steam on other Linux
installs). Nothing is half done and nothing is left running.

Released, all as GitHub pre-releases, nothing on Thunderstore:

| Tag | What it added |
|---|---|
| `v0.1.0` | foundation: loader, libraries, performance, big lobbies |
| `v0.2.0` | inventory, terminal on a controller, social |
| `v0.3.0` | large ship (2-Story Ship and Wider Ship, windows, furniture) |
| `v0.4.0` | casino and gambling |

Layers in `pack/modlist.toml` (version `0.4.0`; the lock holds 77 packages, 70 plugins, 535 MB):

| Layer | Mods (use / on trial) | State |
|---|---|---|
| foundation | 30 / 0 | Released in v0.1.0 |
| qol | 16 / 3 | Released in v0.2.0. BetterUtilitySlot stays on trial (fails next to DawnLib) |
| ship | 6 / 2 | Released in v0.3.0. ShipHatch stays on trial (leaves its hatch behind at the main menu) |
| casino | 10 / 4 | Released in v0.4.0. The casino appears at the Company and is removed at take-off. Nobody has played a table |
| enemies | 26 / 4 | Not enabled. One trial boot: 113 packages (745 MB), 103 plugins, main menu after 48 s, one error from the RollingGiant fork (below). Never run in a game |
| moons | 19 / 12 | Not started |
| vehicles | 6 / 2 | Not started |
| chaos | 9 / 0 | Not started |

The run that qualified 0.4.0 was `smoke-test --moons Gordion Experimentation Rend --furnish --all-entrances
--photos casino`: every step passed, 91 ship unlockables bought, three of three entrances used on both facility
moons, no errors in the log. A second run with `--enemies` spawned all 29 of the game's own enemy types with the
new layers installed, also without errors.

**Machines.** Every run so far was on the Steam Deck. The Linux PC has run nothing yet.

## Next steps

These follow the way of working in [CLAUDE.md](../CLAUDE.md): bigger steps, a release per milestone, trial runs
on the PC and the qualifying run on the Deck.

### Milestone 0.5.0: enemies, vehicles and chaos together

1. In `pack/modlist.toml` set `enabled = true` on `enemies`, `vehicles` and `chaos`, set `[pack].version` to
   `0.5.0`, then `resolve`.
2. `boot-test`. One error is already known and fails the run, so it does get looked into: **RollingGiant (the
   SoftDiamond fork) throws `FileNotFoundException` in `Plugin.Awake` → `RemoveOldSettings`**. It copies
   `BepInEx/config/nomnomab.rollinggiant.cfg`, which a fresh profile does not have, and the exception leaves
   `Awake`, so the rest of its start-up may not have run. Cheapest checks first: is a second boot clean
   (`boot-test --no-install`), and does the enemy count in the smoke test's census include the Rolling Giant? If it
   never starts on a fresh install, ship an empty `nomnomab.rollinggiant.cfg` in `pack/config/` or drop the fork.
3. If the three layers together give errors that are hard to place, split them: `boot-test --layers foundation
   qol ship casino enemies`, then add `vehicles`, then `chaos`.
4. Trial run:
   `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances`. With a big roster the
   enemy sweep carries over to the next moon that has an interior, so give it several. Things to read in the
   report, all with their background in [COMPAT.md](COMPAT.md):
   - Buttery Fixes' Butler radar throws every frame if a live Butler is destroyed. StarlancerEnemyEscape, which
     is in this layer, lets indoor enemies outside, where that can happen.
   - Poltergeist leaves one invisible networked object behind for every enemy. The report prints "networked
     objects in orbit: N before, M after" for each landing; with dozens of new enemy types that number will jump.
     Decide then whether Poltergeist stays.
   - A bee hive turned up inside the ship once (Rend, third landing of the 0.4.0 run) and was never explained.
     The report names "items that appeared inside the ship".
   - The census should show the new vehicles. Nothing in the test buys or drives one; that is a hand check.
5. Qualifying run on the Deck with the same options plus `--photos`, then: findings into `COMPAT.md`, a
   changelog entry with "Tested" and "Not tested yet", commit, push, CI green, `git tag -a v0.5.0`, push the tag,
   check the release.

### Milestone 0.6.0: moons, interiors and weather

1. A decision comes first. r2modman 3.2.21 failed three times to download Wesleys_Moons (2.4 GB). Either list
   Wesley's moons as their standalone packages (each under 350 MB) or tell players to use the Gale mod manager.
2. Enable `moons`, set the version, `resolve`, `boot-test`.
3. A short trial first: a handful of modded moons from different authors. Two things have never met a modded
   moon and may be wrong for them:
   - the check before the lever is pulled (`Application.CanStreamedLevelBeLoaded`). If every modded moon reports
     "its scene is not available", the check needs changing for LethalLevelLoader moons;
   - day length. DawnLib and LethalLevelLoader both patch day speed and DawnLib's patch loses.
4. Then `--moons all`. With about 100 moons that is over three hours with the game on the screen, so it runs
   when the owner is away. Liquidation is skipped by the tool: it is an unfinished moon of the base game and
   landing there never ends.
5. The twelve mods on trial in this layer (interiors from before v80, extra moon sets) are tried after the
   layer itself is clean, a few at a time with `--with-test`.
6. Qualify on the Deck and release as above. This is the layer where the Deck's limits show: record frame rate
   on a heavy moon, landing time, peak memory and the size of the asset-bundle cache in `COMPAT.md`.

### After that

1. **Balance for 9+ players.** Spawn weights and scrap per moon (LunarConfig), event weights (Brutal Company),
   casino payouts (CasinoBalanceTweaks), lobby size (MoreCompany), join timeout (LobbyControl), render scale and
   culling for the Deck as host. Aim: a competent crew makes quota most runs.
2. **Multiplayer shakedown.** Two players, then a full lobby. Collect the host's log and one client's log and
   run `scan-log --file` on both.
3. **Bridges, only for conflicts that testing reproduced.** One plugin, `src/ShackBridges`, one module per
   conflict, each loaded only when both mods are present and switchable in config. Released on GitHub only. A
   mod that needs a bridge to work at all stays out of the Thunderstore pack.
4. **v1.0.0 on Thunderstore.** The owner creates the account and the `TheShackDev` team and uploads the zip
   from `shackpack.py build` through the web form, with the categories `Modpacks` and `AI Generated`. One real
   import of the `.r2z` into r2modman has to work before that.
5. **Later:** the controller mod, and original mods for gaps nobody fills (a slot machine in the terminal,
   playing as an enemy after death, new vehicles).

## What the owner can do now, on v0.4.0

None of this waits for the next layer, and all of it is what no test can do.

- Import `Lethal_Shack_Pack-0.4.0.r2z` from the Releases page into r2modman. The format has only been checked
  against r2modman's source, and it is how friends will install the pack.
- Play a casino table and use the ATM; throw a die; scratch a lottery ticket.
- Walk from the ship into the casino at the Company (the porch stands 1.2 m from the widened ship's catwalk).
- Walk the big ship: stairs, ladders, windows and shutters, the reserved item slots.
- Join with one friend.
- Look at the pictures the tests took (`dist/photos/` on the Deck; they are not in the repository).

## Findings that matter most

All of them, with dates and details, are in [COMPAT.md](COMPAT.md).

- BetterUtilitySlot fails next to DawnLib. On trial.
- ShipHatch leaves its roof hatch behind when you quit to the menu, then throws every frame. On trial.
- AsyncLoggers downloaded `sqlite3.dll` at first launch. Switched off in `pack/config/AsyncLoggers/Config.cfg`.
- Poltergeist, and Emergency Dice through its Poltergeist add-on, leave one networked object behind per enemy
  or die. Measured in orbit: 261 objects before a landing with the enemy sweep, 291 after, 292 after the next.
- Emergency Dice throws once when a lobby is left (known upstream as its issue 28) and logs an error at the
  Company while the crew owns the furniture pack's ship fire exit. Both are on the allowlist. It also fetches
  joke text from its author's site every round; whether that is acceptable is the owner's call.
- LethalCasinoPlus rewrites LethalCasino's DLL on disk at every start to repair it for v81.
- LethalLevelLoader holds the main menu and the ship lever until its bundles are loaded, and adds 9950 to the
  lobby version number.

Report drafts for other people's mods are in [UPSTREAM.md](UPSTREAM.md): Buttery Fixes, ShipHatch, Emergency
Dice (two) and Poltergeist. None has been filed.

## Not verified yet

- Importing the `.r2z` into r2modman.
- Anything a person has to do or judge (the list above).
- `smoke-test --online` has never been run.
- Starting the game through a Flatpak or Snap Steam (see [SETUP.md](SETUP.md)).
- The measurement of "nearest to the ship" has given one value so far (the casino, 1.2 m), which agrees with
  the pictures. It has not met a case where something really stands inside the ship.
- Five reserved-slot add-ons are from before v80 (the resolver warns about them). They load and the slot count
  went up, but nobody has used them in a game. Give them an `ack` in `modlist.toml` once someone has.
- Anything with more than one player.
