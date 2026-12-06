# Setting up another machine

What a Linux PC with Steam needs before it can carry on the work in this repository. Everything so far was done
on a Steam Deck; this page is what the Deck had that a fresh clone does not.

## What runs where

| Commands | Need |
|---|---|
| `index`, `resolve`, `diff`, `search`, `export`, `build`, `scan-log --file <log>` | Python 3.11+ and nothing else. Any system. |
| `boot-test`, `smoke-test`, `cleanup`, `scan-log --boot`, `pull-config --boot` | Linux, Steam, and Lethal Company running through Proton. |
| `smoke-test` | Also the .NET SDK 10, to build the test plugin. |

## Before the first run

1. **Steam, signed in, with Lethal Company installed** (game version v81). Start the game once from Steam and
   quit again: that is when Steam creates the game's Proton prefix, and the tests need it.
2. **Python 3.11 or newer** (`python3 --version`). No packages to install.
3. **git**, and the **GitHub CLI** signed in to the account that owns the repository. The sign-in is the owner's
   to do:

   ```bash
   gh auth login
   ```

   ```bash
   gh auth setup-git
   ```

4. **.NET SDK 10**, from the distribution's packages or into the home folder with Microsoft's installer. The
   tool looks on `PATH` first and then in `~/.dotnet`:

   ```bash
   curl -sSL https://dot.net/v1/dotnet-install.sh | bash -s -- --channel 10.0 --install-dir ~/.dotnet
   ```

5. Optional, for reading game or mod code when tracing an error: `dotnet tool install -g ilspycmd`. Decompiled
   code stays out of the repository.

Disk: the released pack (0.4.0) is 535 MB of downloads plus the same again installed. The finished pack will be
7 GB or more. All of it goes under `~/.cache/shackpack`.

## Get the repository

```bash
git clone https://github.com/theshackdev/lethal-shack-pack.git
```

Then, inside the clone, take the commit identity from the history, so that no personal email address ends up in
a public commit:

```bash
git config user.name "$(git log --max-parents=0 --format=%an)"
```

```bash
git config user.email "$(git log --max-parents=0 --format=%ae)"
```

## First commands

From the repository root, in this order.

```bash
python3 tools/shackpack.py index
```

Downloads Thunderstore's package index (tens of MB) into `.cache/`, which is git-ignored.

```bash
python3 tools/shackpack.py resolve --check
```

Expect `Lock file matches modlist.toml.` The warnings about mods from before v80 are known.

```bash
python3 tools/shackpack.py boot-test
```

The first time, this downloads every locked package. Then it starts the game through Steam, waits for the main
menu, closes the game and triages the log. Expect `RESULT: clean boot`. On the Deck that takes about 70 seconds
once the packages are there.

```bash
python3 -u tools/shackpack.py smoke-test --moons Experimentation
```

Builds the test plugin, hosts a LAN lobby, lands, goes inside, takes off, leaves. About three minutes on the
Deck. If all four pass, the machine is ready; carry on from [STATUS.md](STATUS.md).

## Where Steam is

The tool looks in the usual places under the home folder, in this order:

| Install | Folder | How the game is started |
|---|---|---|
| Ordinary (SteamOS, distribution package, Valve's installer) | `~/.local/share/Steam`, `~/.steam/steam`, `~/.steam/root`, `~/.steam/debian-installation` | `steam.sh -applaunch …` |
| Flatpak | `~/.var/app/com.valvesoftware.Steam/…` | `flatpak run com.valvesoftware.Steam -applaunch …` |
| Snap | `~/snap/steam/common/…` | `snap run steam -applaunch …` |

If Steam is somewhere else, or there are two and the wrong one is picked, name the folder that holds `steam.sh`
and `steamapps/`:

```bash
SHACKPACK_STEAM_ROOT=/path/to/Steam python3 tools/shackpack.py boot-test
```

A Flatpak or Snap Steam only sees its own folders, so for those the tool keeps its test profile inside Steam's
folder (`…/.cache/shackpack` under the folder in the table) instead of `~/.cache/shackpack`.

**How far this has been tried.** The ordinary install is what every run so far used. Finding a Flatpak or Snap
install and choosing its launcher and test folder was checked against made-up folder layouts only; a game has
never been started that way. If the first `boot-test` on such a machine ends with the mods never loading, that
is the first thing to suspect.

Game libraries on other drives are found through Steam's own library list.

## What may differ from the Deck

- **Timings.** Start-up, landing times and frame rate on a faster PC say nothing about the Deck, which is the
  machine the pack is tuned for. Trial runs go here; the run that qualifies a release goes on the Deck.
- **What the bare game logs.** `pack/log-baseline.txt` was recorded on the Deck. If the log scan shows errors
  here that it never showed there, first find out whether the unmodded game prints them on this machine too.
  This adds them to the baseline (it never removes lines); commit the result:

  ```bash
  python3 tools/shackpack.py smoke-test --layers none --add BepInEx-BepInExPack --moons all --save-baseline
  ```

- **A mod loader already in the game folder.** The tests copy `winhttp.dll`, `doorstop_config.ini` and
  `.doorstop_version` next to the game for the length of a run. If a different `winhttp.dll` is already there
  (from a manual BepInEx install), the tool stops instead of overwriting it.
- **Steam launch options.** On the Deck the tests run without any mod manager's wrapper script in the game's
  launch options. With one set there, the tests have not been tried.

## What the tests do to the machine

In short (the long version is in [TESTING.md](TESTING.md)):

- Once: `"winhttp"="native,builtin"` is added to the game's Proton prefix, with a backup beside the file.
- During a run: the three loader files sit in the game folder; they are removed when the run ends.
- Before every launch the game's whole save folder is copied aside, and every file is put back afterwards.
- The scripted run hosts in LAN mode, on this machine only, on its own save.
- The game window comes up on the screen for the length of the run, and only one game can run at a time.
- A run that was cut off is tidied up with `python3 tools/shackpack.py cleanup`.

## Working on two machines

- `git pull` before starting, push when done. [STATUS.md](STATUS.md) is the handoff; it is rewritten at the
  end of every session.
- What stays on the machine that made it: `dist/` (exported files and the pictures the tests take), the test
  profile and the download cache. Each machine downloads the packages for itself.
- One session at a time. Two sessions open on the repository at once have already committed each other's
  half-finished edits.
- With Claude Code: open the cloned folder. [CLAUDE.md](../CLAUDE.md) loads by itself and carries the decisions,
  the rules and the way of working; then say "read docs/STATUS.md and continue".
