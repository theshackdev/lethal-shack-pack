# Testing

Each layer in `pack/modlist.toml` goes through the same loop before the next one is enabled.

## 1. Boot test (every change)

1. `python3 tools/shackpack.py resolve` then `python3 tools/shackpack.py export`.
2. r2modman → Profiles → Import / Update → From file → `dist/Lethal_Shack_Pack-<version>.r2z`
   (choose "update existing profile" after the first import).
3. Start modded and wait at the main menu for a few seconds, then quit.
4. `python3 tools/shackpack.py scan-log` — expect `RESULT: clean boot`.

Harmless, understood errors go in `pack/log-allowlist.txt` with a comment saying why. Everything else gets fixed
or the mod goes back to the test tier.

## 2. Solo checklist

Host a lobby alone and tick off whatever the enabled layers add.

**Foundation**
- [ ] Lobby can be created with more than 4 slots (MoreCompany).
- [ ] Land on Experimentation and on Rend; enter and leave the facility; take off.
- [ ] In-game mod settings menu (LethalConfig) opens.
- [ ] Frame rate and load time feel no worse than vanilla.

**Inventory, terminal, social**
- [ ] Flashlight, walkie, weapon, spray paint and key go to their reserved slots.
- [ ] Ship storage chute accepts and returns items.
- [ ] Terminal is fully usable with the gamepad only (buy an item, route to a moon).
- [ ] Emote wheel, suit rack paging, spectating enemies after death.

**Ship**
- [ ] Ship is enlarged; stairs, doors, ladder and windows work; nothing floats or clips.
- [ ] Furniture, terminal, charging station, storage chute and monitors are reachable.
- [ ] Take-off and landing on a vanilla and a modded moon; items stay on the ship.

**Casino and gambling**
- [ ] Casino loads at the Company; slots, roulette, blackjack and the wheel can be played and pay out.
- [ ] ATM deposits and withdrawals change the crew's credits correctly.
- [ ] Gambling machine at the Company; Emergency Dice roll; lottery ticket; shotgun roulette.

**Enemies**
- [ ] Hoarding bug says "yippee".
- [ ] Spawn a handful of new enemies (debug or natural) and confirm they move, attack and die without errors.

**Moons, interiors, weather**
- [ ] Moon catalogue lists the new moons; route to one from each pack and land.
- [ ] Each interior pack generates at least once without a stuck loading screen.
- [ ] A modded weather type appears and ends.

**Vehicles**
- [ ] Buy the Company Hauler; drive it, carry passengers and scrap, take it back to the ship.
- [ ] Cruiser still works alongside it.

**Chaos**
- [ ] A Brutal Company event triggers and is announced.

## 3. Multiplayer

- [ ] Two players: join, land, loot, sell, complete a quota cycle. No desync, no stuck loading.
- [ ] Full lobby (9+): same run. Late joiners connect; nobody times out on join.
- [ ] Collect `BepInEx/LogOutput.log` from the host and one client; run
      `python3 tools/shackpack.py scan-log --file <path>` on each.

## 4. Steam Deck as host

Record in `docs/COMPAT.md`: frame rate on a heavy moon, landing load time, peak RAM, and the size of the
asset-bundle cache inside the game folder.

## Trying a test-tier mod

```
python3 tools/shackpack.py export --with-test Team-Name
```

This writes a separate `…-trial.r2z` with its own profile name, so the main profile stays clean. If the mod
passes, change its `tier` to `"use"` (or remove the `tier` key) and record the outcome in `docs/COMPAT.md`.
