# Compatibility notes

Known conflicts and how the pack handles each one. Fixes are tried in this order:
**config or mod choice → an existing community patch → report upstream → our own bridge plugin (GitHub only)**.

Status: **open** = not yet tested in this pack · **confirmed** = reproduced here · **resolved** = handled as described.

## Conflicts reported by mod authors

| Mods | Issue | Source | Handling | Status |
|---|---|---|---|---|
| LethalCasino on v81 | Throws on load without a patch | Casino_v81_Patch page | Ship `lethal_coder-Casino_v81_Patch`. Trial boot 2026-12-05: loads with the patch, no errors up to the main menu; the casino itself is not yet checked in a game | open |
| LethalCasinoPlus + LethalCasino_Extended | Overlapping games (Mines, Crash, Plinko) | package descriptions | Ship one; Plus is the default | open |
| 2-Story Ship + Wider Ship | Most Wider Ship config is ignored | Wider Ship README | Both ship since 0.3.0, with both left on their defaults; anything about the layout is set through 2-Story only. Smoke tests clean on three moons, and the test's pictures show one coherent hull (below) | resolved |
| 2-Story Ship + ShipWindows | Windows misplaced | 2-Story README | `pack/config/TestAccount666.ShipWindows.cfg` sets `5. Move Posters = false` (what ShipWindows 2.11 calls the README's "Don't Move Posters") and leaves vanilla mode off. Smoke test clean on 2026-12-05. The windows are bought in the store, so where they sit has not been looked at yet | open |
| Wider Ship + Wesley's Interiors | Stutter | ShipBoundaryFix page | `CutyIMoDo-ShipBoundaryFix` ships with Wider Ship since 0.3.0. Check for the stutter at the moons layer, when Wesley's interiors arrive | open |
| BiggerShip + Wider / 2-Story | All three replace ship geometry (inferred, not documented) | — | Never combined; BiggerShip is the fallback | open |
| Mirage + Skinwalkers | Desynced voices | Mirage FAQ | Skinwalkers excluded | resolved |
| Brutal Company variants | Mutually incompatible | BCME Reborn README | Only `BrutalCompanyMinusExtraReborn` | resolved |
| BCME Reborn + LunarConfig | Some LunarConfig settings can overwrite Brutal's | BCME Reborn README | Decide which mod owns spawn weights in the balance pass | open |
| DawnLib content + CentralConfig / LethalQuantities | Spawn weights ignored | DawnLib README | Both excluded; LunarConfig used | resolved |
| Company Hauler + CruiserSkin / CruiserMap / BetterEmotes / LCVR | Breaks the Hauler | Company Hauler README | All four excluded | resolved |
| Biodiversity (Ogopogo) + moving navmesh (Cruiser, Bozoros) | Log spam | Biodiversity README | Allowlist the warning, or disable Ogopogo on those moons | open |
| StarlancerEnemyEscape after an update | Stale config breaks it | its changelog | Delete its config when its version changes | open |
| HotbarPlus + ReservedItemSlotCore | Wrong hotbar size after ship reset on old versions | ReservedItemSlotCore changelog | Keep both on latest; HotbarPlus is test tier | open |
| LC_API (old dependency) | Causes lag with LethalCasino | LethalCasino README | Nothing in the pack may depend on LC_API | resolved |

## Conflicts found by our own testing

| Mods | Issue | How it was pinned down | Handling | Status |
|---|---|---|---|---|
| BetterUtilitySlot 1.0.6 + DawnLib 0.9.27 | BetterUtilitySlot throws while starting: `Expected exactly one v81 DestroyItemInSlot HUD icon access, found 0`. DawnLib rewrites `PlayerControllerB.DestroyItemInSlot` first, so the code BetterUtilitySlot looks for is gone, and its remaining patches are never applied | Three trial boots on 2026-12-05: BetterUtilitySlot alone is clean; with only DawnLib added it fails; with the whole foundation layer it fails the same way | BetterUtilitySlot moved to the test tier. The reserved weapon and key slots cover shovels and keys; ammo stays in the normal hotbar. No public issue tracker is listed for BetterUtilitySlot, so nothing has been reported upstream. A bridge is possible but not worth it yet | resolved |
| ShipHatch 1.0.0 (by itself) | Once the Roof Hatch has been bought, the hatch is not removed when the player leaves the lobby. At the main menu it throws `NullReferenceException` in `AutoParentToShip.MoveToOffset` on every frame, and it is still there, attached to nothing, in the next lobby the player hosts or joins before restarting the game | `smoke-test --furnish` (buy every ship unlockable) on 2026-12-05: about 590 errors in the five seconds spent at the main menu, the same with and without Wider Ship, and none once ShipHatch is left out. The test then listed what had outlived the lobby: one object, `ShipRoofHatch(Clone)`, flagged `HideAndDontSave` and belonging to no scene. From the mod's code: it builds its prefab with LethalLib's `NetworkPrefabs.CreateNetworkPrefab`, which flags the prefab `HideAndDontSave`; every copy spawned from it inherits the flag. An object flagged that way is not unloaded with the lobby's scenes, and Unity's ordinary object search does not return it (the test's own first search missed it for that reason) | No setting avoids it, so ShipHatch moved to the test tier and 0.3.0 ships without the roof hatch. The fix belongs upstream: clear the flag on the spawned copy (`gameObject.hideFlags = HideFlags.None` in `HatchController.Awake`). Back in when a fixed version is out | confirmed |

## Unproven on v81 (test tier)

| Mod | Why it is on trial | Fallback |
|---|---|---|
| BLUJAY_LETHAL_MODS-ShipHatch | Leaves its hatch behind when the player quits to the menu (see "Conflicts found by our own testing") | No roof hatch |
| FlipMods-HotbarPlus | Built for v73; overlaps the vanilla utility slot; non-host hotkey bugs. Trial boot 2026-12-05: loads next to the inventory layer with no errors, up to the main menu. Not yet checked in a game | Reserved slots + vanilla utility slot |
| Toxc-ControllerTerminalKeyboard | Alternative to ClickableTerminal. Trial boot 2026-12-05: loads with no errors. Not yet checked in a game | ClickableTerminal |
| ZaboomafooW-BetterUtilitySlot | Fails next to DawnLib (see "Conflicts found by our own testing") | Reserved weapon and key slots |
| XuXiaolan-CodeRebirth | Deprecated by its author (Sept 2026); open multiplayer-loading issue | Leave out |
| Interiors not rebuilt for v80 (Scoopy's Variety, Starlancer Warehouse, Rosie's Sector-0) | LethalLevelLoader cannot load them as-is | Try `Zaggy1024-DunGenReferenceFixer`, else leave out |
| Piggy-LC_Office | Deprecated, and its unofficial v81 fix is no longer listed on Thunderstore | Left out |
| Reserved slot add-ons (Flashlight, Walkie, Weapon, SprayPaint, Key) | Not updated since 2024–25; thin add-ons over a current core | Drop individual slots |

## Install problems

| Problem | Evidence | Handling | Status |
|---|---|---|---|
| r2modman fails to download `Magic_Wesley-Wesleys_Moons` (2.4 GB, the only package in the pack over 2 GB) | Three failed attempts in this machine's r2modman 3.2.21 log on 2026-12-05 | Decide at the moons layer: use Wesley's standalone moon and interior packages (each under 350 MB) instead of the bundle, or recommend the Gale mod manager for this pack | confirmed |

## Seen in boot tests

Warnings that do not stop the game from loading but say something about how mods interact.

| Layer | Message | From | Reading | Handling | Status |
|---|---|---|---|---|---|
| foundation | AsyncLoggers downloads `sqlite3.dll` from sqlite.org on first launch | AsyncLoggers 2.2.4 | Its database log is on by default, so every player's game would fetch a DLL at first start and write a second copy of the log | `pack/config/AsyncLoggers/Config.cfg` sets `[DbLogger] Enabled = false`; a boot from a clean cache confirmed nothing is downloaded | resolved |
| foundation | `Failed to apply TimeOfDay.Update patch` | DawnLib | DawnLib and LethalLevelLoader both rewrite the day-speed code in `TimeOfDay.Update`. LethalLevelLoader patches first, and DawnLib then cannot find the instruction it looks for (`MoonRegistrationHandler.cs` in DawnLib's source). Likely effect: a day-speed multiplier set through DawnLib is ignored | Compare day length on a DawnLib moon and a LethalLevelLoader moon at the moons layer | open |
| foundation | `does not have a InjectionIdentifierAttribute, this is deprecated behavior` (×3) | InjectionLibrary, about AdditionalNetworking, Matty's Fixes and DawnLib | Works today; a future InjectionLibrary release will drop support | Do not move InjectionLibrary to a new version without re-running the boot test | open |
| foundation | `EntranceTeleport search called with inactive objects, probably will cause incompatibility!` | LethalPerformance | One line at startup; which mod triggers it is not yet known | Revisit if facility entrances misbehave | open |
| foundation | `KickPlayer failed to add reason` | LethalFixes | Not investigated; appears limited to the text shown when a player is kicked | Revisit in the multiplayer test | open |
| qol | `AccessTools.GetTypesFromAssembly: assembly com.github.teamxiaolan.dawnlib … ReflectionTypeLoadException` | HarmonyX | DawnLib's optional compatibility classes for LCBetterSaves and WeatherRegistry cannot load while those mods are absent. Appears once a mod looks a type up by name. The rest of DawnLib loads | Allowlisted in `pack/log-allowlist.txt` | resolved |
| casino | `Asset bundle not found at: …\LuckyLotteryTicket\lotteryticket` | Lucky Lottery Ticket 1.1.0 | The package ships no asset bundle; the mod then builds its ticket in code, which is its documented fallback. The install layout matches what r2modman produces | None needed; confirm the ticket spawns and scratches in a game | open |
| qol | `Attempted to create a new ReservedItemSlotData (lockpicker) with the same priority as: key. Adjusting priority` | ReservedItemSlotCore | ReservedKeySlot registers two slots with the same priority; the core renumbers one | None needed; check slot order in a game | open |

## In-game smoke tests

Scripted runs with `shackpack.py smoke-test` (LAN lobby, one player, Steam Deck). "Passed" means every step
finished: host, land, 20 seconds on the surface, into the facility and back, take-off, leave the lobby.

| Date | Selection | Moons | Result | Left in the log |
|---|---|---|---|---|
| 2026-12-05 | no mods (loader only) | Experimentation, Gordion, Rend | passed | Becomes the baseline of what the game prints by itself |
| 2026-12-05 | no mods (loader only) | all 13 levels | 12 passed; Liquidation cannot be landed on | Liquidation is an unfinished moon with no scene in the game (Unity reports that its scene "has not been added to the build settings"), so pulling the lever there hangs the landing for good. `--moons all` now leaves it out, and the plugin refuses to pull the lever for any moon whose scene is missing |
| 2026-12-05 | foundation | Experimentation, Rend | passed | Two messages from the foundation libraries, both allowlisted (below) |
| 2026-12-05 | foundation + qol (pack 0.2.0) | Experimentation, Gordion, Rend | passed | The same two messages, nothing from the qol layer |
| 2026-12-05 | foundation + qol, with `--enemies` | Experimentation, Gordion, Rend | every step passed except the enemy sweep | 14,485 identical errors, all caused by how the sweep removes enemies (below). The sweep needs changing before its per-enemy results mean anything |
| 2026-12-05 | foundation + qol (pack 0.2.0), with `--enemies`, sweep reworked (ShackSmoke 0.2.0) | Experimentation, Gordion, Rend | passed, log scan clean | Only the two allowlisted messages. All 29 enemy types spawned and were ended without a single error: 18 killed, 7 destroyed, 3 despawned, and the Maneater, which shrugs off a kill as a baby, despawned. The dying Butler released Butler Bees, a 30th enemy type that is in no moon's spawn list |
| 2026-12-05 | foundation + qol + ship, 2-Story only, with ShipHatch (first cut of 0.3.0) | Experimentation, Gordion, Rend | passed, log scan clean | Nothing new from the ship mods, in errors or in warnings. Ship unlockables 135 → 195, terminal words 202 → 262. Pictures (`--photos`): a two-storey hull with ladder and catwalk, the usual ground floor, and an upper deck 5 m above it with lamps and a railed stair opening; nothing floating or cut off in them |
| 2026-12-05 | the same + Wider Ship, Second Exterior Ship Ladder Fix, ShipBoundaryFix | Experimentation, Gordion, Rend | passed, log scan clean | Nothing from the three added mods. Ship bounds 23.8 × 14.5 m → 23.8 × 22.5 m. Pictures: the hull gains a side wing with its own ladder, the ground floor gets rooms beside the original corridor, and the upper deck becomes one large room around the railed stairwell |
| 2026-12-05 | both of the above, with `--furnish` (every ship unlockable bought: 84 objects, 7 suits) | Experimentation | every step passed; two new errors in the log | All 91 could be bought and none threw while being bought. The errors came later: one when the level loaded (the furniture pack's fire exit, below) and a flood at the main menu after leaving (ShipHatch, above) |
| 2026-12-05 | foundation + qol + ship as released in 0.3.0 (2-Story and Wider Ship, no ShipHatch), with `--furnish --all-entrances --photos` | Experimentation, Gordion, Rend | passed, log scan clean | Only allowlisted messages. 90 unlockables bought (83 objects, 7 suits). All three ways into the facility work on Experimentation and on Rend. Nothing outlived the lobby |

Found this way:

| Message | From | Reading | Handling |
|---|---|---|---|
| `Parent object is null for object: PlacementCollider` (two per landing on Rend) | DawnLib | Its save bookkeeping skips a ship-furniture placement collider that has no parent. The game's own code has already run | Allowlisted |
| `Material 'Hidden/UI Default with Premultiplied Alpha (Soft Masked)' … doesn't have a texture property '_SoftMask'` (once, first landing) | Unity, with any foundation mod set | Cosmetic. Not in the unmodded game; the owning mod is not identified | Allowlisted |
| `NullReferenceException` in `ButteryFixes.Utility.EnemyRadar.Refresh`, every frame until take-off | Buttery Fixes 1.17.27 | Its radar keeps a list of live Butlers and drops one only when it dies or the round ends. If a Butler is removed while still alive, `Refresh` reads the knife of an object that no longer exists and throws on every frame until take-off. The first enemy sweep set this off itself by despawning the Butler. In a real game it takes a Butler being destroyed rather than killed, which is what the game does to any enemy an Earth Leviathan swallows or that falls into a kill zone; the Butler's type allows that (`canBeDestroyed`), but unmodded Butlers stay indoors, out of reach of both. The bug is still in Buttery Fixes' current source (checked 2026-12-05) and has no report upstream | The sweep now ends each enemy the way the game would, and the next run was clean. Nothing to do for 0.2.0. **Re-check at the enemies layer**: a mod that lets indoor enemies outside (StarlancerEnemyEscape is on the list) or that despawns enemies puts Butlers within reach of it. The fix belongs upstream (one null check on the Butler in `Refresh`); report it there |
| `InvalidParentException: Invalid parenting, NetworkObject moved under a non-NetworkObject parent` (once per landing, only while the crew owns the ship fire exit) | Utility Furniture Pack (`FireExitPatch.PreLevelLoad`) | Before each level loads the mod moves its fire-exit door under the moon's `Environment/Teleports` object. That object is not networked, so the game's networking refuses, puts the door back and logs this. The door works where it is: with `--all-entrances` the test went in and came back out through all three ways into the facility on Experimentation, the ship's door among them | Allowlisted, matched together with `FireExitPatch` in its stack so the same message from anything else still fails the scan |
| `Could not access dying player: …` (dozens per landing) | Coroner | Warning only. Coroner logs every damage event that is not a player's | None; revisit if it costs frame time in a full lobby |

Content registered in pack 0.2.0: 13 levels, 29 enemy types, 117 items (88 scrap), 17 store items, 1 vehicle,
135 ship unlockables. Unmodded: 13 levels, 29 enemy types, 89 items, 34 unlockables.

## Trial boots of layers that are not enabled yet

Run ahead of time to catch load errors early. "Clean" means no errors up to the main menu; nothing here has been
checked inside a game, which matters most for the ship.

| Date | Selection | Result |
|---|---|---|
| 2026-12-05 | foundation + qol + ship (2-Story Ship, ShipWindows, Utility Furniture, ShipHatch) | 65 packages, 55 plugins, clean |
| 2026-12-05 | the same + Wider Ship, Second Exterior Ship Ladder Fix, ShipBoundaryFix | 68 packages, 58 plugins, clean |
| 2026-12-05 | foundation + qol + ship + casino (all "use" mods) | 76 packages, 69 plugins, clean; main menu after 44 s |

## Things likely to need a bridge (not yet reproduced)

- Objects other mods place on the ship sitting in the wrong spot on the enlarged ship. Checked once with `--furnish --photos`
  (2026-12-05): everything bought at once piles up around the usual spots on the ground floor, nothing lands outside the
  hull, and two tall plants from the furniture pack poke through the upper deck's ceiling until someone moves them. No
  bridge needed so far. Lategame Upgrades props are bought another way and were not part of this.
- Mods with hard-coded keyboard keys, which have no controller path (for example Double Down's "press U").

## Measurements (Steam Deck as host)

| Date | Build | Measurement |
|---|---|---|
| 2026-12-05 | foundation layer (42 packages, 31 MB) | All mods loaded 20–24 s after launch (desktop mode, game on the SD card) |
| 2026-12-05 | foundation + qol (59 packages, 187 MB) | All mods loaded after 22 s, main menu open after 34 s |
| 2026-12-05 | foundation + qol, smoke test | Lobby loaded 16 s after pressing Host. Lever to landed: 25 s on Experimentation, 24 s on Rend, 22 s at the Company (unmodded: 26, 25, 22) |

_Still to measure: frame rate on a heavy moon, landing load time, peak RAM, disk used by the asset-bundle cache._
