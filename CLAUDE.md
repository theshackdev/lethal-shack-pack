# Lethal Shack Pack: working notes for Claude

Read this at the start of every session, then [docs/STATUS.md](docs/STATUS.md) for where the work stands and what
comes next. On a machine that has not run the tests yet, go through [docs/SETUP.md](docs/SETUP.md) first.

These three files are the handoff between sessions and between the owner's machines. Nothing else travels with the repository: not Claude's memory, not the test profile, not the pictures in
`dist/`. Keep them current (see "Ending a session").

## What this is

A Lethal Company (v81) modpack by The Shack Dev: casino and gambling, many new enemies, a large ship, around 100
moons, vehicles, expanded inventory and the Yippee bug.

- `pack/modlist.toml` is the source of truth: every mod, grouped into layers, with notes.
- `tools/shackpack.py` resolves, installs, boots and tests the pack. Python 3.11+, no dependencies.
- `src/ShackSmoke` is a test-only plugin that plays a scripted run. It is never part of the pack.
- `docs/COMPAT.md` holds every finding, `docs/UPSTREAM.md` the report drafts, `docs/TESTING.md` what the tests do.

## Decided already (do not ask again)

- Lobbies of 9+ players. Anyone may host.
- **No Steam Deck target** (the owner, 2026-12-07: "remove anything you have for steam deck compatibility").
  The pack is for PCs. Nothing waits for a run on a Deck, nothing is tuned for one, and no mod is in the pack
  for its sake. Do not bring the Deck back as a requirement, a measurement to make or a reason for a choice.
  What was tested on one up to 0.4.0 stays in the record as it happened.
- "Everything" size: 7 GB+, including the full Wesley's Moons collection.
- Chaotic but winnable. One config set, no presets.
- **Distribution: Thunderstore only, from the next release on** (the owner, 2026-12-08: "we don't need to put a
  copy on the GitHub. We will just push people to Thunderstore for it"). No more release copies on GitHub; the
  repository stays public for the code, the configs and the docs. The upload still waits for the owner's
  go-ahead at that time, and the owner wanted a security audit to come back clean first (done 2026-12-08).
- **No 1.0 yet** (the owner, 2026-12-08). 1.0 comes once people have played the pack, reported what is wrong,
  and those faults are fixed. Until then the versions go on in the 0.x scheme (0.5.1, 0.6.0, ...). Do not
  propose v1.0.0 as the next step again.
- **One release for everything that was left** (the owner, 2026-12-07: "just make it one release"). Enemies,
  vehicles, chaos and moons went out together as 0.5.0.
- **The pack's own logo on the main menu** (the owner, 2026-12-08), in place of MoreCompany's. The picture
  is the owner's art (`pack/plugins/Emblem/`); Emblem shows it.
- Names: Thunderstore team `TheShackDev`, package `Lethal_Shack_Pack`, repository `lethal-shack-pack`. MIT for
  code and configs; the cover art stays the owner's.
- Controller support is a later mod of its own, designed after the pack is finished.
- Brutal Company's Hell event stays on (the owner, 2026-12-07), although it can spawn Welcome To Ooblterra's
  unfinished Lurker, which floods the log until take-off. A scan that fails on that is known, not new.

## Rules that bind

- **The owner runs nothing by hand.** They said "no, you do it": run the boot and in-game tests yourself and
  report what happened. Do not hand over manual r2modman or launch steps.
- **Nothing goes to Thunderstore without the owner's explicit go-ahead at that time.** Never handle their
  Thunderstore token.
- **This repository is public.** No email address, home-folder path, machine name or other personal detail in
  any committed file or commit. Commits use the GitHub no-reply identity already in the history.
- **LethalCompanyModding [Code of Conduct](https://github.com/LethalCompanyModding/Thunderstore/blob/main/Code-Of-Conduct.md)**
  (re-read it before any upload): AI-written content carries the `AI Generated` tag on Thunderstore; no AI-written
  "fix" uploads for other people's mods; forking is a last resort; use a publicizer, not reflection; never use
  `BaseUnityPlugin.Update`, `OnEnable` or `OnDisable`.
- **Bridge and fix plugins we write stay on GitHub only.** The Thunderstore pack must be stable without them.
  Original new-feature mods may go on Thunderstore with the tag.
- **Reports for other people's mods are drafted here and filed by the owner**, under their own name.
- **Decompiled game or mod code stays out of the repository.**
- **The smoke test hosts in LAN mode on its own save.** The plugin refuses any save whose name starts with `LC`
  and refuses to host online when LAN was asked for. Do not weaken either check.
- Use Thunderstore's bulk package index (`shackpack.py index`), not the per-package API; that one rate-limits.

## How to work: the fast way

Agreed with the owner on 2026-12-05, after the first four layers each took a full pass.

1. **A side finding gets one line, not an afternoon.** Something odd that does not fail a run goes into
   `docs/COMPAT.md` as seen and not explained, and the work moves on. Dig in only when it fails a run or blocks
   a release. Go through the collected ones in one sitting at a milestone.
2. **Bigger steps.** Enable enemies, vehicles and chaos together. Take them apart (`--layers`, `--without`,
   `--layers none --add A B`) only when something breaks. Moons stay a step of their own because of their size.
3. **Release at milestones, not after every layer.** Every layer is out (0.5.0). From here a 0.x release
   gathers the fixes from what players report. In between, commit and push to `main`; CI runs on every push.
4. **Long runs happen while the owner is away.** A run holds the machine: the game is on the screen and nobody
   can play. Every moon of the whole pack is over three hours. Start those when the owner says they are
   leaving, not while they sit at it. With the moons layer, do not land on all of them in one sitting: the
   game's memory grows with every landing and it crashed at the 72nd (2026-12-06). Cover them in runs of 30 to
   40 with `--moons NAME NAME ...`.
5. **Read ahead while the game runs.** Start a test in the background and use the wait to read the next mods'
   pages, changelogs and issue trackers for known conflicts and settings. Do not sit and watch the log.
6. **Run only what the question needs.** `--no-install` reuses the installed profile when the selection has not
   changed. A shorter `--surface` when the wait on the ground is not what is being tested. Two or three moons
   instead of all. Save the full set of options for the run that qualifies a milestone.
7. **The qualifying run is made on the PC**, like the trial runs. Before a tag, the full run passes there with
   the selection that is locked, from a fresh config.

What does not get faster: an error in the log scan still fails the run, findings are still written down, and a
release still says what was tested and what was not.

## Running the tests

```bash
python3 tools/shackpack.py resolve
```

```bash
python3 tools/shackpack.py boot-test
```

```bash
python3 -u tools/shackpack.py smoke-test --moons Gordion Experimentation Rend --enemies --furnish --all-entrances --photos NAME
```

- One game at a time. Check that none is running before starting a run. Do that check in a command of its
  own: the tool looks for the game's file name in every command line on the machine, and a shell command that
  starts a run and also mentions that name counts as a running game.
- Run smoke tests in the background with `python3 -u` so the output streams.
- Every install (anything without `--no-install`) starts with BundleSlimmer converting the bundles: several
  minutes before the log opens. The tool waits for it by itself. Prefer `--no-install` when nothing changed.
- Do not run `scan-log --boot` while a game is running; it reads that run's half-written log.
- Trial selections never touch the lock: `--layers`, `--with-test`, `--add`, `--without`.
- After a run that was cut off: `python3 tools/shackpack.py cleanup`. Add `--restore-saves` only if nobody has
  played the game since.
- The report prints things that do not fail a step (what mods spawned at a landing, how near it comes to the
  ship, what was left in orbit, and the game's memory as each step ended). Read them.

## When something breaks

- Errors in the scan fail a run; warnings are listed and do not.
- `pack/log-baseline.txt` is what the unmodded game prints. `pack/log-allowlist.txt` holds understood, harmless
  messages, each with a comment saying why; an entry can include a stack frame to stay narrow.
- `pack/accepted-faults.txt` is the same for smoke-test steps: a step that fails for a reason the owner has
  accepted, tied to the exact wording of its failure. Only the owner accepts a fault.
- `pack/sweep-skip.txt` names enemy types the sweep does not spawn, each with its reason: only for an enemy that
  is known to be broken and that nothing in the pack as shipped can spawn. The report lists what was left out.
- Find the mod from the stack, then from its code, then by trial boots.
- Fix order: config or mod choice, then an existing community patch, then a report upstream, then our own bridge.
- Every finding goes into `docs/COMPAT.md`. A mod that cannot be fixed that way goes back to the test tier.

## What stays with the owner

Sign-ins and account creation. The Thunderstore account, team and upload. Filing the reports in
`docs/UPSTREAM.md`. Playing with friends. Anything that has to be judged by eye or by feel: the pictures in
`dist/photos/`, whether a game pays out right, how the ship feels to walk. Decisions about which mods are
acceptable.

## Ending a session

1. Rewrite [docs/STATUS.md](docs/STATUS.md): what is released, what is enabled, what ran last and how it ended,
   what is next. It is the only handoff the other machine gets.
2. Make sure nothing is left running and the game folder is clean (`cleanup` if in doubt).
3. Commit, push, and see CI go green.

Start a session with `git pull`. Work in one session at a time: two sessions open on this repository once
committed each other's half-finished edits and broke CI.
