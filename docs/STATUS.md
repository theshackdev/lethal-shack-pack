# Status

Last rewritten 2026-12-06, on the Linux PC. This page is the handoff between sessions and between machines:
rewrite it at the end of every session. How to work is in [CLAUDE.md](../CLAUDE.md); a machine that has not run
the tests yet starts with [SETUP.md](SETUP.md).

## Where things stand

`main` is the released 0.4.0 plus milestone 0.5.0: the enemies, vehicles and chaos layers are enabled, and the
full trial run on the PC has passed every step with a clean log scan. **0.5.0 is not released yet: the
qualifying run on the Deck has not been made.** Nothing else blocks it. **Decided by the owner on 2026-12-06 (evening): two faults of the moons layer are accepted for now**, DawnLib
next to DestroyItemInSlotFix and three prefabs without a network id ("Milestone 0.6.0" below).
The Giant Sapsucker errors are settled:
Biodiversity's Coil Crab set them off, and the Coil Crab is switched off in the pack's config until that is
fixed upstream. Separate from 0.5.0, and older than it: on the PC the game does not close after furniture from
the Utility Furniture Pack has been bought. Nothing is left running and the game folder is clean.

**Decided by the owner on 2026-12-06 (afternoon):** balancing and the multiplayer shakedown are the owner's own
and are not steps of this plan any more; the pack is to be finished without waiting for them. And **the whole
pack has to install from Thunderstore and r2modman**: Wesley's 2.4 GB bundle, which r2modman cannot install, is
replaced by his 50 separate moon packages. The price is Wesley's story: its ending, its notes on the moons and
one joke moon are only in the bundle ([COMPAT.md](COMPAT.md), "Install problems"). **r2modman has since
installed the whole pack** (the evening of 2026-12-06): all 222 packages in four minutes, no error, and what it
installed is what the tests install.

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
| enemies | 26 / 4 | Enabled, trial runs done on the PC. 71 enemy types register and all of them spawn (Biodiversity's Coil Crab is switched off: it breaks the game's Giant Sapsucker). SolidLib, which Surfaced needs, stops the game's outside music; accepted so that Surfaced can stay |
| vehicles | 6 / 2 | Enabled, trial runs done on the PC. The Company Hauler is in the store; nothing has bought or driven one |
| chaos | 9 / 0 | Enabled, trial runs done on the PC. Brutal Company events have run in the tests (DoorFailure, Hell, NeedyCats); nobody has played through one |
| moons | 71 / 11 | Not enabled. Trial runs on the PC: it loads (162 plugins, 105 moons, 95 enemy types, 953 items), hosts, and ten modded moons passed every step (six from six authors, four of Wesley's). r2modman installs the whole pack. The two kinds of error from the boot are real conflicts, accepted by the owner for now. The messages from the landings are placed, all but one |

**Decided by the owner on 2026-12-06.** SpectateEnemies goes to the test tier, because Brutal Company is the
centre of the chaos layer and the two do not work together. Surfaced stays, and with it SolidLib, whose error is
on the allowlist: the pack has no daytime or evening outside music until SolidLib is fixed.

**What ran last (2026-12-05 and 06, Linux PC).**

- Boot tests of 0.5.0: clean from a fresh config. One fix on the way: RollingGiant does not start on a new
  install next to LethalPerformance, so `pack/config/nomnomab.rollinggiant.cfg` ships its config.
- `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances`, five times. Every step
  passed every time; what changed was the log.
  - First run: 31 errors of 7 kinds. Five kinds harmless and allowlisted, two real conflicts, since decided
    (SpectateEnemies on trial, SolidLib's error accepted).
  - Second run: 3 one-off messages from Unity itself. Two are placed and allowlisted. **One is not**: `Failed
    to call AnimationEvent Invoke of class EnemyAnimationEvent`, once, enemy unknown. It has not come back in
    the three runs since. It is not on the allowlist, so a run fails on it if it does.
  - Third run: the Giant Sapsucker errors came back, 198 of them, and the sweep's new check named the cause: a
    dead Coil Crab 16 m from the sapsucker. Two more new kinds, both placed: the Coil Crab's shell made Unity
    warn 16,472 times in a storm, and the game's entrance check threw twice on the second landing because of
    the furniture pack's ship fire exit (harmless, allowlisted). First run with Brutal Company events:
    DoorFailure, Hell and NeedyCats on Experimentation, 21 enemies alive at landing and the day already late.
  - Fourth run, with the crab's own `EnableCoilCrab = false`: not enough. That setting leaves the crab
    registered, the sweep spawned it, and the sapsucker threw 185 times with the body 7 m away.
  - **Fifth run, with `CoilCrabHandler = false` in `pack/config/com.github.biodiversitylc.Biodiversity.cfg`:
    clean.** 71 enemy types (the crab and its shell are gone), all of them spawned, 96 unlockables bought, three
    of three ways into the facility on both moons, a stormy Rend, and no error in the scan that is not on the
    allowlist. 15 minutes.
- **The Giant Sapsucker and the Coil Crab.** The sapsucker draws a line to the "eye" of every threat within
  about 40 m, dead ones included, and throws on every frame when one has none. Biodiversity's Coil Crab is the
  only enemy in the pack that hands over none. StarlancerAIFix, suspected at first, has nothing to do with it.
  Two short runs on Experimentation did not show the fault (the crab was not in the sapsucker's search when the
  report looked); both full runs on Rend did. A report for Biodiversity is drafted.
- **The sweep got three things on the way**: it names every enemy without a look transform, alive or as a
  body, and what is in the sapsucker's reach; `--enemies NAME NAME` tries only the named types; `--together`
  keeps them alive side by side, three minutes a run ([TESTING.md](TESTING.md)).
- **After every full run the game did not close by itself**, and 25 short runs on 2026-12-06 found why. It is
  not 0.5.0: it is the **Utility Furniture Pack**, in the pack since 0.3.0. Once its furniture has been bought,
  Unity logs its normal shutdown and the game's main thread keeps running. Landings, the enemy sweep and the
  Company all close normally; `--moons none --furnish` hangs, with the 0.4.0 mods too, and with nothing but
  foundation and that one mod. Its walls alone are enough, and with the walls switched off it still hangs, so no
  single setting cures it. The Deck's earlier runs with `--furnish` ended in the normal time. The tool waits
  60 seconds and closes the game itself (`--quit-wait`).

- **Evening of 2026-12-06: the r2modman import, then the two open boot errors of the moons layer.** r2modman
  imported and started the whole pack (Milestone 0.6.0 below). Four short runs after that, three minutes each:
  the whole pack fails the new `pocket-item` step; the released 0.5.0 selection passes it and scans clean; the
  whole pack without DestroyItemInSlotFix passes it; Generic Interiors alone logs its six duplicate-prefab
  lines. Every run closed by itself, and the test profile is back on the 0.5.0 selection.
- **The smoke test got two things on the way**: the `pocket-item` step, in every run, and a line in the count
  that names network prefabs without an id ([TESTING.md](TESTING.md)).
- **Late evening: the faults accepted, the landing messages placed.** A hosted run of the whole pack without a
  landing ends with exit code 0, and so would the landing run on Auralis, Etern and Ooblterra with the entries
  that its own log led to (every step passed; the scan of its log is clean now).

Everything is in [COMPAT.md](COMPAT.md), with nine new report drafts in [UPSTREAM.md](UPSTREAM.md).

**Machines.** The Deck made every run up to 0.4.0. The Linux PC was set up on 2026-12-05 (ordinary Steam
install, Proton GE 11-7, .NET SDK 10 from the distribution) and made every run for 0.5.0 so far. Timings from
the PC say nothing about the Deck.

## Next steps

These follow the way of working in [CLAUDE.md](../CLAUDE.md): bigger steps, a release per milestone, trial runs
on the PC and the qualifying run on the Deck.

### Milestone 0.5.0: enemies, vehicles and chaos together

1. **Qualifying run on the Deck**, the one thing left before the tag:
   `smoke-test --moons Experimentation Rend Gordion --enemies --furnish --all-entrances --photos NAME`. The
   Deck has not started this pack yet: its first start downloads 350 MB of new packages. Things to read in the
   report:
   - "Enemies that give a Giant Sapsucker nothing to look at" should be empty. A name there is another enemy
     with the Coil Crab's fault: the same handling (a setting, a report).
   - Whether the game closes by itself. On the PC it does not once furniture is bought (step 2); on the Deck it
     did up to 0.4.0.
   - New one-off messages. With 71 enemy types every run meets different ones; place each before it goes on
     the allowlist. One is waiting since the second PC run: `Failed to call AnimationEvent Invoke of class
     EnemyAnimationEvent`, enemy unknown, not allowlisted.
   - "networked objects in orbit": on the PC 404 before the first landing, 510 after the sweep, 526 after the
     next. That is Poltergeist's leftover helper per enemy, as measured before; decide whether Poltergeist
     stays.

   Then: findings into `COMPAT.md`, a changelog entry with "Tested" and "Not tested yet", commit, push, CI
   green, `git tag -a v0.5.0`, push the tag, check the release. The changelog entry has to say four things
   players will notice: no outside music (SolidLib), spectating enemies is gone for now (SpectateEnemies on
   trial), the Cruiser's radio mod plays only songs they add themselves, and Biodiversity's Coil Crab is
   switched off until its mod is fixed.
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
   few); the Buttery Fixes radar error did not appear, but nothing destroyed a live Butler either; three bee
   hives were kept as scrap after the sweep landing of the first run, unexplained.

### Milestone 0.6.0: moons, interiors and weather

Started on the PC on 2026-12-06 with trial selections (`--all-layers`); the layer is not enabled in
`modlist.toml` and the lock is untouched. The packages are in the PC's cache (6.4 GB).

Done so far:

- **It boots and hosts.** 173 packages (6.0 GB), 163 plugins. The main menu is ready after 135 s on this PC
  (314 s on the very first start, while the bundles are unpacked). Hosted once without landing: 108 levels, 97
  enemy types, 954 items, 213 unlockables.
- **Wesley's Interiors needs DunGenReferenceFixer.** Its plugin was built before v80 moved the dungeon library
  into its own file and cannot start on v81, with nothing else installed either; LethalModDataLib, which
  Wesley's Moons uses for saved progress, then throws at start-up. DunGenReferenceFixer cures both and has moved
  from the test tier into the layer.
- **Wesley's Moons come as his 50 separate packages** (the owner's decision, above). Hosted and landed on four
  of them (Galetry, Infernis, Etern, Cosmocos): every step passed. 222 packages, 6.3 GB, the largest 630 MB; 105
  levels, 95 enemy types, 953 items. A trial profile file for r2modman with the whole pack is written by
  `python3 tools/shackpack.py export --all-layers`.
- **r2modman installs the whole pack.** r2modman 3.2.21 on the PC imported that trial file on 2026-12-06: its
  review knew all 222 packages, and downloading, unpacking and copying 6.3 GB took four minutes without an
  error. Its profile holds 1,842 files; 1,841 are the same, byte for byte, as in the test tool's install of the
  same selection, the one that differs is a licence text, and the pack's four config files arrived unchanged.
  Started with r2modman's own "Start modded": 162 plugins loaded, and the only error in the log is the DawnLib
  one below. Two limits, both in [COMPAT.md](COMPAT.md): r2modman was driven by script and given the file's
  path in place of its file dialog, and the game was left at the Online / LAN choice. One fault of ours came
  out and is fixed: r2modman refuses a profile name with brackets or a comma, which the trial export wrote.

Next, in this order:

1. **Done: two conflicts, accepted by the owner on 2026-12-06 ("Accept both for now").** Both kinds of error in
   the boot log are placed, both are real, and no setting cures either. They are on the allowlist with the
   reason, the failing `pocket-item` step is in `pack/accepted-faults.txt`, and a hosted run of the whole pack
   without a landing now passes with a clean scan. The changelog of the moons release has to name both.
   - **DawnLib next to DestroyItemInSlotFix** (which JLL pulls in): DawnLib's rewrite of the routine that
     destroys an item in a player's slot is left half-made. Shown by the new `pocket-item` step: with empty
     hands the routine throws and the item stays; with another item in the hand, that item's weight comes off.
     Moons that take an item out of a player's pockets (JLL's item remover) and the shotgun loading a shell go
     through it. Without DestroyItemInSlotFix everything is right, and JLL loads without it.
   - **Three prefabs without a network id**: GamblersMod's gambling machine, and a key spawner and a nutcracker
     spawner of Wesley's Interiors. They share the id 0, the machine holds it, and dungeon tiles spawn the other
     two for every player. So other players would be shown a gambling machine in two of Wesley's interiors where
     the host has those spawners. Not seen: it needs a second player, in the interiors of the bundles
     `atlanticdungeoninterior` and `toystoreinterior`.

   Three reports are drafted for the authors. What stays possible later: a bridge of ours on GitHub for each,
   which the Thunderstore pack must not need, and for the first an `.r2z` with DestroyItemInSlotFix switched
   off (a Thunderstore package cannot switch off another mod's dependency). Take the allowlist and
   accepted-fault entries out when a fixed mod is in the lock. The other eight duplicate-prefab lines were the
   same prefab shipped twice by one mod (Generic Interiors, Wesley's Interiors) and are allowlisted as harmless,
   and so is the one plugin BepInEx skips in Tolian's Moons (an empty double in `AmbientToggle.dll`).
2. **Done, all but one: what the first landings logged.** Nine modded moons have passed every step by now.
   Nine kinds of message from them are placed from the mods' and the game's code and are on the allowlist, each
   with its reason ([COMPAT.md](COMPAT.md)); the three saved landing logs scan clean. **One stays open on
   purpose**: an exception in the game's enemy search routine, twice on Infernis and not since. A run fails on
   it when it comes back. On Auralis all three entrances lead in and back out, so Emergency Dice's fire-exit
   message there is not a dead door; Vaporization and Bozoros have not been run with `--all-entrances` yet.
   Still unlooked-at: HazardsOutside put a landmine inside the ship's bounds on Vaporization. The pictures of
   Auralis, Etern and Ooblterra are in `dist/photos/moons-check` on the PC for the owner's eye (the terrain
   message is about how the far ground is drawn).
3. Enable `moons` in `modlist.toml`, set the version, `resolve`, `boot-test`.
4. Then `--moons all`. With 107 moons that is over three hours with the game on the screen, so it runs when the
   owner is away. Liquidation is skipped by the tool: it is an unfinished moon of the base game and landing
   there never ends.
5. The eleven mods on trial in this layer (interiors from before v80, extra moon sets) are tried after the
   layer itself is clean, a few at a time with `--with-test`. Their pages were read on 2026-12-06 and what
   matters is in [COMPAT.md](COMPAT.md), "Unproven on v81": one moon of Beanie's is said to load very slowly
   next to Universal Radar, Kenji's Taldor has a gimmick that can break modded interiors (a setting), two
   interior mods are deprecated with no replacement, and one is an unofficial port without stated permission,
   which needs the owner's yes before it is tried.
6. Qualify on the Deck and release as above. The changelog entry has to say three things: that Wesley's story
   (notes, ending) is not in the pack, and why; that an item in a pocket cannot be taken or destroyed properly
   while DawnLib and DestroyItemInSlotFix overlap (moons that take an item from you, and the weight after
   loading the shotgun); and that players other than the host may see a gambling machine in two of Wesley's
   interiors. This is the layer where the Deck's limits show: record frame rate
   on a heavy moon, landing time, peak memory and the size of the asset-bundle cache in `COMPAT.md`. Its first
   start will take several minutes at the main menu while the bundles are unpacked.

### After that

**Decided by the owner on 2026-12-06:** balancing and the multiplayer shakedown are the owner's own, done by
playing, and are no longer steps of this plan. The pack gets finished without waiting for them; what the owner
reports from play is fixed here when it comes in. For reference, what they cover:

- Balance for 9+ players: spawn weights and scrap per moon (LunarConfig), event weights (Brutal Company), casino
  payouts (CasinoBalanceTweaks), lobby size (MoreCompany), join timeout (LobbyControl), render scale and culling
  for the Deck as host. Aim: a competent crew makes quota most runs.
- Multiplayer: two players, then a full lobby. A host's log and a client's log can be checked with
  `scan-log --file`.

What is left after the moons milestone:

1. **Bridges, only for conflicts that testing or play reproduced.** One plugin, `src/ShackBridges`, one module
   per conflict, each loaded only when both mods are present and switchable in config. Released on GitHub only.
   A mod that needs a bridge to work at all stays out of the Thunderstore pack.
2. **v1.0.0 on Thunderstore.** The owner creates the account and the `TheShackDev` team and uploads the zip
   from `shackpack.py build` through the web form, with the categories `Modpacks` and `AI Generated`. The
   `.r2z` import into r2modman worked on 2026-12-06 with the whole trial pack; import the release's own file
   once more before the upload. Installing the Thunderstore package itself can only be tried after it.
3. **Later:** the controller mod, and original mods for gaps nobody fills (a slot machine in the terminal,
   playing as an enemy after death, new vehicles).

## What the owner can do now

On v0.4.0, what no test can do and what does not wait for the next layer:

- Import `Lethal_Shack_Pack-0.4.0.r2z` from the Releases page into r2modman, by hand through its file dialog.
  r2modman has now imported the whole trial pack from the same kind of file, but with the path handed to it by
  script; it is how friends will install the pack.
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
- Biodiversity's Coil Crab hands the game's Giant Sapsucker no look transform, and a sapsucker near one, alive
  or dead, throws on every frame. Its shell also floods the log in a storm. The Coil Crab is switched off in the
  pack's config; report drafted.

- Moons layer: Wesley's Interiors' plugin cannot start on v81 without DunGenReferenceFixer, and LethalModDataLib
  fails with it. Fixed by adding that mod.
- Moons layer: DawnLib's rewrite of `DestroyItemInSlot` is left half-made next to JacobG5's DestroyItemInSlotFix
  (a JLL dependency). Proven in a game: destroying a pocketed item throws with empty hands, and takes the wrong
  weight off with another item in the hand. Accepted by the owner for now; report drafted.
- Moons layer with the casino layer: GamblersMod's gambling machine and two of Wesley's interior props have no
  network id and share one slot; other players would see a gambling machine in place of those props. Not seen
  (needs a second player). Accepted by the owner for now; reports drafted.

Report drafts for other people's mods are in [UPSTREAM.md](UPSTREAM.md): Buttery Fixes, ShipHatch, Emergency
Dice (two), Poltergeist, RollingGiant, SolidLib, SpectateEnemies, Brutal Company, the Utility Furniture Pack,
Biodiversity, Wesley's Interiors (two: with LethalModDataLib, and its prefabs without a network id), GamblersMod,
SmartEnemyPathfinding and DawnLib.
None has been filed.

## Not verified yet

- Importing the `.r2z` through r2modman's own file dialog (on 2026-12-06 the path was handed to it by script),
  and on the Deck. A game started from r2modman has not been taken past the Online / LAN choice.
- Installing the pack as a Thunderstore package: that cannot be tried before the upload.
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
