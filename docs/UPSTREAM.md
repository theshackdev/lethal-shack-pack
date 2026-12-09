# Reports for other people's mods

Problems found in other people's mods while testing this pack, written up so they can be sent to the mod's
author. Each one is a draft until someone files it; the status line says where it stands. The matching entry in
[COMPAT.md](COMPAT.md) says what the pack does in the meantime.

These drafts were written with AI help from the test logs and the mods' code. Read one through before sending
it, and say so in the report if the author's project asks for that.

---

## Buttery Fixes: the Butler radar throws every frame after a Butler is destroyed while alive

- **Status:** not filed
- **Where:** https://github.com/ButteryStancakes/ButteryFixes/issues (no existing report found on 2026-12-05)
- **Versions:** Buttery Fixes 1.17.27, Lethal Company v81

**Title:** `EnemyRadar.Refresh` throws `NullReferenceException` every frame once a live Butler is destroyed

**Text:**

With `scanImprovements` on, `EnemyRadar` keeps a list of Butlers and removes one only after it has died
(`isEnemyDead`) or when the round resets. If a Butler's object is destroyed while it is still alive, its entry
stays in the list, and `Refresh` then reads `knife.position` on a Transform that no longer exists. That throws
on every frame until the ship takes off.

How to reproduce:

1. Host a game and land on any moon.
2. Spawn a Butler (for example with `RoundManager.SpawnEnemyGameObject`).
3. Remove it without killing it: `RoundManager.Instance.DespawnEnemyOnServer(butler.NetworkObject)`.

Result: `NullReferenceException` at `ButteryFixes.Utility.EnemyRadar.Refresh` on every frame. One run logged it
14,485 times before take-off.

I found this with an automated test that despawned each enemy after spawning it, not in ordinary play. In
ordinary play it needs something that destroys a Butler instead of killing it. The game does that itself in
`KillEnemy` when `destroy` is true and the enemy type has `canBeDestroyed` set, which the Butler's has; mods
that despawn enemies or let indoor enemies outside make that easier to reach.

Suggested fix: in `Refresh`, treat an entry whose `butler` (or `knife`) is gone the same way as one whose
`radarIcon` is gone: destroy the icon if it is still there and remove the entry.

---

## ShipHatch: the roof hatch survives leaving the lobby and throws every frame at the main menu

- **Status:** not filed
- **Where:** the Thunderstore page for `BLUJAY_LETHAL_MODS-ShipHatch` gives no source or issue link. Ask the
  author where they take reports (the Lethal Company Modding Discord is the usual place).
- **Versions:** ShipHatch 1.0.0, LethalLib 1.2.0, Lethal Company v81

**Title:** After buying the Roof Hatch, `ShipRoofHatch(Clone)` is not removed with the lobby and throws at the main menu

**Text:**

Once the Roof Hatch has been bought, leaving the lobby does not remove the hatch object. At the main menu it
throws `NullReferenceException` in `AutoParentToShip.MoveToOffset` on every frame (about 590 times in five
seconds here). It happens with ShipHatch alone on top of its dependencies, with or without other ship mods.

How to reproduce:

1. Host a game, buy the Roof Hatch from the terminal.
2. Quit to the main menu.
3. Look at the log.

What I found: after returning to the menu, one object of the lobby is still alive, `ShipRoofHatch(Clone)`. Its
`hideFlags` are `HideAndDontSave` and it belongs to no scene. The prefab is made with LethalLib's
`NetworkPrefabs.CreateNetworkPrefab`, which sets `HideAndDontSave` on the prefab, and a copy made with
`Instantiate` inherits those flags. An object with `DontSave` set is not unloaded when the lobby's scenes are,
so it stays and its `AutoParentToShip` keeps running with no ship to attach to.

I did not go on to host a second lobby, so I have not seen what the leftover hatch does there.

Suggested fix: clear the flags on the spawned copy, for example `gameObject.hideFlags = HideFlags.None;` at the
top of `HatchController.Awake`.

---

## Emergency Dice Updated: `NullReferenceException` when a lobby is left

- **Status:** not filed
- **Where:** as a comment on the existing report, https://github.com/slayer6409/Emergency-Dice-Updated/issues/28
  ("NullReferenceException error", open since 2026-10-18). The author asked there for a log; this answers that.
- **Versions:** Emergency Dice Updated 1.14.2, Lethal Company v81

**Comment text:**

I get the same error once when I leave a lobby as host (every run so far). The log:

```
NullReferenceException: Object reference not set to an instance of an object
MysteryDice.Patches.StartOfRoundPatch.ResetSettingsShared () (at ./Patches/StartOfRoundPatch.cs:156)
MysteryDice.Networker.OnNetworkDespawn () (at ./Networker.cs:564)
Unity.Netcode.NetworkBehaviour.InternalOnNetworkDespawn ()
```

The cause looks like the order in `Networker.OnNetworkDespawn`: it sets `Instance = null` first and then calls
`StartOfRoundPatch.ResetSettingsShared()`, which uses `Networker.Instance.resetAudioPlaces()`. That throws, so
everything after that line in `ResetSettingsShared` is skipped when leaving: the lever shake, `Fly.CanFly`, the
select-effect menu, the neck fixes, the meteor overrides and `StopAllCoroutines`. The current `master` has the
same order.

Calling `ResetSettingsShared()` before clearing `Instance` (or checking `Networker.Instance` for null inside
it) should fix it.

I have not seen the crash or freeze the report mentions; here the game carries on to the main menu.

---

## Poltergeist: enemy and item interactors are never removed, so they pile up all session

- **Status:** not filed
- **Where:** https://github.com/coderCleric/Poltergeist/issues (no existing report found on 2026-12-05)
- **Versions:** Poltergeist 1.2.12, Lethal Company v81

**Title:** Enemy and prop interactors outlive their enemy or item and accumulate for the whole session

**Text:**

`AddInteractorForEnemies` and `AddInteractorForProp` spawn a networked interactor as a child of every enemy and
of every noisemaker, boombox, radar booster and remote. When that enemy or item is despawned (killed and cleaned
up, or removed at take-off), the interactor is not destroyed with it: Netcode moves it to the root (the log says
`NetworkObject #… moved to the root because its parent NetworkObject #… is destroyed`) and it stays spawned, with
no parent, until the lobby closes.

What I measured as host, counting `NetworkManager.SpawnManager.SpawnedObjects` in orbit:

- 261 objects before a landing in which 29 enemies (one of each vanilla type) were spawned and removed;
- 291 after take-off. The objects left over have no parent and are named after their enemy or item:
  `BaboonHawkEnemyInteractor`, `BlobInteractor`, `ButlerEnemyInteractor`, `CentipedeInteractor`,
  `FlowermanInteractor`, `ForestGiantInteractor` and so on, and one `CashRegisterItemInteractor`. The log of that
  run has 37 of Netcode's "moved to the root" warnings;
- 292 after the next landing, so they are not cleaned up later either.

A landing without any of that left two `DocileLocustBeesInteractor` behind the same way. Not every interactor
stays: in another run a `HairdryerInteractor` was gone after take-off.

Each one is small, but the number grows by about one for every enemy that spawns, so a long session with a big
lobby ends up with hundreds of them, and every late joiner is sent all of them.

Suggested fix: on the server, despawn the interactor when its parent is gone, for example in
`NetworkedInteractible.Update` once setup is done and `transform.parent == null`.

---

## Emergency Dice Updated: the Poltergeist add-on leaves one helper object per die

- **Status:** not filed
- **Where:** https://github.com/slayer6409/Emergency-Dice-Updated/issues (no existing report found on 2026-12-05).
  If the Poltergeist report above is fixed in `NetworkedInteractible` itself, this one may be fixed with it; say so
  in the report.
- **Versions:** Emergency Dice Updated 1.14.2 (its `DicePoltergeistCompat.dll`), Poltergeist 1.2.12, Lethal Company v81

**Title:** DicePoltergeistCompat: `GhostInteractiblePrefab` objects stay spawned after their die is gone

**Text:**

With Poltergeist installed, `DieBehaviourPatch` spawns a networked `GhostInteractiblePrefab` as a child of every
die. When a die is despawned at take-off (left in the facility), its helper is moved to the root by Netcode and
stays spawned with no parent for the rest of the session. As host I counted them in orbit after each landing:
every helper that was spawned with a landing was still there afterwards (four after one landing and four more
after the next in one run; two and one in another).

Suggested fix: despawn the helper on the server when the die goes, for example from the die's `OnDestroy` or
`OnNetworkDespawn`.

---

## RollingGiant (SoftDiamond fork): does not start on a new install next to LethalPerformance

- **Status:** not filed
- **Where:** the fork's repository, https://github.com/TheSoftDiamond/lc-rolling-giant, has issues switched off
  (checked 2026-12-05). Ask the author where they take reports (the Lethal Company Modding Discord is the usual
  place), or send the one-line fix below as a pull request.
- **Versions:** RollingGiant 2.6.3, LethalPerformance 1.5.3, BepInExPack 5.4.2305, Lethal Company v81

**Title:** `Plugin.Awake` throws `FileNotFoundException` on the first start of a new profile when LethalPerformance is installed

**Text:**

On the first start of a new profile that also has LethalPerformance, RollingGiant logs

```
[Message:Rolling Giant] Removing old settings... (0 != 11)
FileNotFoundException: Could not find file '…\BepInEx\config\nomnomab.rollinggiant.cfg'.
System.IO.File.Copy (System.String sourceFileName, System.String destFileName, System.Boolean overwrite)
RollingGiant.Plugin.RemoveOldSettings ()
RollingGiant.Plugin.Awake ()
```

and never reaches `Plugin nomnomab.rollinggiant is loaded!`. The exception leaves `Awake` before `LoadAssets`,
the netcode setup and the Harmony patches, so the mod does nothing in that session. The second start works.

`RemoveOldSettings` runs whenever the stored config version is not the current one, which is always true on a
new install, and it copies the config file to `.bak` before clearing it. BepInEx normally writes the file when
the first setting is bound, so the file is there. LethalPerformance changes that: its patcher sets
`SaveOnConfigSet` to false on every `ConfigFile` and writes config files later in the background, so at this
point the file does not exist yet. It is written later during the same start, which is why only the first start
fails.

How to reproduce:

1. A new profile with only RollingGiant and LethalPerformance (no `nomnomab.rollinggiant.cfg` in
   `BepInEx/config`).
2. Start the game and read the log: the exception above.
3. The same profile without LethalPerformance starts cleanly, and so does a second start with it.

Suggested fix: make the backup only when there is a file to back up, for example
`if (File.Exists(configFile)) File.Copy(configFile, backupFile, true);`. The `File.WriteAllText` on the next
line creates the file either way. The current `master` has the same code.

---

## SolidLib: its outside-music patch throws every time, so the game's outside music never plays

- **Status:** not filed
- **Where:** the Thunderstore pages of `SolidStone-SolidLib` and `SurfacedTeam-Surfaced` give no source or issue
  link. Ask in the Surfaced thread of the Lethal Company Modding Discord where they take reports.
- **Versions:** SolidLib 1.3.1 (pulled in by Surfaced 1.7.1), Lethal Company v81

**Title:** `SoundManager_Patch.SPlayRandomOutsideMusic_Prefix` throws `FieldAccessException` on every call

**Text:**

With SolidLib installed, each time the game wants to play its outside music the log gets

```
FieldAccessException: Field `SoundManager:timeSincePlayingLastMusic' is inaccessible from method
`SolidLib.Patches.SoundManager_Patch:SPlayRandomOutsideMusic_Prefix (SoundManager,bool&)'
(wrapper dynamic-method) SoundManager.DMD<SoundManager::PlayRandomOutsideMusic>(SoundManager,bool)
TimeOfDay+<playSoundDelayed>d__110.MoveNext ()
```

and no music plays: the prefix replaces `PlayRandomOutsideMusic` (it returns false), and it reads and writes
`timeSincePlayingLastMusic`, which is private in the game. SolidLib's assembly was built without the attributes
that let Mono skip that check (`SecurityPermission(SkipVerification = true)` and `UnverifiableCode`; Surfaced's
own DLL has both), so the method fails as soon as it is called. That takes the moon-music feature with it, and
the game's ordinary daytime and evening music too, on every moon.

How to reproduce: host a game with SolidLib installed, land, and stay until the game schedules outside music
(it happened within a minute of landing on Experimentation here).

Suggested fix: build SolidLib with `<AllowUnsafeBlocks>true</AllowUnsafeBlocks>`, which adds those attributes
when compiling against a publicized game assembly, or reach the field through Harmony's `AccessTools` / a
`___timeSincePlayingLastMusic` parameter.

---

## SpectateEnemies: one enemy name that ends in a space stops every enemy from being registered

- **Status:** not filed
- **Where:** https://github.com/EBro912/SpectateEnemies/issues (look for an existing report first)
- **Versions:** SpectateEnemies 2.9.1, Brutal Company Minus Extra Reborn 2.2.2, BepInExPack 5.4.2305, Lethal
  Company v81

**Title:** `PopulateSettings` throws `ArgumentException` when an `EnemyType` has a name with a leading or trailing space

**Text:**

`SpectateEnemies.PopulateSettings` binds one config entry per `EnemyType` it finds with
`Resources.FindObjectsOfTypeAll<EnemyType>()`, using the enemy's name as the key. `SanitizeEnemyName` removes
quotes, backslashes and square brackets, but BepInEx also refuses a key that starts or ends with whitespace:

```
ArgumentException: Cannot use whitespace characters at start or end of section and key names
BepInEx.Configuration.ConfigDefinition..ctor (System.String section, System.String key)
BepInEx.Configuration.ConfigFile.Bind[T] (...)
SpectateEnemy.SpectateEnemies.PopulateSettings ()
SpectateEnemy.Patches.QuickMenuManager_Patches.Postfix ()
```

The exception ends the loop, so every enemy after that one gets no entry, and `GetSetting` answers false for an
enemy without one: it cannot be spectated. Here the name came from Brutal Company Minus Extra Reborn, which
creates an empty `EnemyType` for each modded enemy its events mention that is not installed, one of them named
`"Gallenarma "` with a space at the end. Those placeholders come first in the list, so the config ended up with
about twenty entries, all of them placeholders, and none of the game's own enemies.

How to reproduce: SpectateEnemies with Brutal Company Minus Extra Reborn 2.2.2, host a lobby, read the log.

Suggested fix: trim the name in `SanitizeEnemyName` and skip empty names, or put the `Bind` in a `try` so one
bad name costs one enemy and not the rest.

---

## Brutal Company Minus Extra Reborn: an enemy name with a trailing space

- **Status:** not filed
- **Where:** https://github.com/TheSoftDiamond/BrutalCompanyMinusExtraReborn/issues (no existing report found
  on 2026-12-05)
- **Versions:** Brutal Company Minus Extra Reborn 2.2.2

**Title:** The Gallenarma event asks for the enemy as `"Gallenarma "` (space at the end)

**Text:**

One `MonsterEvent` is created with the enemy name `"Gallenarma "`. When that enemy is not installed,
`Assets.GetEnemy` makes an empty `EnemyType` with exactly that name, and other mods that use enemy names as
config keys then fail on it; SpectateEnemies stops registering enemies altogether (BepInEx does not allow a key
that ends in whitespace). If the space is there to match the enemy's real name in Wesley's Moons, trimming the
name given to the placeholder would avoid the problem without changing the lookup.

---

## Utility Furniture Pack: after its furniture has been bought, the game does not close on quit (Linux, Proton GE)

- **Status:** not filed
- **Where:** the Thunderstore page of `MelanieMelicious-MelanieMelicious_Utility_Furniture_Pack` gives no issue
  link; its README says the author can be found in the Lethal Company Modding Discord.
- **Versions:** Utility Furniture Pack 2.0.6, BepInExPack 5.4.2305, Lethal Company v81, Linux with Proton GE 11-7
  on an NVIDIA card. Not seen on a Steam Deck with Valve's Proton. Not tried on Windows.

**Title:** With furniture from the pack bought (the walls are enough), the game process stays after quitting

**Text:**

On one Linux machine the game does not exit after a session in which furniture from the pack was bought. Unity's
`Player.log` ends with its usual `Input System module state changed to: Shutdown.` and never reaches the memory
report that follows on a normal exit. The process then stays with its main thread running and every other
thread asleep, and Steam keeps showing the game as running until the process is killed.

How I narrowed it down (host a LAN lobby, buy every ship unlockable, leave, quit; nothing else):

- no mods, or the libraries without the pack: the game closes;
- the libraries plus this pack only: it does not close;
- only `Enable Moveable Ship Parts` on: it closes;
- only `Enable Fire Exit` on: it closes;
- only `Enable Walls` on (all 15 walls bought, default types): it does not close;
- every group on except `Enable Walls`: it does not close either, so the walls are not the only pieces involved.

I have not found which other groups do it, which wall types, or what the engine is doing at that point; the
pack's own code has nothing that runs at shutdown. Two runs on a Steam Deck that bought the same furniture ended
normally, so it may depend on the Proton build or the graphics driver. If it helps I can try single groups or
send the logs.

## Biodiversity: the Coil Crab gives the Giant Sapsucker no look transform, and its shell floods the log in a storm

- **Status:** not filed
- **Where:** https://github.com/BiodiversityLC/Biodiversity/issues (no existing issue mentions the Coil Crab, the
  sapsucker or `IVisibleThreat`; checked 2026-12-06)
- **Versions:** Biodiversity 0.2.95 from Thunderstore (the plugin logs itself as 0.3.0), BepInExPack 5.4.2305,
  Lethal Company v81. Seen as host, in a pack of 124 plugins; the first part follows from the Coil Crab's own code
  and the game's, with no other mod involved.

**Title:** Coil Crab returns no look transform as a visible threat, so a Giant Sapsucker near one throws every frame

**Text:**

The Coil Crab implements the game's `IVisibleThreat`, and its `GetThreatLookTransform` returns nothing. The Mic
Bird in the same mod returns its eye there.

The game's Giant Sapsucker (`GiantKiwiAI.CheckLOSForCreatures`) collects every visible threat within about 40 m
and draws a line to each one's look transform. It does not check that there is one, and it does this before it
asks whether the threat is dead. With a Coil Crab in reach, alive or as a body, the sapsucker throws a
`NullReferenceException` on every frame it looks and does nothing else for as long as that lasts:

```
NullReferenceException: Object reference not set to an instance of an object
(wrapper dynamic-method) GiantKiwiAI.DMD<GiantKiwiAI::CheckLOSForCreatures>(GiantKiwiAI,UnityEngine.Vector3,bool,bool)
(wrapper dynamic-method) GiantKiwiAI.DMD<GiantKiwiAI::AttackIfThreatened>(GiantKiwiAI,bool,UnityEngine.Vector3,single,bool)
GiantKiwiAI.DoAIInterval ()
EnemyAI.Update ()
```

(The two top frames are dynamic methods because other mods in the pack patch them; Buttery Fixes is one.)

How I saw it: on Rend, a Coil Crab was killed and a Giant Sapsucker spawned near the body about a minute later.
The body was 16 m from the sapsucker, and the log had 198 of these exceptions in the four seconds the sapsucker
lived. It does not happen every time; the sapsucker skips this check in some of its idle states. Returning the
crab's eye, or its own transform, from `GetThreatLookTransform` should be enough.

A second thing from the same run, which I understand less well. Rend was stormy. About a second after the crab
died, Matty's Fixes logged once

```
LethalLib/com.github.biodiversitylc.Biodiversity/Coil-shell Failed to make prefab Mesh Readable!
```

and from then until take-off, six minutes later, Unity logged `Particle System is trying to spawn on a mesh with
zero surface area` 16,472 times. The crab adds its shell to the storm's list of metal objects, so my reading is
that lightning picked the shell and the game shaped its warning sparks on a mesh it cannot use for that. I have
not tried it without Matty's Fixes.

## Wesley's Interiors: the plugin cannot start on v81, and LethalModDataLib fails because of it

- **Status:** not filed
- **Where:** the Thunderstore page of `Magic_Wesley-WesleysInteriors` gives no issue link; the author is reached
  through the Lethal Company Modding Discord. For the second half, LethalModDataLib's tracker:
  https://github.com/MaxWasUnavailable/LethalModDataLib/issues (no existing issue mentions it, checked 2026-12-06;
  the repository's last commit is from April 2024).
- **Versions:** WesleysInteriors 5.0.19, LethalModDataLib 1.2.2, BepInExPack 5.4.2305, Lethal Company v81. Seen
  with only these and their dependencies installed (10 plugins), so no other mod is involved.

**Title:** `WesleysInteriorShenanigans.InteriorModifier` could not be instantiated on v81 (built against the old DunGen location)

**Text:**

On v81 the plugin in `WesleysInteriorShenanigans.dll` never starts. Right after BepInEx's `Loading [Wesley's
interior shenanigans 1.0.0]` Unity logs

```
The script 'WesleysInteriorShenanigans.InteriorModifier' could not be instantiated!
```

and the two lines the plugin writes in `Awake` never appear. The DLL still refers to `DunGen.Tags.Tag` and the
other DunGen types as part of `Assembly-CSharp`. Since v80 they are in `DunGen.dll`, so the class's field set-up
fails before `Awake` runs. Its patches and the connection rules for the Atlantean Citadel and the Grand Armory are
therefore not applied.

With Zaggy1024's DunGenReferenceFixer installed ("Forwarded 136 DunGen types from Assembly-CSharp to the separate
DunGen assembly") the plugin starts normally. Rebuilding the DLL against the v81 assemblies, or adding
DunGenReferenceFixer as a dependency, would fix it for everyone.

A side effect, for LethalModDataLib's author: BepInEx keeps the plugin in `Chainloader.PluginInfos` with no
instance behind it, and LethalModDataLib then throws once at start-up while it collects `ModData` attributes,
because it calls `GetType()` on every plugin's instance:

```
Error while running static void LethalModDataLib.Patches.InitializeGamePatches::StartPostfix(). Error: System.NullReferenceException: Object reference not set to an instance of an object
  at LethalModDataLib.Features.ModDataAttributeCollector.RegisterModDataAttributes ()
  at LethalModDataLib.Features.ModDataHandler.Initialise ()
```

Skipping plugins whose instance is missing would keep one broken plugin from stopping the registration for all
the others.

## Wesley's Interiors: `KeySpawner` and `NutcrackerSpawnerPrefab` have no network id

- **Status:** not filed
- **Where:** as above: no issue link on the Thunderstore page of `Magic_Wesley-WesleysInteriors`; the author is
  reached through the Lethal Company Modding Discord.
- **Versions:** WesleysInteriors 5.0.19, LethalLevelLoader as its dependencies pull it in, Lethal Company v81.
  The two start-up lines appear with only this mod and its dependencies installed.

**Title:** `KeySpawner` and `NutcrackerSpawnerPrefab` have `GlobalObjectIdHash` 0, so only one of them can be registered

**Text:**

At start-up Unity logs, while LethalLevelLoader registers the bundles' content:

```
NetworkPrefab (NutcrackerSpawnerPrefab) has a duplicate GlobalObjectIdHash source entry value of: 0!
```

and, when another mod has already registered a prefab with the id 0, the same line for `KeySpawner`. Both
prefabs (in `atlanticdungeoninterior` and `toystoreinterior`) carry a `NetworkObject` whose `GlobalObjectIdHash`
is 0. Netcode identifies a prefab to the clients by that number alone, so all prefabs with 0 share one slot:
the first one registered holds it and the rest are refused.

Both are the `spawnPrefab` of `SpawnSyncedObject` components in dungeon tiles, so the host spawns them for
every player. A client is then told to create prefab 0 and creates whichever prefab holds the slot. With only
this mod that is the key spawner standing in for the nutcracker spawner. In a pack that also has
GamblingMachineAtTheCompanyForkV2, whose machine prefab has the id 0 as well and is registered first, it would
be a gambling machine in the dungeon. I have not watched this with a second player; it follows from the
registration and from how Netcode looks prefabs up.

Giving the two prefabs ids of their own (re-saving them in the editor so `OnValidate` fills the field in) would
fix it. Two more start-up lines are harmless and come from the same prefab being in several bundles: `Gastank`
and `SteelDoorMapModel2`.

## GamblingMachineAtTheCompanyForkV2: the `GamblingMachine` prefab has no network id

- **Status:** not filed
- **Where:** https://github.com/Hamm3rhart/GamblingModLethalCompany/issues (not searched for an existing report
  yet; do that before filing)
- **Versions:** GamblingMachineAtTheCompanyForkV2 1.4.6, Lethal Company v81.

**Title:** The `GamblingMachine` network prefab has `GlobalObjectIdHash` 0 and collides with other mods' prefabs that have none

**Text:**

The `GamblingMachine` prefab in the mod's asset bundle carries a `NetworkObject` whose `GlobalObjectIdHash` is
0. The mod registers it early (`Registering gambling machine network prefab early`), so it takes the slot 0 in
Netcode's prefab list. On its own that works: host and clients agree that prefab 0 is the machine.

Netcode identifies a prefab to the clients by that number alone, though, and other mods ship prefabs with the
same empty id. Wesley's Interiors has two (`KeySpawner`, `NutcrackerSpawnerPrefab`), both spawned for every
player by dungeon tiles. With both mods installed Unity logs at start-up

```
NetworkPrefab (KeySpawner) has a duplicate GlobalObjectIdHash source entry value of: 0!
NetworkPrefab (NutcrackerSpawnerPrefab) has a duplicate GlobalObjectIdHash source entry value of: 0!
```

and when the host spawns one of those two, a client is told to create prefab 0, which is the gambling machine.
I have not watched this with a second player; it follows from the registration order and from how Netcode looks
prefabs up.

The other mod should set its ids too, and I am reporting that there. On this side, giving the machine prefab an
id of its own would take it out of the shared slot: re-saving the prefab in the editor fills the field in, or
the plugin can set a fixed number on the prefab before it calls `AddNetworkPrefab`.

## SmartEnemyPathfinding: the roaming routine throws once each time a masked enemy uses an entrance

- **Status:** not filed
- **Where:** https://github.com/Zaggy1024/LC_SmartEnemyPathfinding/issues (not searched for an existing report
  yet; do that before filing). The line that throws is in PathfindingLib, by the same author.
- **Versions:** SmartEnemyPathfinding 0.0.4, PathfindingLib 2.4.1, Lethal Company v81.

**Title:** `NullReferenceException` in `SmartRoaming.CurrentSmartSearchCoroutine` (`GoToCurrentDestination`) right after a masked enemy is teleported through an entrance

**Text:**

Each time a roaming masked enemy goes through an entrance, the host logs one exception, a fraction of a
millisecond after the second door sound:

```
NullReferenceException: Object reference not set to an instance of an object
PathfindingLib.API.SmartPathfinding.SmartRoaming+<>c__DisplayClass9_0.<CurrentSmartSearchCoroutine>g__GoToCurrentDestination|1 (...)
PathfindingLib.API.SmartPathfinding.SmartRoaming+<CurrentSmartSearchCoroutine>d__9.MoveNext () (at .../PathfindingLib/API/SmartPathfinding/SmartRoaming.cs:196)
```

Reading the code: `GoToCurrentDestination` calls the traversal function, which for an entrance ends in
`TeleportMaskedEnemyAndSync`. After it returns, the last line of `GoToCurrentDestination` starts the next path
task from `enemy.currentSearch.currentTargetNode.transform.position`, and by then the teleport has cleared the
target node. The coroutine dies there. The enemy does start roaming again (I saw a second trip 5.6 seconds after
the first, with the same exception), so the visible effect is small; a null check on the target node after the
traversal call would avoid the exception and the restart.

## DawnLib: the `DestroyItemInSlot` hook stops half-way next to JacobG5's DestroyItemInSlotFix

- **Status:** not filed
- **Where:** https://github.com/TeamXiaolan/DawnLib/issues (searched on 2026-12-06 for `DestroyItemInSlot` and
  for `Couldn't match`: no issue, open or closed; pull requests were not searched)
- **Versions:** DawnLib 0.9.27, DestroyItemInSlotFix 1.0.0 (required by JLL 1.10.1, which Wesley's Moons
  requires), BepInExPack 5.4.2305, Lethal Company v81.

**Title:** `Couldn't match GameNetcodeStuff.PlayerControllerB.DestroyItemInSlot (4) IL.` with DestroyItemInSlotFix installed; step 5 is then skipped

**Text:**

With JacobG5's DestroyItemInSlotFix installed (JLL depends on it, so every pack with Wesley's Moons has it),
DawnLib logs at start-up, right after that mod loads:

```
[Info   :JacobG5.DestroyItemInSlotFix] found 1 in GameNetcodeStuff.PlayerControllerB | 6
[Error  :   DawnLib] Couldn't match GameNetcodeStuff.PlayerControllerB.DestroyItemInSlot (4) IL.
```

Both mods repair the same thing at that spot: the hotbar icon when the item is in the utility slot (slot 50).
DestroyItemInSlotFix's transpiler has already replaced the instructions DawnLib's fourth match looks for, so
DawnLib's hook returns there.

The trouble is the part after it. By then the hook has already moved the `carryWeight` line to the top of the
routine (steps 2 and 3), and it is the fifth step that changes that line to use the item being destroyed. With
the return at step 4 the moved line still reads `currentlyHeldObjectServer`, for every call.

I tested it as host, in orbit, by putting items into the first two slots and calling
`DestroyItemInSlotAndSync(1)`:

- Hands empty, a Red soda in slot 1: `NullReferenceException` in the patched `DestroyItemInSlot`
  (`DMD<GameNetcodeStuff.PlayerControllerB::DestroyItemInSlot>`). The slot is not cleared and the item is not
  despawned.
- A Yield sign (weight 1.40) in the hand, the soda (1.07) in slot 1: the soda is destroyed, but the sign's
  weight is taken off. `carryWeight` ends at 1.07 where 1.40 is right.

With DawnLib and without DestroyItemInSlotFix both cases come out right, so the rewrite itself is fine; it is
only the early return. JLL's item remover calls the routine for pocket slots, so moons that take an item from a
player's pockets run into the first case, and the shotgun loading a shell runs into the second.

Two ways out that I can see: treat a failed fourth match as "someone else has fixed the icon" and carry on to
the fifth, or make the fifth step before the fourth.

---

## Moai Enemy: nine log errors per Moai per ground check once another mod adds footstep surfaces

- **Status:** not filed
- **Where:** the Thunderstore page of `bcs4313-Moai_Enemy` gives no source or issue link; ask in its thread on the
  Lethal Company Modding Discord
- **Versions:** Moai Enemy 2.8.2, DawnLib 0.9.27, Wesley's Moons and Generic Moons (which register the surfaces),
  Lethal Company v81

**Title:** `getCurrentMaterialSittingOn` logs `Tag: … is not defined` for every footstep surface that is not a Unity tag

**Text:**

To pick a sliding sound, `getCurrentMaterialSittingOn` loops over `StartOfRound.Instance.footstepSurfaces` and calls
`collider.CompareTag(surfaceTag)` for each. Moons that register footstep surfaces of their own through DawnLib add
entries whose `surfaceTag` is not a tag in Unity's tag list (`GenericFootsteps/Ash`, `MagicWesley/Crystal`, and
seven more with the packs named above). Unity answers `false` and logs an error for each:

```
Tag: GenericFootsteps/Ash is not defined.
Tag: MagicWesley/Crystal is not defined.
```

That is nine error lines per Moai per check, on every moon, vanilla ones included, for as long as a Moai is alive.
On one landing with 17 Moai the log took 19,755 of these lines in 76 seconds. Nothing breaks; it is the volume.

Suggested fix: compare `collider.tag` with the surface's tag as strings (no error for an unknown tag), or skip
surfaces whose tag is not defined, or catch the vanilla tags only.

Two smaller things from the same landing, after the only player had died: `GreenEnemyAI.generateFleeingPosition`
reads `targetPlayer.transform` without checking that there is a target (152 exceptions in eleven seconds), and
`MOAIAICORE.baseHeadingToEntrance` reads `nearestEntrance` before one has been found (4 exceptions).

---

## Brutal Company Minus Extra Reborn: vents keep an index into the enemy list it restores at take-off

- **Status:** not filed
- **Where:** the same place as the report above about a trailing space in an enemy name
- **Versions:** BrutalCompanyMinusExtraReborn 2.2.2, Lethal Company v81

**Title:** `ArgumentOutOfRangeException` in `RoundManager.SpawnEnemyGameObject` on every frame while the ship leaves

**Text:**

On ship leave the mod logs `Restoring un-modified level enemy spawns on current level.` and puts the level's
original `Enemies` list back. A vent that is already counting down still holds `enemyTypeIndex` for the longer
list. When its time comes, `SpawnEnemyFromVent` → `SpawnEnemyOnServer` → `SpawnEnemyGameObject` reads
`currentLevel.Enemies[enemyNumber]` past the end, throws, and the vent stays "ready", so the same exception comes
on every frame until the level unloads:

```
Found enemy vent which has its time up: VentEntrance(Clone). Spawning BellCrab from vent.
ArgumentOutOfRangeException: Index was out of range. Must be non-negative and less than the size of the collection.
(wrapper dynamic-method) RoundManager.DMD<RoundManager::SpawnEnemyGameObject>(RoundManager,UnityEngine.Vector3,single,int,EnemyType)
RoundManager.SpawnEnemyOnServer (UnityEngine.Vector3 spawnPosition, System.Single yRot, System.Int32 enemyNumber)
(wrapper dynamic-method) RoundManager.DMD<RoundManager::SpawnEnemyFromVent>(RoundManager,EnemyVent)
```

Seen on 2 of 71 landings: 19 lines leaving one moon, 620 leaving another. Harmless for play (the ship is going),
noisy in the log.

Suggested fix: restore the list after the level has unloaded, or clear the vents' pending spawns
(`vent.occupied = false`) when restoring.

---

## Brutal Company Minus Extra Reborn: the Facility Ghost's Toil-Head step cannot load

- **Status:** not filed
- **Where:** as above
- **Versions:** BrutalCompanyMinusExtraReborn 2.2.2, Toil-Head 1.9.1, Lethal Company v81

**Title:** `TypeLoadException` in `FacilityGhost.OnUpdate` when the ghost rages turrets and Toil-Head is installed

**Text:**

`ToilHeadHandler.AttemptToRageToilHeadTurrets` is written with C# `dynamic` (`dynamic val2 = val;
val2.turretMode == …`). That needs `Microsoft.CSharp.dll`, which Lethal Company does not ship, so the method
cannot be compiled at run time:

```
Facility ghost attempts to rage turrets
TypeLoadException: Failure has occurred while loading a type.
BrutalCompanyMinus.Minus.Handlers.FacilityGhost.OnUpdate () (at …/Minus/Handlers/FacilityGhost.cs:146)
```

The ordinary turrets have been handled by then; the Toil-Head ones never are. Eleven times in two hours.

Suggested fix: use the reflection the neighbouring `DisableToilHeadTurret` already uses (`GetField` /
`GetMethod` on the type found by name) instead of `dynamic`.

---

## Generic Interiors and Wesley's Interiors: a moon's second fire exit has no door inside

- **Status:** not filed
- **Where:** https://github.com/GenericGMD/Generic-Moons/issues for the Tower; for Wesley's Interiors the place
  named in the reports above
- **Versions:** Generic Interiors 5.2.1 (Tower, `TowerFlow`), Wesley's Interiors 5.0.19 (Grand Armory,
  `GrandArmoryFlowBackup`), LethalLevelLoader as installed with them, Lethal Company v81

**Title:** With two fire exits on the moon, the interior places only one: the second door outside does nothing

**Text:**

On a moon with two fire exits (Generic Moons' Divide, Wesley's Demetrica) these two interiors came up with one
fire exit inside. The outside door with entrance id 2 has no counterpart, the player cannot go in through it,
and StarlancerEnemyEscape reports the same thing from its side:

```
EntranceTeleport 2 does not have a matching interior EntranceTeleport. Interior is TowerFlow. Please report this error to the author of this interior.
EntranceTeleport 2 does not have a matching interior EntranceTeleport. Interior is GrandArmoryFlowBackup. Please report this error to the author of this interior.
```

Found by a scripted run that walks through every entrance of every moon: 2 of 71 landings. Both interiors were
fine on a moon with one fire exit. The Grand Armory also placed two on another moon with two (Corrosion) in the
same run, so for that one it is a layout that sometimes comes out one doorway short, not a fixed limit; the Tower
met two fire exits only this once.

Suggested fix: make the second fire-exit doorway something the generator must place, or keep the flow off
moons with more fire exits than it can always place.

---

## Generic Interiors and Wesley's Interiors: prefabs with a networked object nested inside

- **Status:** not filed
- **Where:** https://github.com/GenericGMD/Generic-Moons/issues for the first nine; for the tentacle the place
  named in the Wesley's Interiors reports above
- **Versions:** Generic Interiors 5.2.1, Wesley's Interiors 5.0.19, Lethal Company v81

**Title:** Spawned prefabs contain a nested `NetworkObject`, which Netcode does not spawn for clients

**Text:**

When one of these prefabs is spawned, Unity's Netcode logs

```
Spawning NetworkObjects with nested NetworkObjects is only supported for scene objects. Child NetworkObjects will not be spawned over the network!
```

and the inner `NetworkObject` is not spawned on the other players' side. Found by walking the registered network
prefabs and listing every one with a second `NetworkObject` below its root:

- Generic Interiors, bunker: `Checkpoint 1 Arrangement A`, `B`, `C`, `D` and `Checkpoint Diagonal Arrangement A`,
  `B`, `C`, each with `Blast Small Door Parent` inside
- Generic Interiors, storehouse: `SHGaragedoorLever`, with `garagedoormap` inside
- Generic Interiors: `beeping smoke detector`, with `beeperizer` and `shovel` inside
- Wesley's Interiors, lab: `WallTentacle`, with `KillTrigger (1)` inside

Seen as host with one player only, so what a client loses was not observed; the blast doors and the tentacle's
kill trigger look like the ones that matter.

Suggested fix: spawn the inner object as a prefab of its own and parent it after spawning, or take the inner
`NetworkObject` off and drive that part from the outer object's behaviours.

---

## Brutal Company Minus Extra Reborn: the Hell event's facility size stays for the rest of the session

- **Status:** not filed
- **Where:** the same place as the other Brutal Company reports above
- **Versions:** BrutalCompanyMinusExtraReborn 2.2.2, Lethal Company v81

**Title:** After a Hell event, `factorySizeMultiplier` keeps Hell's value on every later landing

**Text:**

Hell multiplies the facility's size (`FactorySize = 1.5, 0.01, 1.5, 2.5`). On the landings after it, with other
events chosen, the mod's own `MapMultipliers` line still shows that value:

```
Event chosen: Hell                                   (Spectralis)
MapMultipliers = [... factorySizeMultiplier: 1.820125 ...]
Event chosen: Honk, MantiToilSlayer                  (four landings later)
MapMultipliers = [... factorySizeMultiplier: 1.820125 ...]
```

It was 1 on every landing before the Hell event and 1.820125 on all five after it; in another session it stuck
at 1.66 for the rest of that session. `SmallerMap` (0.75) presumably sticks the same way. The log does say
`Restoring un-modified level enemy spawns` and `Resetting level values before changing`, so other values are
put back; the factory size is not.

One consequence: an interior with a fixed layout cannot always be generated at 1.8 times its size. On Tartarus
(Teaisnt-Tartarus 1.6.0) the generator failed 8,605 times in seven minutes
(`Main branch gen failed … Reason: DunGen.NoMatchingDoorwayPlacementResult`) and the ship never landed.

Suggested fix: restore the level's `factorySizeMultiplier` with the other level values when the ship leaves.

---

## Welcome To Ooblterra: the Lurker is registered as an enemy but its class is empty

- **Status:** not filed
- **Where:** the Discord linked from the Thunderstore page of `Skeleton_Studios-Welcome_To_Ooblterra`
- **Versions:** Welcome To Ooblterra 2.2.2, Lethal Company v81

**Title:** A spawned Lurker throws in `WTOEnemy.Start` and then in `WTOEnemy.Update` on every frame

**Text:**

`LurkerAI` derives from `WTOEnemy` and adds nothing: no states, no `InitialState`. `WTOEnemy.Start` then uses a
state that was never set, and `Update` does the same on every frame for as long as the Lurker lives:

```
NullReferenceException: Object reference not set to an instance of an object
Welcome_To_Ooblterra.Enemies.WTOEnemy.Start () (at ./Enemies/WTOEnemy.cs:76)
NullReferenceException: Object reference not set to an instance of an object
Welcome_To_Ooblterra.Enemies.WTOEnemy.Update () (at ./Enemies/WTOEnemy.cs:94)
```

The mod itself never spawns one (its chance is 0 on every moon's list), but the enemy type is registered, so
other mods that pick from every registered enemy can: Brutal Company Minus Extra Reborn's Hell event did, and
the log took 2,201 of these lines in 32 seconds.

Suggested fix: leave the Lurker unregistered until it is finished, or give it an empty first state so that it
stands still without throwing.


---

## BepInEx Faster Load AssetBundles Patcher: on a first launch, LZMA bundles load unpacked while their conversion is only queued

- **Status:** not filed
- **Where:** https://github.com/DiFFoZ/BepInExFasterLoadAssetBundles/issues (searched on 2026-12-08: 19 issues,
  none about the first launch or memory; #8 is about missing bundles)
- **Versions:** BepInEx Faster Load AssetBundles Patcher 1.2.0, LethalLevelLoader 1.7.13, BepInExPack 5.4.2305,
  Lethal Company v81, Proton on Linux.

**Title:** First launch of a large pack needs ~19 GB: bundles without a cached copy load as LZMA and the recompress is only queued

**Text:**

In a pack of 223 mods with 364 bundle files (5.6 GB on disk, 13.5 GB unpacked, 360 of them LZMA), the first
launch is the one that needs the most memory by far. For every bundle loaded through `LoadFromFileAsync` with no
cached copy yet, the patcher logs `Queued recompress of ...` and lets the original load, so Unity unpacks the whole
LZMA bundle into memory. LethalLevelLoader queues all of its 196 `.lethalbundle` files at once and keeps most of
them loaded, so that memory stays for the session.

Measured on one PC (62 GB, so nothing ran short), reading the game's memory from outside:

| Start | Most while starting | At the main menu |
|---|---|---|
| Empty `Cache/AssetBundles` | 19.2 GB | 19.0 GB |
| Cache built (472 bundles) | 11.1 GB | 10.9 GB |

On a player's 16 GB machine (SteamOS, fixed swap) the system's low-memory guard ended the game during that first
load every time. The queue had converted 10 of about 250 bundles after two attempts, so the cache never gets the
chance to build. On the PC, once the main menu was up and idle, the queue converted 345 bundles in about four
minutes.

Would you consider converting before loading when there is no cached copy: wait for that bundle's conversion,
then load the LZ4 copy (as 0.4.0's "switching to main thread when decompress the bundle" did), behind a setting if
it slows the first start too much? Converting every bundle under `BepInEx/plugins` in the preloader, with a few
threads, before the chainloader starts, would do the same. As a data point, another patcher that does this (in
place, in the plugins folder) brought the same first launch to 10.5 GB, after 259 s of conversion on three threads.

A smaller thing seen on the way: the conversion is skipped when the drive has less than 10 GB free
(`Ignoring request of decompressing...`), and on a first launch that is when it is needed most. A lower limit,
or one based on the bundle's unpacked size, would help players on full drives.
