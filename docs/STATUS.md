# Status

Last rewritten 2026-12-06, on the Linux PC. This page is the handoff between sessions and between machines:
rewrite it at the end of every session. How to work is in [CLAUDE.md](../CLAUDE.md); a machine that has not run
the tests yet starts with [SETUP.md](SETUP.md).

## Where things stand

`main` is the released 0.4.0 plus milestone 0.5.0 in progress: the enemies, vehicles and chaos layers are
enabled, and two full trial runs on the PC passed every step. **0.5.0 is not released and not ready.** Open, in
this order: the scan has not yet come out clean on a fresh full run; the Giant Sapsucker threw on every think step
in one sweep of four, and what set it off is not found (it is not StarlancerAIFix; the sweep now names the cause
if it happens again); one message in a log has not been placed; and the qualifying run on the Deck has not been
made. Separate from 0.5.0, and older than it: on the PC the game does not close after furniture from the
Utility Furniture Pack has been bought. Nothing is left running and the game folder is clean.

Released, all as GitHub pre-releases, nothing on Thunderstore:

| Tag | What it added |
|---|---|
| `v0.1.0` | foundation: loader, libraries, performance, big lobbies |
| `v0.2.0` | inventory, terminal on a controller, social |
| `v0.3.0` | large ship (2-Story Ship and Wider Ship, windows, furniture) |
| `v0.4.0` | casino and gambling |

Layers in `pack/modlist.toml` (version `0.5.0`; the lock holds 131 packages, 124 plugins, 886 MB):

| Layer | Mods (use / on trial) | State |
|---|---|---|
| foundation | 30 / 0 | Released in v0.1.0 |
| qol | 15 / 4 | Released in v0.2.0. BetterUtilitySlot stays on trial (fails next to DawnLib). SpectateEnemies went on trial for 0.5.0: it cannot register enemies next to Brutal Company |
| ship | 6 / 2 | Released in v0.3.0. ShipHatch stays on trial (leaves its hatch behind at the main menu) |
| casino | 10 / 4 | Released in v0.4.0. Nobody has played a table |
| enemies | 26 / 4 | Enabled, trial runs done on the PC. 72 enemy types register and all of them spawn. SolidLib, which Surfaced needs, stops the game's outside music; accepted so that Surfaced can stay |
| vehicles | 6 / 2 | Enabled, trial runs done on the PC. The Company Hauler is in the store; nothing has bought or driven one |
| chaos | 9 / 0 | Enabled, trial runs done on the PC. Nobody has seen a Brutal Company event |
| moons | 19 / 12 | Not started |

**Decided by the owner on 2026-12-06.** SpectateEnemies goes to the test tier, because Brutal Company is the
centre of the chaos layer and the two do not work together. Surfaced stays, and with it SolidLib, whose error is
on the allowlist: the pack has no daytime or evening outside music until SolidLib is fixed.

**What ran last (2026-12-05 and 06, Linux PC).**

- Boot tests of 0.5.0: clean from a fresh config. One fix on the way: RollingGiant does not start on a new
  install next to LethalPerformance, so `pack/config/nomnomab.rollinggiant.cfg` ships its config.
- `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances`, twice. Both times
  every step passed, all 72 enemy types spawned and all three ways into the facility worked on both moons.
  - First run: 31 errors of 7 kinds. Five kinds harmless and allowlisted, two real conflicts, since decided.
  - Second run, after the decisions: 3 errors of 3 kinds, all new one-off messages from Unity itself. Two are
    placed and allowlisted. **One is not**: `Failed to call AnimationEvent Invoke of class EnemyAnimationEvent`,
    once, enemy unknown. It is not on the allowlist, so a run fails on it if it comes back.
  - The second run's furniture step bought 1 unlockable instead of 96: DawnLib had kept the first run's
    purchases under the test save's name. The tool now removes such files before and after a run, so the next
    run is a real furniture test again.
- **After both full runs the game did not close by itself**, and 25 short runs on 2026-12-06 found why. It is
  not 0.5.0: it is the **Utility Furniture Pack**, in the pack since 0.3.0. Once its furniture has been bought,
  Unity logs its normal shutdown and the game's main thread keeps running. Landings, the enemy sweep and the
  Company all close normally; `--moons none --furnish` hangs, with the 0.4.0 mods too, and with nothing but
  foundation and that one mod. Its walls alone are enough, and with the walls switched off it still hangs, so no
  single setting cures it. The Deck's earlier runs with `--furnish` ended in the normal time. The tool now waits
  60 seconds and closes the game itself (`--quit-wait`); the first time it waited 36 minutes.
- One of those short runs, a sweep of all 72 enemy types on one moon, logged **297 errors from the game's own
  Giant Sapsucker**, one per think step for the five seconds it lived. The two full runs did not have them.
  Not allowlisted.
- **Follow-up on the sapsucker, later on 2026-12-06: not seen again, cause not found.** The sapsucker draws a
  line to the "eye" of every threat within about 40 m and throws when one has none. Two runs with a new check in
  the sweep: 69 enemy types on Experimentation (clean scan, no sapsucker errors; the day ended before Tulip
  Snake, Urchin and Vermin), and a Coil Crab kept alive with a sapsucker spawned on the same spot (clean). StarlancerAIFix's nine
  enemies all have an eye, so it is no longer the suspect. Biodiversity's Coil Crab has none, by its own code,
  but the sapsucker's search does not find the crab, so that does no harm as things are. The sweep now names
  every enemy without an eye and what was in the sapsucker's reach, and `--enemies NAME NAME --together` puts
  named enemies side by side in three minutes ([TESTING.md](TESTING.md)).

Everything is in [COMPAT.md](COMPAT.md), with five new report drafts in [UPSTREAM.md](UPSTREAM.md).

**Machines.** The Deck made every run up to 0.4.0. The Linux PC was set up on 2026-12-05 (ordinary Steam
install, Proton GE 11-7, .NET SDK 10 from the distribution) and made every run for 0.5.0 so far. Timings from
the PC say nothing about the Deck.

## Next steps

These follow the way of working in [CLAUDE.md](../CLAUDE.md): bigger steps, a release per milestone, trial runs
on the PC and the qualifying run on the Deck.

### Milestone 0.5.0: enemies, vehicles and chaos together

1. Trial run again on the PC, about 15 minutes:
   `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances`. The log scan has to
   come out clean. Things to read in the report:
   - **The Giant Sapsucker.** If `NullReferenceException` in `GiantKiwiAI.CheckLOSForCreatures` comes back, the
     report has a line "In reach of the GiantKiwi while it was tried" that names the threat without an eye, and
     a list of every enemy without one (so far only the Coil Crab, which the sapsucker does not see). That names
     the mod; then a setting, a report, or the test tier. If the errors are there and that line is not, the
     cause is not a threat's eye: look at the sapsucker's own eggs next, which the same routine reads. If the
     run is clean, it stays as seen once and not explained, and off the allowlist.
   - "The game did not close by itself" will be there on the PC as long as the furniture pack is in. It costs
     a minute and does not fail the run.
   - New one-off messages. With 72 enemy types every run meets different ones; place each before it goes on
     the allowlist. One is waiting from the second full run: `Failed to call AnimationEvent Invoke of class
     EnemyAnimationEvent`, enemy unknown, not allowlisted.
   - "networked objects in orbit": 407 before the first landing, 507 after the sweep, 544 after the next. That
     is Poltergeist's leftover helper per enemy, as measured before; decide whether Poltergeist stays.
   - Three bee hives were kept as scrap after the sweep landing of the first run, unexplained.
2. **The furniture pack and the game that does not close.** Not a 0.5.0 matter, but it should be known before
   the next release. Two checks say whether it is this PC's Proton:
   - on the Deck, `smoke-test --moons none --furnish` (two minutes; the report says so if the game hangs);
   - on the PC, the same after switching Lethal Company from Proton GE to Valve's Proton in Steam (the owner's
     to change).

   Then the owner chooses: leave the pack in and say so in the notes, move it to the test tier (58 pieces of
   furniture and the ship's fire exit go), or find the groups to switch off: each group alone on foundation,
   about two minutes a run, with the pack's `[Store Toggle]` settings.
3. Still open from this milestone, none of it blocking: CruiserTunes has no songs unless players add their own
   (keep it for its radio settings, or drop it); which enemies StarlancerEnemyEscape lets outside (by default
   few); the Buttery Fixes radar error did not appear, but nothing destroyed a live Butler either.
4. Qualifying run on the Deck with the same options as step 1 plus `--photos`, then: findings into `COMPAT.md`,
   a changelog entry with "Tested" and "Not tested yet", commit, push, CI green, `git tag -a v0.5.0`, push the
   tag, check the release. The Deck has not started this pack yet: its first start downloads 350 MB of new
   packages. The changelog entry has to say three things players will notice: no outside music (SolidLib),
   spectating enemies is gone for now (SpectateEnemies on trial), and the Cruiser's radio mod plays only songs
   they add themselves.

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

On v0.4.0, what no test can do and what does not wait for the next layer:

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

- SpectateEnemies cannot register enemies next to Brutal Company Minus Extra Reborn. On trial since 0.5.0.
- SolidLib (with Surfaced) throws in place of the game's outside music, so none plays. Accepted; allowlisted.
- RollingGiant does not start on a new install next to LethalPerformance. Fixed by shipping its config.
- On the PC the game does not close once furniture from the Utility Furniture Pack has been bought. In the pack
  since 0.3.0; not seen on the Deck. Open.
- The Giant Sapsucker threw on every think step in one sweep of four. Not seen again and not explained;
  StarlancerAIFix is cleared. Open.

Report drafts for other people's mods are in [UPSTREAM.md](UPSTREAM.md): Buttery Fixes, ShipHatch, Emergency
Dice (two), Poltergeist, RollingGiant, SolidLib, SpectateEnemies, Brutal Company and the Utility Furniture Pack.
None has been filed.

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
