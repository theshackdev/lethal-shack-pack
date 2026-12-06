![Lethal Shack Pack](assets/cover.png)

# Lethal Shack Pack

A chaotic, kitchen-sink **Lethal Company** modpack for big lobbies (9+ players), by The Shack Dev: casino and
gambling, dozens of new enemies, a bigger ship, around 100 moons, new vehicles, expanded inventory and the
Yippee bug. Chaotic, but tuned so a decent crew can still make quota.

> **Status: work in progress.** The pack is built in layers. Released so far: the foundation (loader, libraries,
> performance, big lobbies), the inventory, terminal and social layer, the large ship, and the casino. Still to
> come: enemies, moons, vehicles and the chaos layer. [docs/STATUS.md](docs/STATUS.md) says where the work stands
> and [docs/MODLIST.md](docs/MODLIST.md) what is in the pack today. Targets game version **v81**.

## Install

1. Install [r2modman](https://thunderstore.io/c/lethal-company/p/ebkr/r2modman/) and select Lethal Company.
2. Download the latest `.r2z` file from this repo's Releases page.
3. In r2modman: **Profiles → Import / Update → From file**, pick the `.r2z`.
4. Press **Start modded**.

Linux and Steam Deck: r2modman normally sets up Proton for you. If the game starts without mods, set the game's
Steam launch options to

```
WINEDLLOVERRIDES="winhttp=n,b" %command%
```

**Do not update mods individually.** Versions are pinned and tested together; everyone in the lobby needs the
same build. A Thunderstore listing will follow at v1.0.

## How the pack is built

| Path | What it is |
|---|---|
| `pack/modlist.toml` | Source of truth: every mod, grouped into layers, with notes on why it is in or on trial |
| `pack/modlist.lock.json` | Generated: exact versions and the full dependency closure |
| `pack/config/` | Only the config files we deliberately tuned |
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
code and configuration are MIT licensed ([LICENSE](LICENSE)). The cover art in `assets/` is © The Shack Dev, all
rights reserved. Not affiliated with Zeekerss or Lethal Company.
