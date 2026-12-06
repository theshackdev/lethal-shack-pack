# Status

Last rewritten 2026-12-06, on the Linux PC. This page is the handoff between sessions and between machines:
rewrite it at the end of every session. How to work is in [CLAUDE.md](../CLAUDE.md); a machine that has not run
the tests yet starts with [SETUP.md](SETUP.md).

## Where things stand

`main` is the released 0.4.0 plus milestone 0.5.0 in progress: the enemies, vehicles and chaos layers are
enabled, and the trial run on the PC is done. **0.5.0 is not released and not ready**: two conflicts wait for a
decision about which mods stay (below), and the qualifying run on the Deck has not been made. Nothing is left
running and the game folder is clean.

Released, all as GitHub pre-releases, nothing on Thunderstore:

| Tag | What it added |
|---|---|
| `v0.1.0` | foundation: loader, libraries, performance, big lobbies |
| `v0.2.0` | inventory, terminal on a controller, social |
| `v0.3.0` | large ship (2-Story Ship and Wider Ship, windows, furniture) |
| `v0.4.0` | casino and gambling |

Layers in `pack/modlist.toml` (version `0.5.0`; the lock holds 132 packages, 125 plugins, 886 MB):

| Layer | Mods (use / on trial) | State |
|---|---|---|
| foundation | 30 / 0 | Released in v0.1.0 |
| qol | 16 / 3 | Released in v0.2.0. BetterUtilitySlot stays on trial (fails next to DawnLib). SpectateEnemies stops working next to Brutal Company (below) |
| ship | 6 / 2 | Released in v0.3.0. ShipHatch stays on trial (leaves its hatch behind at the main menu) |
| casino | 10 / 4 | Released in v0.4.0. Nobody has played a table |
| enemies | 26 / 4 | Enabled, trial run done on the PC. 72 enemy types register and all of them spawn. SolidLib, which Surfaced needs, stops the game's outside music (below) |
| vehicles | 6 / 2 | Enabled, trial run done on the PC. The Company Hauler is in the store; nothing has bought or driven one |
| chaos | 9 / 0 | Enabled, trial run done on the PC. Nobody has seen a Brutal Company event |
| moons | 19 / 12 | Not started |

**What ran last (2026-12-05 and 06, Linux PC).**

- Boot tests of 0.5.0: 125 plugins, main menu after 46 s from a fresh config, log scan clean. Getting there took
  one fix and one allowlist entry: RollingGiant does not start on a new install next to LethalPerformance, so
  `pack/config/nomnomab.rollinggiant.cfg` now ships its config; and CruiserTunes says three times at every start
  that it has no songs.
- `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances`: **every step passed**,
  96 ship unlockables bought, three of three entrances used on both facility moons, all 72 enemy types spawned.
  The log scan did **not** pass: 31 errors of 7 kinds. Five kinds are understood and harmless and are on the
  allowlist now; with those the same log scans down to the two conflicts below.
- After that run the game did not close by itself, and the tool waited 36 minutes for it. The tool now waits 60
  seconds and closes it (`--quit-wait`). Three host-only runs afterwards closed normally, so it has been seen
  once and is not explained.

Everything is in [COMPAT.md](COMPAT.md), with four new report drafts in [UPSTREAM.md](UPSTREAM.md).

**Machines.** The Deck made every run up to 0.4.0. The Linux PC was set up on 2026-12-05 (ordinary Steam
install, Proton GE 11-7, .NET SDK 10 from the distribution) and made every run for 0.5.0 so far. Timings from
the PC say nothing about the Deck.

## Next steps

These follow the way of working in [CLAUDE.md](../CLAUDE.md): bigger steps, a release per milestone, trial runs
on the PC and the qualifying run on the Deck.

### Milestone 0.5.0: enemies, vehicles and chaos together

1. **Two decisions about which mods stay. Both are the owner's.** Neither error is on the allowlist, so the log
   scan fails until each is settled one way or the other.
   - **SpectateEnemies and Brutal Company do not work together.** Brutal Company makes placeholder enemies, one
     of them with a space at the end of its name, and SpectateEnemies stops registering enemies when it meets
     it, so no real enemy can be spectated. Choices: move `AllToasters-SpectateEnemies` to the test tier
     (suggested: Brutal Company is the centre of the chaos layer, and SpectateEnemies does nothing while both
     are in); or move Brutal Company out; or keep both, allowlist the error and accept that spectating enemies
     is off.
   - **SolidLib stops the game's outside music.** It comes in with Surfaced, and its replacement for the game's
     outside-music routine throws every time. Choices: keep Surfaced, allowlist the error and note in the
     changelog that the pack has no daytime or evening music (suggested: Surfaced is a large share of the new
     enemies, and the loss is a few music cues); or move `SurfacedTeam-Surfaced` to the test tier until SolidLib
     is fixed.

   A mod goes to the test tier with `tier = "test"` and a `note` in `pack/modlist.toml`; an accepted error goes
   into `pack/log-allowlist.txt` with a comment saying why. Then `resolve`.
2. Trial run again on the PC, about 15 minutes:
   `boot-test`, then `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances`.
   The log scan has to come out clean this time. Things to read in the report:
   - "The game did not close by itself". If that line comes back, find what it needs: the same run without
     `--enemies`, then `--layers foundation qol ship casino enemies`, then adding `vehicles` and `chaos`.
   - "networked objects in orbit": 404 before the first landing, 488 after the sweep, 510 after the next. That is
     Poltergeist's leftover helper per enemy, as measured before; decide whether Poltergeist stays.
   - Three bee hives were kept as scrap after the sweep landing, unexplained.
3. Also still open from this milestone, none of it blocking: CruiserTunes has no songs unless players add their
   own (keep it for its radio settings, or drop it); which enemies StarlancerEnemyEscape lets outside (by default
   few); the Buttery Fixes radar error did not appear, but nothing destroyed a live Butler either.
4. Qualifying run on the Deck with the same options plus `--photos`, then: findings into `COMPAT.md`, a
   changelog entry with "Tested" and "Not tested yet", commit, push, CI green, `git tag -a v0.5.0`, push the tag,
   check the release. The Deck has not started this pack yet: its first start downloads 350 MB of new packages.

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

## What the owner can do now

First, the two decisions at the top of "Next steps". Then, on v0.4.0, what no test can do and what does not wait
for the next layer:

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

- SpectateEnemies cannot register enemies next to Brutal Company Minus Extra Reborn. Open: the owner's call.
- SolidLib (with Surfaced) throws in place of the game's outside music, so none plays. Open: the owner's call.
- RollingGiant does not start on a new install next to LethalPerformance. Fixed by shipping its config.
- After one full run with the 0.5.0 mods the game did not close when told to quit. Seen once, not explained.

Report drafts for other people's mods are in [UPSTREAM.md](UPSTREAM.md): Buttery Fixes, ShipHatch, Emergency
Dice (two), Poltergeist, RollingGiant, SolidLib, SpectateEnemies and Brutal Company. None has been filed.

## Not verified yet

- Importing the `.r2z` into r2modman.
- Anything a person has to do or judge (the list above).
- `smoke-test --online` has never been run.
- Starting the game through a Flatpak or Snap Steam (see [SETUP.md](SETUP.md)). The ordinary install on a
  desktop Linux now works (Proton GE).
- Pack 0.5.0 on the Deck: nothing of it has run there yet.
- Anything the new layers add that a person has to do: drive the Hauler and the Cruiser, see a Brutal Company
  event, meet the new enemies, hear a hoarding bug say yippee.
- The measurement of "nearest to the ship" has given one value so far (the casino, 1.2 m), which agrees with
  the pictures. It has not met a case where something really stands inside the ship.
- Five reserved-slot add-ons are from before v80 (the resolver warns about them). They load and the slot count
  went up, but nobody has used them in a game. Give them an `ack` in `modlist.toml` once someone has.
- Anything with more than one player.
