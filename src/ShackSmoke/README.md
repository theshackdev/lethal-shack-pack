# ShackSmoke

A test-only BepInEx plugin for the Lethal Shack Pack. It plays a scripted run so that every layer of the pack
gets checked inside a real game without anyone holding a controller:

1. picks LAN mode on the launch screen (no Steam lobby is created; the host listens on this machine only);
2. hosts a lobby on its own throw-away save file, `ShackSmokeSave`;
3. counts what the installed mods registered: moons, enemy types, items, store items, vehicles, ship unlockables;
4. optionally buys every ship unlockable the way the terminal does, and records errors per item;
5. for each moon in its plan: routes there, pulls the lever, waits for the landing, stays a while, walks through
   the main entrance and back, takes off again; it notes what mods spawned for the landing, whether any of it
   reaches into the ship's bounds, and what is still there back in orbit;
6. optionally tries every enemy type once (spawn, a few seconds alive, then killed or removed the way the game
   would do it) and records which enemy each new kind of error started with;
7. optionally saves pictures of the landed ship (outside, each floor inside, the view around it), and of any
   building a mod spawned there, with the game's spectator camera, for the things only eyes can judge;
8. leaves the lobby the way the pause menu does, checks that no ship object outlived it, writes `BepInEx/ShackSmoke.report.json`, and closes the game.

Every stage waits on the game's own state with a timeout, so a stuck loading screen ends as a failed step in the
report instead of a hang. Errors logged by any mod are counted against the step that was running.

It is driven by `python3 tools/shackpack.py smoke-test`, which builds it, copies it into the tool's own test
profile, writes its config, and removes it again afterwards. See [docs/TESTING.md](../../docs/TESTING.md).

## It is not part of the pack

- It is never in the lock file, the `.r2z` or the Thunderstore package, and it is not uploaded to Thunderstore.
- It does nothing unless its config says `Enabled = true`. Do not enable it in a profile you play on: it hosts a
  lobby by itself and quits the game when it is done.
- It refuses to run on a save file whose name starts with `LC` (the game's own saves).

## Building

```
dotnet build src/ShackSmoke -c Release
```

Needs the .NET SDK (8 or newer). The game is referenced through the `LethalCompany.GameLibs.Steam` package, so
no game files are needed to build. Written with AI assistance, like the rest of this repository.
