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
