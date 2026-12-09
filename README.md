![Lethal Shack Pack](assets/cover.png)

# Lethal Shack Pack

A chaotic, kitchen-sink **Lethal Company** modpack for big lobbies (9+ players), by The Shack Dev: casino and
gambling, dozens of new enemies, a bigger ship, around 100 moons, new vehicles, expanded inventory and the
Yippee bug. Chaotic, but tuned so a decent crew can still make quota.

> **Status: 0.5.1 on Thunderstore; 0.5.2, which lets the pack start on a 16 GB PC, is ready for it.** Every
> layer is in: the foundation (loader, libraries, performance, memory, big lobbies), inventory, terminal and
> social, the large ship, the casino, enemies, vehicles, the chaos layer, and 104 moons with their interiors and
> weather. Versions stay below 1.0 while players report what is wrong and it
> gets fixed. It is a heavy pack: read "What it needs" below before installing.
> [CHANGELOG.md](CHANGELOG.md) says what each release was tested with and what was not,
> [docs/STATUS.md](docs/STATUS.md) where the work stands and [docs/MODLIST.md](docs/MODLIST.md) what is in the
> pack. Targets game version **v81**.

## What it needs

**A PC with 16 GB of memory, and about 17 GB of free disk.** From 0.5.2 on, measured on the test PC (Linux,
Proton) from outside the game, not estimated:

| | Memory | Video memory |
|---|---|---|
| First start after installing or updating, at most | 10.5 GB | 3.5 GB |
| Later starts, at the main menu | 8.6 GB | 3.5 GB |
| After the first landing | 9.8 GB | 4.3 GB |

0.5.1 needed 19 GB on its first start and 11 GB on later ones, and a player's 16 GB machine could not open it.
Three memory mods in the pack bring it down (see the changelog). Windows has not been tried. Restart the game
between long sittings: memory still grows a little with every landing.

**The first start after installing or updating takes a few minutes, and that is expected.** A console window
lists the mods' files while they are converted so they can be read from disk (about 3 minutes on the test PC,
longer on a slower drive). Do not close it; the game window opens when it is done. At the main menu the pack
then prepares lighter copies of the mods' sounds in the background, with a card that shows how far it is; from
the second start on, the game uses them. The download is 6.3 GB; after that first start the profile takes about
17 GB.

## Install

The pack is on Thunderstore:
[TheShackDev / Lethal_Shack_Pack](https://thunderstore.io/c/lethal-company/p/TheShackDev/Lethal_Shack_Pack/).

1. Install a mod manager, for example [r2modman](https://thunderstore.io/c/lethal-company/p/ebkr/r2modman/),
   and select Lethal Company.
2. Make a new profile, search for **Lethal Shack Pack** and install it. The manager installs every mod with it.
3. Press **Start modded**.

Older test builds (0.1.0 to 0.5.0) were posted on this repository's Releases page; new versions are only on
Thunderstore.

Linux: r2modman normally sets up Proton for you. If the game starts without mods, set the game's
Steam launch options to

```
WINEDLLOVERRIDES="winhttp=n,b" %command%
```

**Do not update mods individually.** Versions are pinned and tested together; everyone in the lobby needs the
same version of the pack.

## How the pack is built

| Path | What it is |
|---|---|
| `pack/modlist.toml` | Source of truth: every mod, grouped into layers, with notes on why it is in or on trial |
| `pack/modlist.lock.json` | Generated: exact versions and the full dependency closure |
| `pack/config/` | Only the config files we deliberately tuned |
| `pack/plugins/` | The pack's own files for `BepInEx/plugins`: the main menu logo, which Emblem shows. No code |
| `docs/MODLIST.md` | Generated, human-readable mod list |
| `docs/COMPAT.md` | Known conflicts and how each is handled |
| `docs/TESTING.md` | Boot, solo and multiplayer checklists |
| `docs/UPSTREAM.md` | Bug reports drafted for other people's mods, and whether each has been filed |
| `docs/STATUS.md` | Where the work stands and what comes next; the handoff between sessions and machines |
| `docs/SETUP.md` | What another Linux machine needs before it can run the tests |
| `CLAUDE.md` | Working notes for the AI assistant: decisions already made, rules, how the work is done |
| `tools/shackpack.py` | The build tool (Python 3.11+, no dependencies) |
| `src/ShackSmoke/` | Test-only plugin that plays a scripted in-game check; never part of the pack |

```
python3 tools/shackpack.py index        # cache the Thunderstore package index
python3 tools/shackpack.py resolve      # modlist.toml -> lock file + docs/MODLIST.md
python3 tools/shackpack.py boot-test    # install locally, launch through Steam, close, triage the log
python3 tools/shackpack.py smoke-test   # the same, then host a lobby, land on moons, go inside, take off
python3 tools/shackpack.py export       # -> dist/*.r2z for r2modman
python3 tools/shackpack.py scan-log     # triage a BepInEx/LogOutput.log (yours or a friend's)
python3 tools/shackpack.py diff         # what changed upstream since the lock
python3 tools/shackpack.py build        # -> dist/*.zip Thunderstore package
```

Mods in the **test tier** are valuable but unproven on the current game version. They ship only after passing
the boot and multiplayer checks; try them with `boot-test --with-test <id>`.

## Custom mods and AI disclosure

The tooling, configuration and any custom plugins in this repository are written with AI assistance (Claude),
directed and tested by The Shack Dev. In line with the Lethal Company modding community's
[Code of Conduct](https://github.com/LethalCompanyModding/Thunderstore/blob/main/Code-Of-Conduct.md):

- the Thunderstore package will carry the `AI Generated` tag;
- compatibility ("bridge") plugins we write live only in this repository and are **not** uploaded to
  Thunderstore; the Thunderstore pack is kept stable without them;
- problems in other people's mods are reported upstream first.

## Credits and licence

Every mod in the pack belongs to its author; see [docs/MODLIST.md](docs/MODLIST.md) for links. This repository's
code and configuration are MIT licensed ([LICENSE](LICENSE)). The cover art in `assets/` and the logo in
`pack/plugins/Emblem/` are © The Shack Dev, all rights reserved. Not affiliated with Zeekerss or Lethal Company.
