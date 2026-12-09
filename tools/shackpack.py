#!/usr/bin/env python3
"""shackpack - build tooling for the Lethal Shack Pack.

Standard library only (Python 3.11+).

    python3 tools/shackpack.py index          # cache the Thunderstore package index
    python3 tools/shackpack.py resolve        # modlist.toml -> modlist.lock.json + docs/MODLIST.md
    python3 tools/shackpack.py export         # lock + config -> dist/*.r2z (r2modman "import from file")
    python3 tools/shackpack.py scan-log       # triage the profile's BepInEx/LogOutput.log
    python3 tools/shackpack.py boot-test      # install locally, launch via Steam, close, scan the log
    python3 tools/shackpack.py --help
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import datetime as dt
import fnmatch
import gzip
import json
import os
import re
import shutil
import signal
import stat
import struct
import subprocess
import sys
import time
import tomllib
import typing
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "pack"
MODLIST = PACK / "modlist.toml"
LOCK = PACK / "modlist.lock.json"
CONFIG_DIR = PACK / "config"
PLUGIN_FILES_DIR = PACK / "plugins"   # files the pack itself puts under BepInEx/plugins (the menu logo)
ALLOWLIST = PACK / "log-allowlist.txt"
ACCEPTED_FAULTS = PACK / "accepted-faults.txt"
SWEEP_SKIP = PACK / "sweep-skip.txt"
BASELINE = PACK / "log-baseline.txt"
TS_README = PACK / "thunderstore" / "README.md"
MODLIST_MD = ROOT / "docs" / "MODLIST.md"
CACHE = ROOT / ".cache" / "index.json.gz"
DIST = ROOT / "dist"

COMMUNITY = "lethal-company"
INDEX_URL = f"https://thunderstore.io/c/{COMMUNITY}/api/v1/package-listing-index/"
R2_PROFILES = Path.home() / ".config" / "r2modmanPlus-local" / "LethalCompany" / "profiles"
KEEP_VERSIONS = 40           # versions of history kept per package in the cache
ZIP_DATE = (2026, 1, 1, 0, 0, 0)  # fixed timestamp so builds are reproducible


class Steam(typing.NamedTuple):
    root: Path                 # the folder that holds steam.sh and steamapps/
    launch: tuple[str, ...]    # the command that hands arguments to Steam
    sandbox: Path | None       # a sandboxed Steam sees nothing of the home folder but this


def _find_steam() -> Steam | None:
    """Steam on Linux: installed the ordinary way first, then as a Flatpak, then as a Snap.

    SHACKPACK_STEAM_ROOT names the folder to use when Steam is somewhere else or there is more than one.
    Only the ordinary install has been run for real (SteamOS); the other two are found and started through
    their own launchers, but that has not been tried on a machine that has them.
    """
    home = Path.home()
    flatpak = home / ".var" / "app" / "com.valvesoftware.Steam"
    snap = home / "snap" / "steam" / "common"
    override = os.environ.get("SHACKPACK_STEAM_ROOT")
    if override:
        candidates = [Path(override).expanduser()]
    else:
        candidates = [home / ".local/share/Steam", home / ".steam/steam", home / ".steam/root",
                      home / ".steam/debian-installation",
                      flatpak / ".local/share/Steam", flatpak / "data/Steam", snap / ".local/share/Steam"]
    for cand in candidates:
        if not (cand / "steam.sh").is_file():
            continue
        root = cand.resolve()
        if flatpak.resolve() in root.parents:
            return Steam(root, ("flatpak", "run", "com.valvesoftware.Steam"), flatpak.resolve())
        if snap.resolve() in root.parents:
            return Steam(root, ("snap", "run", "steam"), snap.resolve())
        return Steam(root, (str(root / "steam.sh"),), None)
    return None


STEAM = _find_steam()
# Local test profile for boot tests, kept apart from r2modman's own data. The game is started with the
# profile's path, so the profile has to be somewhere Steam can see: a sandboxed Steam gets it inside its
# own folder.
TEST_ROOT = (STEAM.sandbox if STEAM and STEAM.sandbox else Path.home()) / ".cache" / "shackpack"
PKG_CACHE = TEST_ROOT / "packages"
BOOT_PROFILE = TEST_ROOT / "profiles" / "boot"
STEAM_APP_ID = "1966720"
GAME_FOLDER = "Lethal Company"
GAME_EXE = "Lethal Company.exe"
LOADER_PACKAGE = "bepinex-bepinexpack"   # copied to the profile root instead of following the rules
LOADER_ROOT = "BepInExPack"
# Lethal Company's install rules from the Thunderstore ecosystem schema, as r2modman applies them:
# (route, default file extensions, one sub-folder per mod, default location)
INSTALL_RULES = [
    ("BepInEx/plugins", (".dll",), True, True),
    ("BepInEx/core", (), True, False),
    ("BepInEx/patchers", (), True, False),
    ("BepInEx/monomod", (".mm.dll",), True, False),
    ("BepInEx/config", (), False, False),
]

ID_RE = re.compile(r"^[A-Za-z0-9_]+-[A-Za-z0-9_]+$")
# r2modman's own rule for a profile name. It refuses any other name when a profile is imported
# ("is either already in use or contains invalid characters"), and the player has to retype it.
PROFILE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\s_.\-]*$")
MOD_KEYS = {"id", "tier", "pin", "note", "ack"}


class Fail(Exception):
    """A problem to report to the user without a traceback."""


def vkey(version: str) -> tuple[int, ...]:
    return tuple(int(x) for x in version.split("."))


def split_dep(dep: str) -> tuple[str, str]:
    """'Team-Name-1.2.3' -> ('Team-Name', '1.2.3')."""
    pid, _, version = dep.rpartition("-")
    return pid, version


def human(n: int) -> str:
    size = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit in ("B", "KB") else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def page_url(pid: str) -> str:
    team, _, name = pid.partition("-")
    return f"https://thunderstore.io/c/{COMMUNITY}/p/{team}/{name}/"


# --------------------------------------------------------------------------- index

def _fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "shackpack"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw = resp.read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw)


def cmd_index(args) -> int:
    chunks = _fetch_json(INDEX_URL)
    slim: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for packages in pool.map(_fetch_json, chunks):
            for p in packages:
                versions = p["versions"]
                if not versions:
                    continue
                # Modpacks carry hundreds of dependencies per version; keep only their latest.
                keep = versions[: 1 if "Modpacks" in p["categories"] else KEEP_VERSIONS]
                slim[p["full_name"]] = {
                    "u": p["date_updated"][:10],
                    "dep": p["is_deprecated"],
                    "nsfw": p["has_nsfw_content"],
                    "cat": p["categories"],
                    "dl": sum(v["downloads"] for v in versions),
                    "desc": versions[0]["description"],
                    "web": versions[0]["website_url"],
                    "v": [[v["version_number"], v["file_size"], v["date_created"][:10], v["dependencies"]]
                          for v in keep],
                }
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    fetched = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with gzip.open(CACHE, "wt", encoding="utf-8") as f:
        json.dump({"fetched": fetched, "packages": slim}, f, separators=(",", ":"))
    print(f"Cached {len(slim)} packages from {len(chunks)} chunks -> {CACHE.relative_to(ROOT)} "
          f"({human(CACHE.stat().st_size)})")
    return 0


def load_index() -> dict:
    if not CACHE.exists():
        raise Fail("No Thunderstore index cached yet. Run: python3 tools/shackpack.py index")
    with gzip.open(CACHE, "rt", encoding="utf-8") as f:
        return json.load(f)


# --------------------------------------------------------------------------- modlist

def load_modlist():
    with open(MODLIST, "rb") as f:
        data = tomllib.load(f)
    pack = data.get("pack")
    if not pack:
        raise Fail("modlist.toml: missing [pack] table")
    for key in ("team", "name", "version", "profile", "description"):
        if not pack.get(key):
            raise Fail(f"modlist.toml: [pack] needs '{key}'")
    if not PROFILE_NAME_RE.match(pack["profile"]):
        raise Fail("modlist.toml: [pack].profile may only hold letters, digits, spaces, '_', '-' and '.', "
                   "and must start with a letter or digit (r2modman refuses anything else)")
    layers = data.get("layer", [])
    mods, seen = [], set()
    for layer in layers:
        if not layer.get("id") or not layer.get("title"):
            raise Fail("modlist.toml: every [[layer]] needs 'id' and 'title'")
        for raw in layer.get("mods", []):
            mod = {"id": raw} if isinstance(raw, str) else dict(raw)
            extra = set(mod) - MOD_KEYS
            if extra:
                raise Fail(f"modlist.toml: unknown key(s) {sorted(extra)} on {mod.get('id')}")
            mid = mod.get("id", "")
            if not ID_RE.match(mid):
                raise Fail(f"modlist.toml: '{mid}' is not a Team-Name id (layer {layer['id']})")
            if mid in seen:
                raise Fail(f"modlist.toml: '{mid}' is listed twice")
            seen.add(mid)
            mod.setdefault("tier", "use")
            if mod["tier"] not in ("use", "test"):
                raise Fail(f"modlist.toml: {mid} has tier '{mod['tier']}' (expected 'use' or 'test')")
            mod["layer"] = layer["id"]
            mod["layer_enabled"] = bool(layer.get("enabled", False))
            mods.append(mod)
    return pack, layers, mods


def select(mods, all_layers: bool, with_test: list[str], layers=None, add=(), without=()):
    """Mods that go into the pack: enabled layers, tier 'use', plus named test-tier mods.

    For trials and bisecting: `layers` replaces the set of enabled layers, `add` pulls in single
    mods from any layer or tier, `without` leaves mods out (unless something else depends on them).
    """
    known = {m["id"] for m in mods}
    for flag, ids in (("--with-test", set(with_test) - {"all"}), ("--without", set(without))):
        if ids - known:
            raise Fail(f"{flag}: not in modlist.toml: {', '.join(sorted(ids - known))}")
    adhoc = [mid for mid in dict.fromkeys(add) if mid not in known]    # any Thunderstore mod can be tried
    for mid in adhoc:
        if not ID_RE.match(mid):
            raise Fail(f"--add: '{mid}' is not a Team-Name id")
    if layers is not None:
        layers = set(layers) - {"none"}          # "--layers none --add X" tests X with nothing around it
        unknown = layers - {m["layer"] for m in mods}
        if unknown:
            raise Fail(f"--layers: no such layer: {', '.join(sorted(unknown))}")
    chosen = []
    for m in mods:
        if m["id"] in without:
            continue
        if m["id"] in add:
            chosen.append(m)
            continue
        in_layer = all_layers or (m["layer"] in layers if layers is not None else m["layer_enabled"])
        if not in_layer:
            if m["id"] in with_test:
                print(f"note: {m['id']} is in layer '{m['layer']}', which is not selected; use --add to force it")
            continue
        if m["tier"] == "test" and not ("all" in with_test or m["id"] in with_test):
            continue
        chosen.append(m)
    chosen += [{"id": mid, "tier": "use", "layer": "trial", "layer_enabled": True} for mid in adhoc]
    return chosen


def _is_trial(args) -> bool:
    """True when the selection differs from what modlist.toml ships, so nothing permanent is written."""
    return bool(args.all_layers or args.with_test or args.layers is not None or args.add or args.without)


def load_lock() -> dict:
    if not LOCK.exists():
        return {"packages": []}
    return json.loads(LOCK.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- resolve

def resolve(pkgs: dict, pack: dict, selected: list[dict], locked: dict[str, str], update):
    """Pick a version for every selected mod and close over dependencies.

    Version preference: pin > locked version > latest. Returns (records, errors, warnings, notes).
    """
    cutoff = str(pack.get("pre_v80_before", "2026-04-05"))
    direct = {m["id"]: m for m in selected}
    force_latest: set[str] = set()

    for _ in range(12):  # re-run when a locked dependency turns out to be too old
        records: dict[str, dict] = {}
        errors, warnings, notes = [], [], []
        required_by = collections.defaultdict(set)
        min_version: dict[str, str] = {}
        queue = collections.deque(direct)
        while queue:
            pid = queue.popleft()
            if pid in records:
                continue
            pkg = pkgs.get(pid)
            if pkg is None:
                who = ", ".join(sorted(required_by[pid])) or "modlist.toml"
                errors.append(f"{pid}: not found on Thunderstore (wanted by {who})")
                continue
            versions = {v[0]: v for v in pkg["v"]}
            latest = pkg["v"][0][0]
            mod = direct.get(pid)
            pin = mod.get("pin") if mod else None
            if pin and pin not in versions:
                errors.append(f"{pid}: pinned version {pin} not found (latest is {latest})")
                pin = None
            lock_version = locked.get(pid)
            if pin:
                version = pin
            elif (lock_version in versions and pid not in force_latest
                  and not (update == "all" or pid in update)):
                version = lock_version
            else:
                version = latest
            _, size, date, deps = versions[version]
            records[pid] = {
                "id": pid, "version": version, "latest": latest, "pinned": bool(pin),
                "direct": mod is not None,
                "layer": mod["layer"] if mod else None,
                "tier": mod["tier"] if mod else None,
                "size": size, "date": date, "updated": pkg["u"],
                "deprecated": pkg["dep"], "nsfw": pkg["nsfw"], "cats": pkg["cat"],
            }
            for dep in deps:
                dep_id, dep_version = split_dep(dep)
                required_by[dep_id].add(pid)
                if dep_id not in min_version or vkey(dep_version) > vkey(min_version[dep_id]):
                    min_version[dep_id] = dep_version
                queue.append(dep_id)

        stale = set()
        for pid, need in min_version.items():
            rec = records.get(pid)
            if rec is None or vkey(rec["version"]) >= vkey(need):
                continue
            who = ", ".join(sorted(required_by[pid]))
            if rec["pinned"]:
                warnings.append(f"{pid}: pinned at {rec['version']} but {who} wants >= {need}")
            elif rec["version"] != rec["latest"]:
                stale.add(pid)
            else:
                warnings.append(f"{pid}: latest is {rec['version']} but {who} wants >= {need}")
        if not stale:
            break
        force_latest |= stale
    else:
        raise Fail("dependency resolution did not settle; check pins in modlist.toml")

    for pid in sorted(force_latest):
        notes.append(f"{pid}: locked version was too old for a dependent; moved to {records[pid]['version']}")

    for pid, rec in sorted(records.items()):
        rec["required_by"] = sorted(required_by[pid])
        mod = direct.get(pid)
        acked = bool(mod and (mod.get("ack") or mod["tier"] == "test"))
        if "Modpacks" in rec["cats"] and not rec["direct"]:
            warnings.append(f"{pid}: is a modpack, not a mod (wanted by {', '.join(rec['required_by']) or 'modlist'})")
        if rec["nsfw"]:
            warnings.append(f"{pid}: flagged NSFW on Thunderstore")
        if rec["deprecated"]:
            if rec["direct"] and not acked:
                errors.append(f"{pid}: deprecated on Thunderstore; replace it, or add ack = \"reason\"")
            elif not rec["direct"]:
                warnings.append(f"{pid}: deprecated dependency of {', '.join(rec['required_by'])}")
        elif rec["direct"] and not acked and rec["date"] < cutoff:
            warnings.append(f"{pid}: {rec['version']} is from {rec['date']}, before v80 ({cutoff}); "
                            f"test it, then add ack = \"reason\"")
    return records, errors, warnings, notes


def lock_payload(pack: dict, records: dict[str, dict]) -> dict:
    return {
        "schema": 1,
        "pack": f"{pack['team']}-{pack['name']}",
        "game_version": pack.get("game_version", ""),
        "packages": [
            {"id": r["id"], "version": r["version"], "direct": r["direct"], "layer": r["layer"],
             "tier": r["tier"], "size": r["size"], "required_by": r["required_by"]}
            for r in sorted(records.values(), key=lambda r: r["id"].lower())
        ],
    }


def render_modlist(pack, layers, mods, records, pkgs) -> str:
    total = sum(r["size"] for r in records.values())
    n_direct = sum(1 for r in records.values() if r["direct"])
    out = [
        "# Mod list",
        "",
        "_Generated by `python3 tools/shackpack.py resolve` from `pack/modlist.toml`. Do not edit by hand._",
        "",
        f"**In the pack now:** {len(records)} packages ({n_direct} chosen, {len(records) - n_direct} pulled in "
        f"as dependencies), {human(total)} to download. Game version: {pack.get('game_version', '?')}.",
        "",
        "Status: **in pack** = installed by the current build · **test tier** = on trial, not shipped yet · "
        "**planned** = its layer is not enabled yet.",
        "",
    ]
    for layer in layers:
        layer_mods = [m for m in mods if m["layer"] == layer["id"]]
        state = "enabled" if layer.get("enabled") else "planned"
        out += [f"## {layer['title']} ({state})", ""]
        if layer.get("about"):
            out += [layer["about"], ""]
        out += ["| Mod | Version | Status | Last updated | Size | Notes |", "|---|---|---|---|---|---|"]
        for m in layer_mods:
            rec, pkg = records.get(m["id"]), pkgs.get(m["id"])
            if rec:
                status, version, size = "in pack", rec["version"], human(rec["size"])
            else:
                status = "test tier" if m["tier"] == "test" else "planned"
                version = pkg["v"][0][0] if pkg else "?"
                size = human(pkg["v"][0][1]) if pkg else "?"
            notes = []
            if pkg and pkg["dep"]:
                notes.append("**deprecated upstream**")
            if m.get("note"):
                notes.append(m["note"])
            if m.get("ack"):
                notes.append(f"Accepted: {m['ack']}")
            updated = pkg["u"] if pkg else "not found"
            out.append(f"| [{m['id']}]({page_url(m['id'])}) | {version} | {status} | {updated} | {size} | "
                       f"{' '.join(notes).replace('|', '/')} |")
        out.append("")
    deps = [r for r in sorted(records.values(), key=lambda r: r["id"].lower()) if not r["direct"]]
    if deps:
        out += ["## Dependencies pulled in automatically", "",
                "| Package | Version | Last updated | Needed by |", "|---|---|---|---|"]
        for r in deps:
            needed = ", ".join(x.partition("-")[2] for x in r["required_by"][:6])
            if len(r["required_by"]) > 6:
                needed += f", +{len(r['required_by']) - 6} more"
            flag = " **(deprecated)**" if r["deprecated"] else ""
            out.append(f"| [{r['id']}]({page_url(r['id'])}){flag} | {r['version']} | {r['updated']} | {needed} |")
        out.append("")
    return "\n".join(out)


def _run_resolve(args, quiet=False):
    index = load_index()
    pkgs = index["packages"]
    pack, layers, mods = load_modlist()
    selected = select(mods, args.all_layers, args.with_test, args.layers, args.add, args.without)
    locked = {p["id"]: p["version"] for p in load_lock()["packages"]}
    update = "all" if "all" in args.update else set(args.update)
    records, errors, warnings, notes = resolve(pkgs, pack, selected, locked, update)
    if not quiet:
        total = sum(r["size"] for r in records.values())
        n_direct = sum(1 for r in records.values() if r["direct"])
        print(f"Index fetched {index['fetched']}. Resolved {len(records)} packages "
              f"({n_direct} chosen + {len(records) - n_direct} dependencies), {human(total)}.")
        for label, items in (("note", notes), ("WARNING", warnings), ("ERROR", errors)):
            for item in items:
                print(f"  {label}: {item}")
    return pack, layers, mods, pkgs, records, errors, warnings


def cmd_resolve(args) -> int:
    pack, layers, mods, pkgs, records, errors, _ = _run_resolve(args)
    trial = _is_trial(args)
    if errors:
        print(f"{len(errors)} error(s); nothing written.")
        return 1
    payload = lock_payload(pack, records)
    if args.check:
        current = {(p["id"], p["version"], p["direct"]) for p in load_lock()["packages"]}
        wanted = {(p["id"], p["version"], p["direct"]) for p in payload["packages"]}
        if current != wanted:
            for pid, version, _ in sorted(wanted - current):
                print(f"  lock is missing or differs: {pid}-{version}")
            for pid, version, _ in sorted(current - wanted):
                print(f"  lock has extra or differs:  {pid}-{version}")
            print("Lock file is out of date. Run: python3 tools/shackpack.py resolve")
            return 1
        print("Lock file matches modlist.toml.")
        return 0
    if trial or args.dry_run:
        print("Validation only (trial selection or --dry-run); lock file not written.")
        return 0
    LOCK.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    MODLIST_MD.parent.mkdir(parents=True, exist_ok=True)
    MODLIST_MD.write_text(render_modlist(pack, layers, mods, records, pkgs), encoding="utf-8")
    print(f"Wrote {LOCK.relative_to(ROOT)} and {MODLIST_MD.relative_to(ROOT)}.")
    return 0


# --------------------------------------------------------------------------- export / build

def _zip_add(zf: zipfile.ZipFile, arcname: str, data: bytes) -> None:
    info = zipfile.ZipInfo(arcname, date_time=ZIP_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    zf.writestr(info, data)


def _pack_files(folder: Path) -> list[tuple[str, Path]]:
    if not folder.is_dir():
        return []
    files = [p for p in sorted(folder.rglob("*")) if p.is_file() and p.name != ".gitkeep"]
    return [(p.relative_to(folder).as_posix(), p) for p in files]


def _config_files() -> list[tuple[str, Path]]:
    return _pack_files(CONFIG_DIR)


def _plugin_files() -> list[tuple[str, Path]]:
    """The pack's own files for BepInEx/plugins: no code, only what a mod reads from there.

    Emblem finds its pictures in any folder named Emblem under BepInEx/plugins, so the logo works
    both where an r2modman profile import puts it (BepInEx/plugins/Emblem/...) and where a mod
    manager installs the Thunderstore package (BepInEx/plugins/<Team-Name>/Emblem/...).
    """
    files = _pack_files(PLUGIN_FILES_DIR)
    code = [rel for rel, _ in files if rel.lower().endswith((".dll", ".exe"))]
    if code:
        raise Fail("pack/plugins holds code, which the pack does not ship: " + ", ".join(code))
    return files


def _packages_for(args) -> tuple[dict, list[dict], bool]:
    """(pack, [{id, version}], trial). From the lock, or a fresh resolve for a trial selection."""
    trial = _is_trial(args)
    if trial:
        pack, _, _, _, records, errors, _ = _run_resolve(args)
        if errors:
            raise Fail("cannot export: resolve reported errors")
        packages = [{"id": r["id"], "version": r["version"], "size": r["size"]} for r in records.values()]
    else:
        pack, _, _ = load_modlist()
        packages = load_lock()["packages"]
        if not packages:
            raise Fail("lock file is empty. Run: python3 tools/shackpack.py resolve")
    return pack, sorted(packages, key=lambda p: p["id"].lower()), trial


def _helper_ids(pack: dict) -> list[str]:
    return [raw if isinstance(raw, str) else str(raw.get("id", "")) for raw in pack.get("boot_helpers", [])]


def _with_helpers(pack: dict, packages: list[dict]) -> tuple[list[dict], list[str]]:
    """Add the mods named in [pack].boot_helpers: test-only tools for boot-test, never shipped.

    They are resolved on top of the given package list, so the lock stays the authority for
    everything the pack itself contains.
    """
    have = {p["id"] for p in packages}
    helpers = []
    for raw in pack.get("boot_helpers", []):
        mod = {"id": raw} if isinstance(raw, str) else dict(raw)
        if not ID_RE.match(str(mod.get("id", ""))):
            raise Fail(f"modlist.toml: boot_helpers entry '{mod.get('id')}' is not a Team-Name id")
        if mod["id"] not in have:
            helpers.append({**mod, "tier": "use", "layer": "boot helper", "layer_enabled": True})
    if not helpers:
        return packages, []
    locked = {p["id"]: p["version"] for p in packages}
    records, errors, _, _ = resolve(load_index()["packages"], pack, helpers, locked, set())
    if errors:
        raise Fail("boot helpers: " + "; ".join(errors))
    extra = [{"id": r["id"], "version": r["version"], "size": r["size"]}
             for r in records.values() if r["id"] not in have]
    return sorted(packages + extra, key=lambda p: p["id"].lower()), [h["id"] for h in helpers]


def cmd_export(args) -> int:
    pack, packages, trial = _packages_for(args)
    profile = args.profile_name or (pack["profile"] + (" trial" if trial else ""))
    if not PROFILE_NAME_RE.match(profile):
        raise Fail(f"profile name '{profile}': r2modman only takes letters, digits, spaces, '_', '-' and '.', "
                   "starting with a letter or digit")
    lines = [f"profileName: {json.dumps(profile)}", "mods:"]
    for p in packages:
        major, minor, patch = vkey(p["version"])
        lines += [f"  - name: {json.dumps(p['id'])}", "    version:", f"      major: {major}",
                  f"      minor: {minor}", f"      patch: {patch}", "    enabled: true"]
    DIST.mkdir(exist_ok=True)
    out = DIST / f"{pack['name']}-{pack['version']}{'-trial' if trial else ''}.r2z"
    configs, extras = _config_files(), _plugin_files()
    with zipfile.ZipFile(out, "w") as zf:
        _zip_add(zf, "export.r2x", ("\n".join(lines) + "\n").encode())
        for rel, path in configs:
            _zip_add(zf, f"config/{rel}", path.read_bytes())
        for rel, path in extras:   # r2modman extracts these relative to the profile folder
            _zip_add(zf, f"BepInEx/plugins/{rel}", path.read_bytes())
    print(f"Wrote {out.relative_to(ROOT)}: profile \"{profile}\", {len(packages)} packages, "
          f"{len(configs)} config file(s), {len(extras)} other file(s).")
    print("Import it in r2modman: Profiles -> Import / Update -> From file.")
    return 0


def _png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise Fail(f"{path} is not a PNG")
    return struct.unpack(">II", head[16:24])


def cmd_build(args) -> int:
    pack, packages, trial = _packages_for(args)
    if trial:
        raise Fail("build only works from the lock file (no --with-test / --all-layers)")
    if not re.fullmatch(r"[A-Za-z0-9_]+", pack["name"]):
        raise Fail("pack name may only contain letters, digits and underscores")
    if not re.fullmatch(r"\d+\.\d+\.\d+", pack["version"]):
        raise Fail("pack version must be x.y.z")
    if len(pack["description"]) > 250:
        raise Fail(f"pack description is {len(pack['description'])} characters; Thunderstore allows 250")
    icon = ROOT / "assets" / "icon.png"
    if _png_size(icon) != (256, 256):
        raise Fail("assets/icon.png must be 256x256")
    website = pack.get("website", "")
    if not website.startswith("https://"):
        raise Fail("[pack].website in modlist.toml must be the repository URL before building")
    readme = TS_README.read_text(encoding="utf-8").replace("{{REPO_URL}}", website.rstrip("/"))
    manifest = {
        "name": pack["name"],
        "version_number": pack["version"],
        "website_url": website,
        "description": pack["description"],
        "dependencies": [f"{p['id']}-{p['version']}" for p in packages],
    }
    DIST.mkdir(exist_ok=True)
    out = DIST / f"{pack['team']}-{pack['name']}-{pack['version']}.zip"
    configs, extras = _config_files(), _plugin_files()
    with zipfile.ZipFile(out, "w") as zf:
        _zip_add(zf, "manifest.json", (json.dumps(manifest, indent=2) + "\n").encode())
        _zip_add(zf, "icon.png", icon.read_bytes())
        _zip_add(zf, "README.md", readme.encode())
        _zip_add(zf, "CHANGELOG.md", (ROOT / "CHANGELOG.md").read_bytes())
        for rel, path in configs:
            _zip_add(zf, f"config/{rel}", path.read_bytes())
        for rel, path in extras:   # a mod manager puts these into BepInEx/plugins/<Team-Name>/
            _zip_add(zf, f"plugins/{rel}", path.read_bytes())
    print(f"Wrote {out.relative_to(ROOT)}: {len(packages)} dependencies, {len(configs)} config file(s), "
          f"{len(extras)} other file(s).")
    # The publish file for Thunderstore's command-line tool (tcli). It holds no token: the owner's upload
    # script reads that by itself. AI-written configuration carries the ai-generated category, as the
    # LethalCompanyModding Code of Conduct asks.
    publish = DIST / f"{pack['name']}.toml"
    publish.write_text("\n".join([
        "[config]", 'schemaVersion = "0.0.1"', "",
        "[package]", f'namespace = "{pack["team"]}"', f'name = "{pack["name"]}"',
        f'versionNumber = "{pack["version"]}"', f"description = {json.dumps(pack['description'])}",
        f'websiteUrl = "{website}"', "containsNsfwContent = false", "",
        "[publish]", 'repository = "https://thunderstore.io"', f'communities = ["{COMMUNITY}"]', "",
        "[publish.categories]", f'{COMMUNITY} = ["modpacks", "ai-generated"]', ""]))
    print(f"Wrote {publish.relative_to(ROOT)}: the publish file for tcli.")
    return 0


# --------------------------------------------------------------------------- diff / search / info

def cmd_diff(args) -> int:
    pkgs = load_index()["packages"]
    packages = load_lock()["packages"]
    changed = 0
    for p in packages:
        pkg = pkgs.get(p["id"])
        if pkg is None:
            print(f"  GONE        {p['id']} (locked {p['version']})")
            changed += 1
            continue
        latest, _, date, _ = pkg["v"][0]
        flags = []
        if pkg["dep"]:
            flags.append("DEPRECATED")
        if vkey(latest) > vkey(p["version"]):
            flags.append(f"update {p['version']} -> {latest} ({date})")
        if flags:
            print(f"  {p['id']}: {'; '.join(flags)}")
            changed += 1
    print(f"{changed} of {len(packages)} locked packages have upstream changes.")
    return 0


def cmd_search(args) -> int:
    pkgs = load_index()["packages"]
    pattern = re.compile(args.pattern, re.I)
    hits = []
    for pid, p in pkgs.items():
        if p["dep"] and not args.deprecated:
            continue
        if args.cat and args.cat.lower() not in (c.lower() for c in p["cat"]):
            continue
        if args.since and p["u"] < args.since:
            continue
        if pattern.search(pid) or pattern.search(p["desc"]):
            hits.append((p["dl"], pid, p))
    for dl, pid, p in sorted(hits, reverse=True)[: args.limit]:
        flag = " [DEPRECATED]" if p["dep"] else ""
        print(f"{pid} {p['v'][0][0]} | {p['u']} | {dl:,} dl | {human(p['v'][0][1])}{flag}\n    {p['desc'][:150]}")
    print(f"{len(hits)} match(es); showing up to {args.limit}, most downloaded first.")
    return 0


def cmd_info(args) -> int:
    pkgs = load_index()["packages"]
    for pid in args.ids:
        p = pkgs.get(pid)
        if p is None:
            print(f"{pid}: not found")
            continue
        version, size, date, deps = p["v"][0]
        print(f"{pid} {version} ({date}, {human(size)}){' [DEPRECATED]' if p['dep'] else ''}")
        print(f"  updated {p['u']} | {p['dl']:,} downloads | {', '.join(p['cat'])}")
        print(f"  {p['desc']}")
        print(f"  site: {p['web'] or '-'}")
        print(f"  page: {page_url(pid)}")
        print(f"  deps: {', '.join(deps) or '-'}")
        print(f"  versions: {', '.join(f'{v[0]} ({v[2]})' for v in p['v'][:6])}")
    return 0


# --------------------------------------------------------------------------- profile helpers

def _profile_dir(name: str | None) -> Path:
    pack, _, _ = load_modlist()
    path = R2_PROFILES / (name or pack["profile"])
    if not path.is_dir():
        have = ", ".join(sorted(p.name for p in R2_PROFILES.iterdir())) if R2_PROFILES.is_dir() else "none"
        raise Fail(f"r2modman profile not found: {path}\n  Profiles present: {have}")
    return path


def cmd_pull_config(args) -> int:
    src = (BOOT_PROFILE if args.boot else _profile_dir(args.profile)) / "BepInEx" / "config"
    if not src.is_dir():
        raise Fail(f"no config folder yet at {src} (launch the game once first)")
    available = {p.relative_to(src).as_posix(): p for p in src.rglob("*") if p.is_file()}
    if args.files:
        wanted = sorted(rel for rel in available
                        if any(fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(Path(rel).name, pat)
                               for pat in args.files))
        if not wanted:
            raise Fail("no config files in the profile match: " + ", ".join(args.files))
    else:
        wanted = [rel for rel, _ in _config_files()]
    counts = collections.Counter()
    for rel in wanted:
        source, dest = available.get(rel), CONFIG_DIR / rel
        if source is None:
            print(f"  missing in profile: {rel}")
            counts["missing"] += 1
        elif dest.exists() and dest.read_bytes() == source.read_bytes():
            counts["unchanged"] += 1
        else:
            print(f"  {'updated' if dest.exists() else 'added'}: {rel}")
            counts["updated" if dest.exists() else "added"] += 1
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    print(", ".join(f"{n} {k}" for k, n in counts.items()) or "nothing tracked yet; name files to start tracking")
    return 0


# AsyncLoggers puts a timestamp in front of every line once it is active: "[23:31:30.8444355] [Info   :..."
LINE_RE = re.compile(r"^(?:\[[\d:.]+\] )?\[(Debug|Info|Message|Warning|Error|Fatal)\s*:\s*(.+?)\] (.*)$")
LOAD_FAIL_RE = re.compile(r"Skipping \[|Could not load \[|Error loading \[|missing dependenc|incompatible", re.I)
SIGNATURES = ["TypeLoadException", "MissingMethodException", "MissingFieldException",
              "ReflectionTypeLoadException", "HarmonyException", "Could not load file or assembly",
              "FileNotFoundException", "Failed to patch", "Failed to apply"]


def _log_key(level: str, source: str, text: str) -> str:
    """One log message with the changing parts (numbers) blanked, for grouping and for the baseline."""
    kind = "W" if level == "Warning" else "E"
    return f"{kind}\t{source}\t{re.sub(r'[0-9]+', '#', text)[:200]}"


def load_baseline() -> set[str]:
    if not BASELINE.exists():
        return set()
    return {line for line in BASELINE.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")}


def load_allowlist() -> list[re.Pattern]:
    if not ALLOWLIST.exists():
        return []
    return [re.compile(raw.strip()) for raw in ALLOWLIST.read_text(encoding="utf-8").splitlines()
            if raw.strip() and not raw.lstrip().startswith("#")]


def load_accepted_faults() -> list[tuple[re.Pattern, re.Pattern]]:
    """Smoke-test steps that may fail for a reason the pack owner has accepted: 'step :: pattern of its detail'."""
    faults = []
    if ACCEPTED_FAULTS.exists():
        for raw in ACCEPTED_FAULTS.read_text(encoding="utf-8").splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            step, sep, detail = raw.partition("::")
            if not sep or not step.strip() or not detail.strip():
                raise Fail(f"{ACCEPTED_FAULTS.name}: '{raw.strip()}' is not 'step :: pattern'")
            faults.append((re.compile(step.strip()), re.compile(detail.strip())))
    return faults


def load_sweep_skip() -> dict[str, str]:
    """Enemy types the sweep leaves out, with the reason: 'Name :: why' lines of pack/sweep-skip.txt."""
    skipped = {}
    if SWEEP_SKIP.exists():
        for raw in SWEEP_SKIP.read_text(encoding="utf-8").splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            name, sep, why = raw.partition("::")
            if not sep or not name.strip() or not why.strip():
                raise Fail(f"{SWEEP_SKIP.name}: '{raw.strip()}' is not 'Name :: why'")
            skipped[name.strip()] = why.strip()
    return skipped


def judge_smoke(report: dict) -> tuple[bool, list[str]]:
    """(did the run pass, names of the steps that failed in an accepted way).

    A step counts as accepted only if its name and its detail both match an entry in accepted-faults.txt. A run
    that was stopped early, a step that never finished, or a step that failed for any other reason fails the run.
    """
    faults = load_accepted_faults()
    steps = report.get("steps", [])
    known = [s["name"] for s in steps if s.get("status") == "failed"
             and any(n.fullmatch(s["name"]) and d.search(s.get("detail", "")) for n, d in faults)]
    if report.get("status") == "passed":
        return True, known
    others = [s for s in steps if s.get("status") != "ok" and s["name"] not in known]
    return report.get("status") == "failed" and not report.get("aborted") and bool(known) and not others, known


def save_baseline(log_path: Path) -> int:
    """Add every warning and error in this log to the baseline of what the unmodded game prints."""
    known = load_baseline()
    before = len(known)
    with open(log_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LINE_RE.match(line.rstrip("\r\n"))
            if m and m[1] in ("Warning", "Error", "Fatal") and m[2].strip() != "ShackSmoke":
                known.add(_log_key(m[1], m[2].strip(), m[3]))
    header = ("# Warnings and errors the game prints with no mods installed (only the mod loader and the ShackSmoke\n"
              "# test plugin). scan-log leaves these out so that what remains comes from mods.\n"
              "# Generated by: python3 tools/shackpack.py smoke-test --layers none --add BepInEx-BepInExPack --save-baseline\n"
              "# Columns: W(arning) or E(rror), log source, message with numbers replaced by #.\n")
    BASELINE.write_text(header + "\n".join(sorted(known)) + "\n", encoding="utf-8")
    return len(known) - before


def cmd_scan_log(args) -> int:
    if args.file:
        path = Path(args.file)
    elif args.boot:
        path = BOOT_PROFILE / "BepInEx" / "LogOutput.log"
    else:
        path = _profile_dir(args.profile) / "BepInEx" / "LogOutput.log"
    failed = scan_log(path, args.max)
    return 1 if failed and not args.no_fail else 0


def scan_log(path: Path, max_groups: int = 25) -> bool:
    """Print a triage of a BepInEx log. Returns True when problems were found."""
    if not path.is_file():
        raise Fail(f"no log at {path} (launch the modded game once first)")
    entries: list[list] = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\r\n")
            m = LINE_RE.match(line)
            if m:
                entries.append([m[1], m[2].strip(), m[3], []])
            elif entries:
                entries[-1][3].append(line)
    allow = load_allowlist()

    stamp = dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    loaded = [e for e in entries if e[1] == "BepInEx" and e[2].startswith("Loading [")]
    complete = any("Chainloader startup complete" in e[2] for e in entries)
    banner = next((e[2] for e in entries if e[2].startswith("BepInEx ")), "BepInEx version line not found")
    print(f"Log: {path}\n     written {stamp}, {len(entries)} entries")
    print(f"{banner}\nPlugins loaded: {len(loaded)} | chainloader finished: {'yes' if complete else 'NO'}")

    load_failures = [e for e in entries if e[1] == "BepInEx" and e[0] in ("Warning", "Error", "Fatal")
                     and LOAD_FAIL_RE.search(e[2])]
    load_allowed = [e for e in load_failures if any(rx.search(e[2]) for rx in allow)]
    load_failures = [e for e in load_failures if e not in load_allowed]
    if load_allowed:
        print(f"\nPlugins skipped, understood and on the allowlist ({len(load_allowed)}): "
              + "; ".join(e[2][:120] for e in load_allowed[:max_groups]))
    if load_failures:
        print(f"\nPlugins skipped or failed to load ({len(load_failures)}):")
        for e in load_failures[:max_groups]:
            print(f"  [{e[0]}] {e[2][:260]}")

    baseline = load_baseline()
    vanilla = 0               # messages the unmodded game prints too
    groups: dict[tuple, list] = {}
    allowed = 0
    for e in entries:
        if e[0] not in ("Error", "Fatal") or e[1] == "ShackSmoke":
            continue
        text = e[2] + "\n" + "\n".join(e[3])
        if any(rx.search(text) for rx in allow):
            allowed += 1
            continue
        if _log_key(e[0], e[1], e[2]) in baseline:
            vanilla += 1
            continue
        key = (e[1], re.sub(r"\d+", "#", e[2])[:180])
        groups.setdefault(key, []).append(e)
    n_errors = sum(len(v) for v in groups.values())
    print(f"\nErrors: {n_errors} in {len(groups)} group(s)" + (f" (+{allowed} allowlisted)" if allowed else ""))
    for (source, _), items in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:max_groups]:
        first = items[0]
        print(f"  x{len(items):<4} [{source}] {first[2][:240]}")
        for extra in [ln.strip() for ln in first[3] if ln.strip()][:3]:
            print(f"          {extra[:200]}")
    if len(groups) > max_groups:
        print(f"  ... {len(groups) - max_groups} more group(s); raise --max to see them")

    blob_counts = collections.Counter()
    for e in entries:
        if e[0] in ("Error", "Fatal", "Warning"):
            text = e[2] + " " + " ".join(e[3][:4])
            if any(rx.search(text) for rx in allow):
                continue
            for sig in SIGNATURES:
                if sig in text:
                    blob_counts[sig] += 1
    if blob_counts:
        print("\nBreakage signatures: " + ", ".join(f"{k} x{v}" for k, v in blob_counts.most_common()))

    warn: dict[tuple, int] = {}
    warn_allowed = 0
    for e in entries:
        if e[0] != "Warning":
            continue
        if any(rx.search(e[2]) for rx in allow):
            warn_allowed += 1
            continue
        if _log_key(e[0], e[1], e[2]) in baseline:
            vanilla += 1
            continue
        key = (e[1], re.sub(r"\d+", "#", e[2])[:200])
        warn[key] = warn.get(key, 0) + 1
    print(f"\nWarnings: {sum(warn.values())} in {len(warn)} group(s)"
          + (f" (+{warn_allowed} allowlisted)" if warn_allowed else "") + " - these do not fail the scan")
    if vanilla:
        print(f"Left out: {vanilla} warning/error line(s) the unmodded game prints too ({BASELINE.name})")
    for (source, text), n in sorted(warn.items(), key=lambda kv: -kv[1])[:max_groups]:
        print(f"  x{n:<4} [{source}] {text}")
    if len(warn) > max_groups:
        print(f"  ... {len(warn) - max_groups} more group(s); raise --max to see them")
    failed = n_errors > 0 or bool(load_failures) or not complete
    print("\nRESULT: " + ("problems found" if failed else "clean boot"))
    return failed


# --------------------------------------------------------------------------- local install + boot test

def plan_install(pid: str, files: list[tuple[str, ...]]) -> dict[tuple[str, ...], str]:
    """Where each file of a package lands in the profile, mirroring r2modman.

    r2modman's rule installer: a folder named like a rule's last path segment (plugins, core,
    patchers, monomod, config) is copied whole into that rule's location; any other folder is
    descended into and its files are placed, flattened, by extension (.mm.dll -> monomod,
    everything else -> plugins). Plugin-style locations get one sub-folder per mod.
    The mod loader package is copied to the profile root instead.
    """
    if pid.lower() == LOADER_PACKAGE:
        base = {"manifest.json", "readme.md", "icon.png"}
        return {f: "/".join(f[1:]) for f in files
                if len(f) > 1 and f[0] == LOADER_ROOT and not (len(f) == 2 and f[1].lower() in base)}

    def location(route: str, per_mod: bool) -> str:
        return f"{route}/{pid}" if per_mod else route

    by_dirname = {route.rsplit("/", 1)[1].lower(): location(route, per_mod)
                  for route, _, per_mod, _ in INSTALL_RULES}
    default = next(location(route, per_mod) for route, _, per_mod, is_default in INSTALL_RULES if is_default)

    def location_for_file(name: str) -> str:
        best, best_len = default, 0
        for route, extensions, per_mod, _ in INSTALL_RULES:
            for ext in extensions:
                if name.lower().endswith(ext) and len(ext) > best_len:
                    best, best_len = location(route, per_mod), len(ext)
        return best

    plan: dict[tuple[str, ...], str] = {}

    def walk(prefix: tuple[str, ...]) -> None:
        depth = len(prefix)
        inside = [f for f in files if f[:depth] == prefix]
        subdirs: list[str] = []
        for f in inside:
            if len(f) == depth + 1:
                plan[f] = f"{location_for_file(f[-1])}/{f[-1]}"
            elif f[depth] not in subdirs:
                subdirs.append(f[depth])
        for name in subdirs:
            dest = by_dirname.get(name.lower())
            if dest is None:
                walk(prefix + (name,))
                continue
            for f in inside:
                if len(f) > depth + 1 and f[depth] == name:
                    plan[f] = dest + "/" + "/".join(f[depth + 1:])

    walk(())
    return plan


def _zip_files(zf: zipfile.ZipFile) -> dict[tuple[str, ...], zipfile.ZipInfo]:
    out = {}
    for info in zf.infolist():
        name = info.filename.replace("\\", "/")
        if name.endswith("/") or stat.S_ISLNK(info.external_attr >> 16):
            continue
        parts = tuple(p for p in name.split("/") if p not in ("", "."))
        if not parts or ".." in parts or ":" in parts[0]:
            raise Fail(f"unsafe path in package archive: {info.filename!r}")
        out[parts] = info
    return out


def _download(package: dict) -> Path:
    pid, version = package["id"], package["version"]
    dest = PKG_CACHE / f"{pid}-{version}.zip"
    if dest.exists() and dest.stat().st_size == package["size"]:
        return dest
    team, _, name = pid.partition("-")
    url = f"https://thunderstore.io/package/download/{team}/{name}/{version}/"
    part = dest.with_suffix(".part")
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "shackpack"})
            with urllib.request.urlopen(req, timeout=300) as resp, open(part, "wb") as f:
                shutil.copyfileobj(resp, f, 1 << 20)   # streamed to disk, so large packages are fine
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt == 4:
                raise Fail(f"download failed for {pid}-{version}: {exc}")
            time.sleep(5 * (attempt + 1))
    if part.stat().st_size != package["size"]:
        raise Fail(f"{pid}-{version}: downloaded {part.stat().st_size} bytes, index says {package['size']}")
    part.replace(dest)
    return dest


def install_profile(packages: list[dict], profile: Path, fresh_config: bool) -> None:
    """Build a BepInEx profile folder from Thunderstore packages, laid out the way r2modman would."""
    if TEST_ROOT not in profile.parents:
        raise Fail(f"refusing to manage a profile outside {TEST_ROOT}")
    PKG_CACHE.mkdir(parents=True, exist_ok=True)
    missing = [p for p in packages
               if not ((PKG_CACHE / f"{p['id']}-{p['version']}.zip").exists()
                       and (PKG_CACHE / f"{p['id']}-{p['version']}.zip").stat().st_size == p["size"])]
    print(f"Packages: {len(packages)} ({len(missing)} to download, {human(sum(p['size'] for p in missing))})")
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(_download, missing))

    config_dir = profile / "BepInEx" / "config"
    saved = TEST_ROOT / "config.keep"
    if saved.exists():
        shutil.rmtree(saved)
    if config_dir.is_dir() and not fresh_config:
        shutil.move(config_dir, saved)
    if profile.exists():
        shutil.rmtree(profile)
    profile.mkdir(parents=True)

    n_files = 0
    for p in sorted(packages, key=lambda p: (p["id"].lower() != LOADER_PACKAGE, p["id"].lower())):
        with zipfile.ZipFile(PKG_CACHE / f"{p['id']}-{p['version']}.zip") as zf:
            files = _zip_files(zf)
            for parts, rel in plan_install(p["id"], list(files)).items():
                target = profile / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(files[parts]) as src, open(target, "wb") as out:
                    shutil.copyfileobj(src, out, 1 << 20)
                n_files += 1
    if saved.exists():   # configs written by earlier boots, minus anything a package ships itself
        for path in saved.rglob("*"):
            if path.is_file():
                target = config_dir / path.relative_to(saved)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, target)
        shutil.rmtree(saved)
    for rel, path in _config_files():   # the pack's tuned configs always win
        target = config_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    for rel, path in _plugin_files():   # where an r2modman import of the .r2z puts them
        target = profile / "BepInEx" / "plugins" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (profile / "shackpack-profile.json").write_text(json.dumps(
        {"packages": [f"{p['id']}-{p['version']}" for p in packages]}, indent=1) + "\n")
    print(f"Installed {len(packages)} packages ({n_files} files) -> {profile}")


def _boot_packages(args) -> list[dict]:
    pack, packages, _ = _packages_for(args)
    if not args.no_helpers:
        packages, helpers = _with_helpers(pack, packages)
        if helpers:
            print(f"Boot helpers (test only, never part of the pack): {', '.join(helpers)}")
    return packages


def cmd_install(args) -> int:
    install_profile(_boot_packages(args), BOOT_PROFILE, args.fresh_config)
    return 0


def _steam() -> Steam:
    if STEAM is None:
        override = os.environ.get("SHACKPACK_STEAM_ROOT")
        if override:
            raise Fail(f"SHACKPACK_STEAM_ROOT is set to {override}, but there is no steam.sh in that folder")
        raise Fail("Steam was not found in the usual places under your home folder (ordinary install, Flatpak, "
                   "Snap). Set SHACKPACK_STEAM_ROOT to the folder that holds steam.sh and steamapps/.")
    return STEAM


def _steam_root() -> Path:
    return _steam().root


def _game_dirs() -> tuple[Path, Path]:
    """(game folder, Proton prefix folder) for Lethal Company."""
    root = _steam_root()
    libraries = [root]
    vdf = root / "steamapps" / "libraryfolders.vdf"
    if vdf.is_file():
        libraries += [Path(m) for m in re.findall(r'"path"\s+"([^"]+)"', vdf.read_text(errors="replace"))]
    game = None
    prefixes: list[Path] = []
    for lib in dict.fromkeys(p.resolve() for p in libraries):
        candidate = lib / "steamapps" / "common" / GAME_FOLDER
        if game is None and (candidate / GAME_EXE).is_file():
            game = candidate
        candidate = lib / "steamapps" / "compatdata" / STEAM_APP_ID
        if (candidate / "pfx" / "user.reg").is_file():
            prefixes.append(candidate)
    if game is None:
        raise Fail("Lethal Company is not installed in any Steam library")
    if not prefixes:
        raise Fail("no Proton prefix for Lethal Company yet; start the game once from Steam first")
    # A stale prefix can be left behind in another library (seen once: one on an SD card, one in /home). Wine rewrites user.reg on every run, so the newest one is the prefix Steam really uses.
    prefixes.sort(key=lambda c: (c / "pfx" / "user.reg").stat().st_mtime, reverse=True)
    if len(prefixes) > 1:
        print(f"Proton prefix: {prefixes[0]} (most recently used of {len(prefixes)})")
    return game, prefixes[0]


class _ConversionWatch:
    """BundleSlimmer converts the mods' bundles before BepInEx opens its log: minutes on a new install.

    It writes each bundle it converts next to the original as NAME.slimming. While one of those exists the
    game is working, not stuck, so the wait for the log starts again and the run's time limit grows by it.
    """
    SUFFIX = ".slimming"

    def __init__(self):
        self.first = self.last = None
        self.reported = False

    def busy(self, now: float) -> bool:
        if not any((BOOT_PROFILE / "BepInEx" / "plugins").rglob("*" + self.SUFFIX)):
            return False
        if self.first is None:
            self.first = now
            print("  BundleSlimmer is converting the mods' bundles before the game starts")
        self.last = now
        return True

    def waited_since(self, started: float) -> float:
        return self.last if self.last is not None else started

    def seconds(self) -> float:
        return 0.0 if self.first is None else self.last - self.first

    def log_opened(self, now: float, started: float) -> None:
        if self.first is not None and not self.reported:
            self.reported = True
            print(f"  BundleSlimmer finished converting; the log opened {now - started:.0f}s after launch")


def _game_pids() -> list[int]:
    pids = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            if GAME_EXE.encode() in (entry / "cmdline").read_bytes():
                pids.append(int(entry.name))
        except OSError:
            continue
    return pids


def _video_memory(pids: set[int]) -> tuple[float | None, float | None]:
    """Video memory in GB: (held by the game, in use on the whole card). An NVIDIA card gives both through nvidia-smi.
    An AMD or Intel one only gives the card's total, through sysfs."""
    smi = shutil.which("nvidia-smi")
    if smi:
        try:
            def ask(what: str) -> str:
                return subprocess.run([smi, f"--query-{what}", "--format=csv,noheader,nounits"],
                                      capture_output=True, text=True, timeout=5).stdout
            rows = [line.split(",") for line in ask("compute-apps=pid,used_memory").splitlines() if line.count(",") == 1]
            mine = [int(mib) for pid, mib in rows if int(pid) in pids]
            return (max(mine) / 1024 if mine else None), int(ask("gpu=memory.used").split()[0]) / 1024
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            return None, None
    used = 0
    for name in ("mem_info_vram_used", "mem_info_gtt_used"):
        for path in Path("/sys/class/drm").glob(f"card*/device/{name}"):
            try:
                used += int(path.read_text())
            except (OSError, ValueError):
                pass
    return None, (used / 2**30 if used else None)


def _game_memory() -> dict | None:
    """What the running game holds, read from outside it, in GB: the memory of its process ("ram", and "swap" for
    what was pushed out), its video memory ("video", and "card" for the whole card), and what the machine still has
    to give ("free"). None when no game is running."""
    pids, best = _game_pids(), None
    for pid in pids:
        try:
            status = dict(line.split(":", 1) for line in Path(f"/proc/{pid}/status").read_text().splitlines() if ":" in line)
            ram, swap = (int(status.get(key, "0 kB").split()[0]) for key in ("VmRSS", "VmSwap"))
        except (OSError, ValueError, IndexError):
            continue
        if best is None or ram > best[0]:
            best = (ram, swap)      # the wrappers Steam starts carry the game's name too; the game is the big one
    if best is None:
        return None
    try:
        meminfo = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
        free = int(meminfo["MemAvailable"].split()[0]) / 2**20
    except (OSError, KeyError, ValueError, IndexError):
        free = None
    video, card = _video_memory(set(pids))
    return {"ram": best[0] / 2**20, "swap": best[1] / 2**20, "free": free, "video": video, "card": card}


def _print_memory(samples: list[tuple[str, dict]], last: dict | None, stopped_midway: bool) -> None:
    """The memory readings taken as each step ended. A game that needs more than the machine has does not log an
    error first: it stops, or the whole machine does."""
    if not samples:
        return

    def gb(value) -> str:
        return f"{value:6.1f}" if value is not None else "     -"

    def row(label: str, sample: dict, where: str = "") -> None:
        print(f"  {label:<24}{gb(sample['ram'])}{gb(sample['video'])}{gb(sample['card'])}{gb(sample['free'])}"
              + (f"{gb(sample['swap'])} pushed out to swap" if sample["swap"] >= 0.05 else "") + where)

    by_step = dict(samples)
    print("Memory in GB, read from outside the game as each step ended:")
    print(f"  {'':<24}{'game':>6}{'video':>6}{'card':>6}{'left':>6}   (the game's own memory, its video memory, "
          "all video memory in use, memory the machine has left)")
    for label, step in (("at the main menu", "main-menu"), ("in orbit", "host")):
        if step in by_step:
            row(label, by_step[step])
    back = [(step, sample) for step, sample in samples if step.startswith("takeoff:")]
    if back:
        row("after the first landing", back[0][1])
    if len(back) > 1:
        row(f"after landing {len(back)}", back[-1][1])
        first, final, n = back[0][1], back[-1][1], len(back) - 1
        grown = [f"{(final[key] - first[key]) / n * 1024:+.0f} MB of {name}" for key, name in
                 (("ram", "memory"), ("video", "video memory")) if first[key] is not None and final[key] is not None]
        print(f"  each landing after the first added, on average: {', '.join(grown)}")
    for key, name in (("ram", "memory"), ("card", "video memory in use")):
        known = [(sample[key], step) for step, sample in samples if sample[key] is not None]
        if known:
            value, step = max(known)
            print(f"  most {name}: {value:.1f} GB, at the end of '{step}'")
    if stopped_midway and last:
        row("when the game stopped", last, "   (the last reading before it went)")


def _ensure_dll_override(compat: Path, dll: str = "winhttp") -> bool:
    """Make Wine load the game folder's winhttp.dll (BepInEx's entry point). Same edit r2modman makes."""
    reg = compat / "pfx" / "user.reg"
    lines = reg.read_bytes().decode("latin-1").split("\n")
    wanted = f'"{dll}"="native,builtin"'
    header = "[Software\\\\Wine\\\\DllOverrides]"
    start = next((i for i, line in enumerate(lines) if line.startswith(header)), None)
    if start is None:
        lines += [f"{header} {int(time.time())}", wanted, ""]
    else:
        begin = start + 1
        if begin < len(lines) and lines[begin].startswith("#time="):
            begin += 1
        end = next((i for i in range(begin, len(lines)) if not lines[i].strip()), len(lines))
        existing = next((i for i in range(begin, end) if lines[i].startswith(f'"{dll}"=')), None)
        if existing is None:
            lines.insert(end, wanted)
        elif lines[existing].rstrip("\r") == wanted:
            return False
        else:
            lines[existing] = wanted
    backup = reg.with_name("user.reg.shackpack.bak")
    if not backup.exists():
        shutil.copyfile(reg, backup)
    reg.write_bytes("\n".join(lines).encode("latin-1"))
    return True


def _link_loader_files(profile: Path, game: Path) -> list[Path]:
    """Copy the profile's root files (winhttp.dll, doorstop_config.ini, ...) next to the game exe."""
    added = []
    for item in sorted(profile.iterdir()):
        if not item.is_file() or item.name == "shackpack-profile.json":
            continue
        target = game / item.name
        if target.exists():
            if target.read_bytes() != item.read_bytes():
                raise Fail(f"{target} already exists with different content; not overwriting it")
            continue
        shutil.copyfile(item, target)
        added.append(target)
    return added


def _stop_game(grace: float = 20.0) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        pids = _game_pids()
        if not pids:
            return
        for pid in pids:
            try:
                os.kill(pid, sig)
            except ProcessLookupError:
                pass
        deadline = time.time() + grace
        while time.time() < deadline and _game_pids():
            time.sleep(1)


# Left alone, the game stops at the Online / LAN choice and waits for input: every plugin has loaded
# and patched by then, but nothing that runs from the main menu onwards has. A boot helper that
# skips that screen (see [pack].boot_helpers) takes the test on to the main menu, where the
# level loaders register their content.
AT_LAUNCH = "all mods loaded; idle at the Online/LAN screen"
AT_MENU = "reached the main menu"
NO_MENU = "mods loaded, but the main menu never opened"
MENU_MARKERS = (b"week num:",                 # vanilla: the main menu asking for the weekly challenge moon
                b"Unlocking Main Menu")       # LethalLevelLoader, once custom content is processed


SAVE_SUBDIR = Path("pfx/drive_c/users/steamuser/AppData/LocalLow/ZeekerssRBLX/Lethal Company")
SAVE_BACKUPS = TEST_ROOT / "save-backups"


def _test_save_files(compat: Path, test_save: str) -> list[Path]:
    """The test's own save file and whatever mods keep under its name anywhere in the save folder.

    DawnLib writes DawnLib/Contract<save name> with the ship unlockables of that save. Left behind, it made the
    next run start with every unlockable already owned, so --furnish had nothing to buy.
    """
    base = compat / SAVE_SUBDIR
    return sorted(p for p in base.rglob(f"*{test_save}*") if p.is_file()) if base.is_dir() else []


def _snapshot_saves(compat: Path) -> Path | None:
    """Copy the game's save folder aside. Mods in the test profile write there too."""
    source = compat / SAVE_SUBDIR
    if not source.is_dir():
        return None
    SAVE_BACKUPS.mkdir(parents=True, exist_ok=True)
    snapshot = SAVE_BACKUPS / time.strftime("%Y%m%d-%H%M%S")
    shutil.copytree(source, snapshot, ignore=shutil.ignore_patterns("Player*.log"))
    for old in sorted(p for p in SAVE_BACKUPS.iterdir() if p.is_dir())[:-10]:
        shutil.rmtree(old)
    return snapshot


def _restore_saves(compat: Path, snapshot: Path | None, test_save: str | None = None) -> None:
    """Put back every file that was there before the test, and remove the test's own save file."""
    if snapshot is None:
        return
    target_dir = compat / SAVE_SUBDIR
    restored = []
    for path in sorted(snapshot.rglob("*")):
        if path.is_file():
            rel = path.relative_to(snapshot)
            target = target_dir / rel
            if not target.is_file() or target.read_bytes() != path.read_bytes():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                restored.append(rel.as_posix())
    removed = []
    if test_save:
        for path in _test_save_files(compat, test_save):
            rel = path.relative_to(target_dir)
            if not (snapshot / rel).exists():
                path.unlink()
                removed.append(rel.as_posix())
    notes = []
    if restored:
        notes.append(f"{len(restored)} file(s) put back as they were ({', '.join(restored[:4])}{', ...' if len(restored) > 4 else ''})")
    if removed:
        notes.append(f"test save removed ({', '.join(removed)})")
    print("Save folder: " + ("; ".join(notes) if notes else "unchanged") + f". Backup: {snapshot}")


RUN_STATE = TEST_ROOT / "run-state.json"


def _tidy_after_interrupted_run(restore_saves: bool = False, quiet: bool = False) -> bool:
    """Undo what a test run left behind if it was cut off (session closed, tool killed).

    Loader files are removed from the game folder and the test's save file is deleted. The save
    folder is only rolled back when asked: someone may have played since the run was cut off.
    """
    game, compat = _game_dirs()
    state = {}
    if RUN_STATE.is_file():
        try:
            state = json.loads(RUN_STATE.read_text(encoding="utf-8"))
        except ValueError:
            state = {}
    leftovers = [Path(p) for p in state.get("added", []) if Path(p).is_file()]
    for item in sorted(BOOT_PROFILE.iterdir()) if BOOT_PROFILE.is_dir() else []:   # no state file: match by content
        target = game / item.name
        if (item.is_file() and item.name != "shackpack-profile.json" and target.is_file()
                and target not in leftovers and target.read_bytes() == item.read_bytes()):
            leftovers.append(target)
    if (game / BUNDLE_CACHE_STASH).is_dir():
        if _game_pids():
            raise Fail("the game is still running; close it first (or: shackpack.py cleanup --stop-game)")
        _restore_bundle_cache(game)
    interrupted = bool(leftovers) or bool(_test_save_files(compat, SMOKE_SAVE))
    if not interrupted and not restore_saves:
        RUN_STATE.unlink(missing_ok=True)
        if not quiet:
            print("Nothing to tidy: no loader files in the game folder, no test save.")
        return False
    if _game_pids():
        raise Fail("the game is still running; close it first (or: shackpack.py cleanup --stop-game)")
    for path in leftovers:
        path.unlink(missing_ok=True)
    if leftovers:
        print(f"Removed loader files left in the game folder: {', '.join(p.name for p in leftovers)}")
    backups = sorted(p for p in SAVE_BACKUPS.iterdir() if p.is_dir()) if SAVE_BACKUPS.is_dir() else []
    snapshot = Path(state["snapshot"]) if state.get("snapshot") and Path(state["snapshot"]).is_dir() else (
        backups[-1] if backups else None)
    if restore_saves:
        _restore_saves(compat, snapshot, SMOKE_SAVE)
    else:
        for path in _test_save_files(compat, SMOKE_SAVE):
            path.unlink()
            print(f"Removed the test save {path.relative_to(compat / SAVE_SUBDIR).as_posix()}")
        if snapshot is not None:
            differ = [f.relative_to(snapshot).as_posix() for f in sorted(snapshot.rglob("*")) if f.is_file()
                      and SMOKE_SAVE not in f.name     # the test's own files are meant to be gone
                      and (not (compat / SAVE_SUBDIR / f.relative_to(snapshot)).is_file()
                           or (compat / SAVE_SUBDIR / f.relative_to(snapshot)).read_bytes() != f.read_bytes())]
            if differ:
                print(f"Save folder NOT rolled back: {len(differ)} file(s) differ from the backup taken before the "
                      f"run ({', '.join(differ[:4])}). If nobody has played since, run:\n"
                      "  python3 tools/shackpack.py cleanup --restore-saves")
    RUN_STATE.unlink(missing_ok=True)
    return True


def cmd_cleanup(args) -> int:
    if args.stop_game:
        _stop_game()
    _tidy_after_interrupted_run(args.restore_saves)
    return 0


# The Faster Load AssetBundles patcher keeps a copy of every mod bundle it has converted to a format Unity reads
# from disk, in the game folder. A player's first launch has none of it, and every LZMA bundle is then unpacked
# into memory. A cold-cache run sets the copies aside and puts them back afterwards.
BUNDLE_CACHE = Path("Cache") / "AssetBundles"
BUNDLE_CACHE_STASH = ".shackpack-bundle-cache"


def _bundle_cache(game: Path) -> tuple[int, int]:
    """(bundles, bytes) in the patcher's cache."""
    files = [p for p in (game / BUNDLE_CACHE).glob("*.assetbundle") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def _restore_bundle_cache(game: Path) -> bool:
    """Put back a cache set aside by a cold-cache run; what that run converted is dropped."""
    stash = game / BUNDLE_CACHE_STASH
    if not stash.is_dir():
        return False
    shutil.rmtree(game / BUNDLE_CACHE, ignore_errors=True)
    (game / BUNDLE_CACHE).parent.mkdir(exist_ok=True)
    stash.rename(game / BUNDLE_CACHE)
    count, size = _bundle_cache(game)
    print(f"Put the bundle cache back: {count} bundles, {size / 2**30:.1f} GB")
    return True


class GameRun:
    """Launch the game on the test profile; on exit close it and leave the machine as it was."""

    def __init__(self, keep_open: bool = False, test_save: str | None = None, cold_cache: bool = False):
        self.keep_open, self.test_save, self.cold_cache = keep_open, test_save, cold_cache
        self.log = BOOT_PROFILE / "BepInEx" / "LogOutput.log"
        self.added: list[Path] = []
        self.snapshot = None
        self.started = 0.0

    def __enter__(self):
        self.game, self.compat = _game_dirs()
        if _game_pids():
            raise Fail("Lethal Company is already running; close it first")
        _tidy_after_interrupted_run(quiet=True)
        if self.cold_cache:
            if self.keep_open:
                raise Fail("--first-launch cannot be combined with --keep-open: the cache is put back when the game closes")
            if (self.game / BUNDLE_CACHE).is_dir():
                (self.game / BUNDLE_CACHE).rename(self.game / BUNDLE_CACHE_STASH)
            # BepInEx's own cache, and LethalLevelLoader's list of the scene bundles it has already read
            # (scenebundles.txt), which it skips at later launches. Both are rebuilt by the run.
            shutil.rmtree(BOOT_PROFILE / "BepInEx" / "cache", ignore_errors=True)
            print("First launch: bundle cache set aside and the profile's BepInEx/cache emptied, as on a player's first start")
        count, size = _bundle_cache(self.game)
        print(f"Bundle cache before the run: {count} bundles, {size / 2**30:.1f} GB")
        preloader = BOOT_PROFILE / "BepInEx" / "core" / "BepInEx.Preloader.dll"
        if not preloader.is_file():
            raise Fail(f"no BepInEx preloader at {preloader}; run install first")
        if _ensure_dll_override(self.compat):
            print("Added the winhttp override to the Proton prefix "
                  f"(backup: {self.compat / 'pfx' / 'user.reg.shackpack.bak'})")
        if self.test_save:
            stale = _test_save_files(self.compat, self.test_save)
            for path in stale:
                path.unlink()
            if stale:
                print("Removed what an earlier run left under the test save's name: "
                      + ", ".join(p.relative_to(self.compat / SAVE_SUBDIR).as_posix() for p in stale))
        self.snapshot = _snapshot_saves(self.compat)
        self.added = _link_loader_files(BOOT_PROFILE, self.game)
        print(f"Loader files placed in the game folder: {', '.join(p.name for p in self.added) or 'already present'}")
        RUN_STATE.write_text(json.dumps({"added": [str(p) for p in self.added], "test_save": self.test_save,
                                         "snapshot": str(self.snapshot) if self.snapshot else None}), encoding="utf-8")

        version_file = BOOT_PROFILE / ".doorstop_version"
        major = int(version_file.read_text().strip().split(".")[0]) if version_file.is_file() else 3
        target = "Z:" + str(preloader.resolve())
        if major > 3:
            doorstop = ["--doorstop-enabled", "true", "--doorstop-target-assembly", target]
        else:
            doorstop = ["--doorstop-enable", "true", "--doorstop-target", target]
        self.log.unlink(missing_ok=True)
        command = [*_steam().launch, "-applaunch", STEAM_APP_ID, *doorstop]
        print("Launching: " + " ".join(command))
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        self.started = time.time()
        return self

    def elapsed(self) -> float:
        return time.time() - self.started

    def __exit__(self, *exc) -> None:
        if self.keep_open:
            print("Game left running; loader files and the save folder are left as they are.")
            return
        _stop_game()
        for path in self.added:
            path.unlink(missing_ok=True)
        _restore_saves(self.compat, self.snapshot, self.test_save)
        count, size = _bundle_cache(self.game)
        print(f"Bundle cache after the run: {count} bundles, {size / 2**30:.1f} GB")
        if self.cold_cache:
            _restore_bundle_cache(self.game)
        RUN_STATE.unlink(missing_ok=True)


def _remove_smoke_plugin() -> None:
    shutil.rmtree(BOOT_PROFILE / "BepInEx" / "plugins" / SMOKE_FOLDER, ignore_errors=True)


def _print_boot_memory(peak, at_menu, gone) -> None:
    """The most memory the game held while it started, and what it held once the menu had settled. Each is
    (seconds since launch, reading)."""
    if peak is None:
        return

    def show(sample) -> str:
        t, r = sample
        return (f"{r['ram']:.1f} GB" + (f" + {r['swap']:.1f} GB in swap" if r["swap"] >= 0.05 else "")
                + (f", video {r['video']:.1f} GB" if r["video"] is not None else "") + f" (at {t:.0f}s)")

    print("Memory, read from outside the game:")
    print(f"  most it held while starting:  {show(peak)}")
    if at_menu:
        print(f"  at the main menu, settled:    {show(at_menu)}")
    if gone:
        print(f"  last reading before it went:  {show(gone)}")


def cmd_boot_test(args) -> int:
    if not args.no_install:
        install_profile(_boot_packages(args), BOOT_PROFILE, args.fresh_config)
    _remove_smoke_plugin()
    helpers = [h for h in _helper_ids(load_modlist()[0]) if (BOOT_PROFILE / "BepInEx" / "plugins" / h).is_dir()]
    expect_menu = bool(helpers)

    done_at = None            # when the chainloader finished
    menu_at = None            # when the main menu opened
    outcome = "timed out"
    peak = at_menu = last = None    # memory readings: (seconds since launch, reading)
    printed = 0.0
    with GameRun(args.keep_open, cold_cache=args.cold_cache) as run:
        log, started = run.log, run.started
        last_size, last_change = -1, started
        conversion = _ConversionWatch()
        while time.time() - started < args.timeout + conversion.seconds():
            time.sleep(2)
            now = time.time()
            reading = _game_memory()
            if reading:
                last = (now - started, reading)
                if peak is None or reading["ram"] + reading["swap"] > peak[1]["ram"] + peak[1]["swap"]:
                    peak = last
                if args.memory_every and now - printed >= args.memory_every:
                    printed = now
                    print(f"  {now - started:4.0f}s  game {reading['ram']:5.1f} GB"
                          + (f" + {reading['swap']:.1f} in swap" if reading["swap"] >= 0.05 else "")
                          + (f", machine has {reading['free']:.1f} left" if reading["free"] is not None else "")
                          + f", bundle cache {_bundle_cache(run.game)[0]}")
            if log.is_file():
                conversion.log_opened(now, started)
                size = log.stat().st_size
                if size != last_size:
                    last_size, last_change = size, now
                    data = log.read_bytes()
                    if done_at is None and b"Chainloader startup complete" in data:
                        done_at = now
                        print(f"  mods finished loading after {now - started:.0f}s")
                    if done_at and menu_at is None and any(marker in data for marker in MENU_MARKERS):
                        menu_at = now
                        print(f"  main menu opened after {now - started:.0f}s; waiting for it to settle")
            elif not conversion.busy(now) and now - conversion.waited_since(started) > args.start_timeout:
                outcome = "BepInEx never started"
                break
            if now - started > 30 and not _game_pids():
                outcome = "game exited by itself"
                break
            quiet = now - last_change >= args.settle
            if menu_at and now - menu_at >= args.menu_wait and quiet:
                outcome = AT_MENU
                at_menu = last
                break
            if done_at and not menu_at and quiet:
                if not expect_menu and now - done_at >= args.menu_wait:
                    outcome = AT_LAUNCH
                    break
                if expect_menu and now - done_at >= args.menu_timeout:
                    outcome = NO_MENU
                    break
        print(f"Boot outcome: {outcome} ({run.elapsed():.0f}s)")
    _print_boot_memory(peak, at_menu, last if outcome == "game exited by itself" else None)
    if not log.is_file():
        print("No BepInEx log was written: the loader did not start (DLL override or launch arguments).")
        return 1
    failed = scan_log(log, args.max)
    if outcome == AT_LAUNCH:
        print("Note: nothing from the main menu onwards was exercised (no boot helper installed).")
    return 1 if failed or outcome not in (AT_MENU, AT_LAUNCH) else 0


# --------------------------------------------------------------------------- in-game smoke test

SMOKE_SRC = ROOT / "src" / "ShackSmoke"
SMOKE_DLL = SMOKE_SRC / "bin" / "Release" / "netstandard2.1" / "TheShackDev.ShackSmoke.dll"
SMOKE_FOLDER = "TheShackDev-ShackSmoke"
SMOKE_SAVE = "ShackSmokeSave"
SMOKE_PHOTOS = BOOT_PROFILE / "BepInEx" / "ShackSmoke.photos"
SMOKE_STEP_RE = re.compile(rb"\[Message:\s*ShackSmoke\] ((?:STEP|RESULT) [^\r\n]*)")


def _dotnet() -> str:
    for cand in (shutil.which("dotnet"), str(Path.home() / ".dotnet" / "dotnet")):
        if cand and Path(cand).is_file():
            return cand
    raise Fail("the .NET SDK is needed to build src/ShackSmoke. Install it under your home folder with:\n"
               "  curl -sSL https://dot.net/v1/dotnet-install.sh | bash -s -- --channel 10.0 --install-dir ~/.dotnet")


def _build_smoke(force: bool = False) -> Path:
    sources = [p for p in SMOKE_SRC.glob("*") if p.suffix in (".cs", ".csproj")]
    if not sources:
        raise Fail(f"{SMOKE_SRC} has no sources")
    newest = max(p.stat().st_mtime for p in sources)
    if force or not SMOKE_DLL.is_file() or SMOKE_DLL.stat().st_mtime < newest:
        print("Building the ShackSmoke test plugin...")
        env = {**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"}
        done = subprocess.run([_dotnet(), "build", str(SMOKE_SRC), "-c", "Release", "-v", "quiet"],
                              capture_output=True, text=True, env=env)
        if done.returncode != 0 or not SMOKE_DLL.is_file():
            raise Fail("building ShackSmoke failed:\n" + (done.stdout + done.stderr)[-3000:])
    return SMOKE_DLL


def _arm_smoke(args) -> None:
    """Put the test plugin and its instructions into the test profile."""
    dll = _build_smoke()
    folder = BOOT_PROFILE / "BepInEx" / "plugins" / SMOKE_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(dll, folder / dll.name)
    settings = {
        "Run": {"Enabled": "true", "Online": "true" if args.online else "false", "Moons": ", ".join(args.moons),
                "SkipMoons": ", ".join(args.skip_moons),
                "SaveFile": SMOKE_SAVE, "EnterFacility": "false" if args.no_facility else "true",
                "SpawnEnemies": "none" if args.enemies is None else ", ".join(args.enemies) or "all",
                "EnemiesTogether": "true" if args.together else "false",
                "SkipEnemies": ", ".join(load_sweep_skip()),
                "Photos": "true" if args.photos else "false",
                "Furnish": "true" if args.furnish else "false",
                "AllEntrances": "true" if args.all_entrances else "false",
                "MemoryReport": "true" if args.memory_report else "false",
                "QuitWhenDone": "true"},
        "Timing": {"SurfaceSeconds": str(args.surface), "LandTimeout": str(args.land_timeout)},
    }
    lines = []
    for section, values in settings.items():
        lines += [f"[{section}]", ""] + [f"{key} = {value}" for key, value in values.items()] + [""]
    config = BOOT_PROFILE / "BepInEx" / "config" / "TheShackDev.ShackSmoke.cfg"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("\n".join(lines), encoding="utf-8")
    (BOOT_PROFILE / "BepInEx" / "ShackSmoke.report.json").unlink(missing_ok=True)
    shutil.rmtree(SMOKE_PHOTOS, ignore_errors=True)


def _collect_photos(name: str) -> None:
    """Move the pictures the test plugin took into dist/photos/<name>, where they are easy to open."""
    shots = sorted(SMOKE_PHOTOS.glob("*.png")) if SMOKE_PHOTOS.is_dir() else []
    if not shots:
        print("Pictures: none were taken")
        return
    target = DIST / "photos" / re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    for shot in shots:
        shutil.move(str(shot), target / shot.name)
    print(f"Pictures: {len(shots)} in {target.relative_to(ROOT)}")


def _print_smoke_report(report: dict) -> None:
    passed, known = judge_smoke(report)
    if passed and known:
        verdict = f"PASSED, with {len(known)} accepted fault(s): {', '.join(known)}"
    else:
        verdict = report.get("status", "?").upper() + (f" - {report['failure']}" if report.get("failure") else "")
    print(f"\nSmoke test: {verdict}"
          f"  ({report.get('gameVersion', '?')}, {report.get('totalSeconds', 0):.0f}s in game, "
          f"{report.get('totalErrors', 0)} error line(s) logged)")
    for step in report.get("steps", []):
        mark = {"ok": "ok  ", "failed": "FAIL", "running": "....",}.get(step["status"], "?   ")
        if step["status"] == "failed" and step["name"] in known:
            mark = "acc."      # failed in a way that pack/accepted-faults.txt lists; does not fail the run
        errors = f"  [{step['errors']} error(s)]" if step.get("errors") else ""
        print(f"  {mark} {step['name']:<34} {step['seconds']:>6.1f}s  {step.get('detail', '')}{errors}")
        for line in step.get("firstErrors", [])[:3]:
            print(f"         ! {line[:200]}")
    census = report.get("census") or {}
    if census.get("levels"):
        print(f"Content registered: {census['levels']} levels ({census['moonsInCatalogue']} in the moon catalogue), "
              f"{census['enemyTypes']} enemy types, {census['items']} items ({census['scrapItems']} scrap), "
              f"{census['buyableItems']} store items, {census['buyableVehicles']} vehicles, "
              f"{census['unlockables']} ship unlockables, {census.get('inventorySlots', '?')} inventory slots, "
              f"{census.get('terminalKeywords', '?')} terminal words, {census.get('shipObjects', '?')} placeable ship objects")
        if census.get("pluginsWithoutInstance"):
            print("  ! Plugins that BepInEx lists but that were never started (a mod that walks the plugin list may stop "
                  "at one): " + ", ".join(census["pluginsWithoutInstance"]))
        if census.get("prefabsWithoutNetworkId"):
            print("  ! Network prefabs without an id. They share one slot, so other players are shown the one that "
                  "holds it whenever the host spawns one of the rest: " + "; ".join(census["prefabsWithoutNetworkId"]))
        if census.get("prefabsWithNestedNetworkObjects"):
            print("  ! Network prefabs with another networked object inside. Only the outer one is sent to the other "
                  "players when it is spawned: " + "; ".join(census["prefabsWithNestedNetworkObjects"]))
    landings = [l for l in report.get("landings", []) if l.get("landed")]
    if landings:
        print("What mods spawned for each landing (besides scrap and enemies), and what was still there after take-off:")
        for landing in landings:
            print(f"  {landing['moon']}: {', '.join(landing.get('arrived', [])) or 'nothing'}")
            if landing.get("objectsBefore") and landing.get("backInOrbit"):
                print(f"      networked objects in orbit: {landing['objectsBefore']} before, {landing.get('objectsAfter', 0)} after")
            if landing.get("itemsArrivedInShip"):
                print(f"    ! items that appeared inside the ship: {', '.join(landing['itemsArrivedInShip'])}")
            if landing.get("reachIntoShip"):
                print(f"    ! with a solid part inside the ship's bounds: {', '.join(landing['reachIntoShip'])}")
            if landing.get("nearestToShip"):
                print(f"      nearest to the ship: {landing['nearestToShip']}")
            if landing.get("leftBehind"):
                solid = any("(no shape)" not in name and "(item, kept in the ship)" not in name for name in landing["leftBehind"])
                print(f"    {'!' if solid else ' '} still there in orbit: {', '.join(landing['leftBehind'])}")
        dark = [l for l in landings if l.get("poweredLightsGone") or (l.get("poweredLightsOff") and l.get("powerOn", True))]
        if dark:
            print("Facility lights, five seconds after landing (the game switches them on by walking its list and stops "
                  "at an entry that no longer exists):")
            for l in dark:
                print(f"  ! {l['moon']} ({l.get('interior', '?')}): {l.get('poweredLights', 0)} on the game's list, "
                      f"{l.get('poweredLightsGone', 0)} of them gone, {l.get('poweredLightsOff', 0)} never switched on"
                      + ("" if l.get("powerOn", True) else " (the power was off)"))
        lit = [l for l in landings if l.get("poweredLights")]
        if lit and not dark:
            print(f"Facility lights: on all {len(lit)} landing(s) with powered lights every one on the game's list was "
                  "there and switched on.")
        counted = [l for l in landings if l.get("usedAfterMb")]
        if counted:
            print("Unity's own count of its memory, in orbit (GB): what its objects use before the lever is pulled and after "
                  "take-off, what it holds reserved, and the scripts' heap. Only 'used' that keeps growing is a leak:")
            for l in counted:
                print(f"  {l['moon']:<22} used {l.get('usedBeforeMb', 0) / 1024:5.2f} -> {l['usedAfterMb'] / 1024:5.2f}   "
                      f"reserved {l.get('reservedAfterMb', 0) / 1024:5.2f}   scripts {l.get('scriptsAfterMb', 0) / 1024:5.2f}")
    allow, baseline = load_allowlist(), load_baseline()
    unlockables = report.get("unlockables", [])
    if unlockables:
        broken = [u for u in unlockables if not u["bought"] or u.get("failure")]
        noisy = [(u, kept) for u in unlockables if (kept := [t for t in u.get("newErrors", [])
                                                             if not _enemy_error_is_known(t, allow, baseline)])]
        kinds = collections.Counter(u["kind"] for u in unlockables)
        print(f"Ship unlockables bought one by one: {len(unlockables)} ({', '.join(f'{n} {k}s' for k, n in kinds.most_common())}); "
              f"could not be bought: {len(broken)}; logged a new kind of error: {len(noisy)}")
        for item in broken[:40]:
            print(f"  ! {item['name']}: bought={item['bought']} {item.get('failure', '')[:200]}")
        for item, kept in noisy[:40]:
            print(f"  ! {item['name']} ({item['kind']}), {item['errors']} error line(s):")
            for text in kept[:3]:
                print(f"      {text[:300]}")
    enemies = report.get("enemies", [])
    if enemies:
        broken = [e for e in enemies if not e["spawned"] or e.get("failure")]
        noisy = [(e, kept) for e in enemies if (kept := [t for t in e.get("newErrors", [])
                                                         if not _enemy_error_is_known(t, allow, baseline)])]
        removal = collections.Counter(e.get("removal") or "not removed" for e in enemies)
        print(f"Enemies tried one by one: {len(enemies)} ({', '.join(f'{n} {k}' for k, n in removal.most_common())}); "
              f"could not be spawned or removed: {len(broken)}; logged a new kind of error: {len(noisy)}")
        for enemy in broken[:40]:
            print(f"  ! {enemy['name']}: spawned={enemy['spawned']} {enemy.get('failure', '')[:200]}")
        for enemy, kept in noisy[:40]:
            print(f"  ! {enemy['name']} ({enemy.get('removal') or 'not removed'}), {enemy['errors']} error line(s):")
            for text in kept[:3]:
                print(f"      {text[:300]}")
        left_out = report.get("enemiesLeftOut", [])
        if left_out:
            why = load_sweep_skip()
            print("  Left out of the sweep on purpose (pack/sweep-skip.txt): "
                  + "; ".join(f"{name} - {why.get(name, 'no reason on file')}" for name in left_out))
        extras = sorted({name for e in enemies for name in e.get("alsoAppeared", [])})
        if extras:
            print(f"  Also turned up during the sweep: {', '.join(extras)}")
        eyeless = [(e["name"], fault) for e in enemies for fault in e.get("threatFaults", [])]
        if eyeless:
            print("  Enemies that give a Giant Sapsucker nothing to look at (it throws on every frame while one is in "
                  "its reach):")
            for name, fault in eyeless:
                print(f"    {name}: {fault}")
        for enemy in enemies:
            if enemy.get("eyelessInReach"):
                print(f"  In reach of the {enemy['name']} while it was tried: {', '.join(enemy['eyelessInReach'])}")


def _enemy_error_is_known(text: str, allow: list[re.Pattern], baseline: set[str]) -> bool:
    """An error from the smoke report ("[source] message | frame < frame") that the log scan would leave out too."""
    m = re.match(r"\[(.*?)\] (.*)$", text, re.S)
    source, rest = (m[1], m[2]) if m else ("", text)
    message, _, frames = rest.partition(" | ")
    stack = frames.replace(" < ", "\n")
    # Unity puts a "Stack trace:" line between the two and BepInEx's own log lines do not; entries are written for either.
    as_logged = (message + "\n" + stack, message + "\nStack trace:\n" + stack)
    return (any(rx.search(text) for rx in allow for text in as_logged)
            or _log_key("Error", source.strip(), message) in baseline)


def cmd_smoke_test(args) -> int:
    args.no_helpers = True        # ShackSmoke gets past the launch screen itself
    if not args.no_install:
        install_profile(_boot_packages(args), BOOT_PROFILE, args.fresh_config)
    else:
        # A boot test before may have left its helpers in the profile. SkipLaunchMode picks Online at the
        # launch screen, and the smoke test then rightly refuses to host.
        for hid in _helper_ids(load_modlist()[0]):
            for route in ("plugins", "patchers"):
                folder = BOOT_PROFILE / "BepInEx" / route / hid
                if folder.is_dir():
                    shutil.rmtree(folder)
                    print(f"Took the boot helper {hid} out of the test profile")
    _arm_smoke(args)
    report_path = BOOT_PROFILE / "BepInEx" / "ShackSmoke.report.json"
    print(f"Plan: moons [{', '.join(args.moons)}]"
          + (", every ship unlockable bought" if args.furnish else "")
          + ("" if args.enemies is None else ", every enemy type spawned once" if not args.enemies
             else f", enemies spawned{' together' if args.together else ''}: {', '.join(args.enemies)}")
          + (", online (private Steam lobby)" if args.online else ", LAN mode on this machine only"))

    outcome = "timed out"
    seen = 0
    memory: list[tuple[str, dict]] = []     # (step, reading) as each step ended
    last_memory, memory_at = None, 0.0
    finished_at = None        # when the plugin logged its RESULT line; it tells the game to quit right after
    hung_on_quit = False
    with GameRun(test_save=SMOKE_SAVE) as run:
        log = run.log
        conversion = _ConversionWatch()
        while run.elapsed() < args.timeout + conversion.seconds():
            time.sleep(2)
            if log.is_file():
                conversion.log_opened(run.elapsed(), 0.0)   # this loop counts in seconds since launch
                steps = SMOKE_STEP_RE.findall(log.read_bytes())
                for line in steps[seen:]:
                    text = line.decode("utf-8", "replace").strip()
                    if not text.endswith(" BEGIN"):
                        print(f"  {run.elapsed():>5.0f}s  {text[:200]}")
                        ended = re.match(r"STEP (.+?) (?:OK|FAILED)\b", text)
                        reading = _game_memory() if ended else None
                        if reading:
                            memory.append((ended[1], reading))
                            last_memory, memory_at = reading, run.elapsed()
                    if text.startswith("RESULT ") and finished_at is None:
                        finished_at = run.elapsed()
                seen = len(steps)
            elif (not conversion.busy(run.elapsed())
                  and run.elapsed() - conversion.waited_since(0.0) > args.start_timeout):
                outcome = "BepInEx never started"
                break
            if run.elapsed() - memory_at >= 10:     # between steps too: the last reading before a crash is the one that counts
                last_memory, memory_at = _game_memory() or last_memory, run.elapsed()
            if run.elapsed() > 30 and not _game_pids():
                outcome = "game closed"
                break
            if finished_at is not None and run.elapsed() - finished_at > args.quit_wait:
                # Seen with pack 0.5.0 under Proton: Unity finishes shutting down and the process stays.
                outcome = f"the test finished, but the game was still running {args.quit_wait}s after it was told to quit"
                hung_on_quit = True
                break
        print(f"Run ended: {outcome} ({run.elapsed():.0f}s)")
    try:
        _remove_smoke_plugin()
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print("No smoke report was written: the test plugin never started.")
        report = {"status": "failed"}
    _print_smoke_report(report)
    _print_memory(memory, last_memory, report.get("status") == "running")
    if args.photos:
        _collect_photos(args.photos)
    if report.get("status") == "running":
        print("The game stopped or was stopped in the middle of the step marked '....'.")
    if hung_on_quit:
        print(f"  ! The game did not close by itself: {args.quit_wait}s after the test told it to quit, its process was "
              "still there, and the tool closed it. This does not fail the run. A player would see the same thing as "
              "a game that Steam still shows as running after they quit.")
    if args.save_baseline and log.is_file():
        print(f"Baseline: {save_baseline(log)} new message(s) added to {BASELINE.relative_to(ROOT)}")
    failed = scan_log(log, args.max) if log.is_file() else True
    return 0 if judge_smoke(report)[0] and not failed else 1


# --------------------------------------------------------------------------- cli

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="shackpack", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def selection(p):
        p.add_argument("--all-layers", action="store_true", help="treat every layer as enabled (validation/trials)")
        p.add_argument("--with-test", nargs="+", default=[], metavar="ID",
                       help="also include these test-tier mods, or 'all'")
        p.add_argument("--layers", nargs="+", metavar="LAYER",
                       help="use exactly these layers instead of the enabled ones, or 'none' (trials, bisecting)")
        p.add_argument("--add", nargs="+", default=[], metavar="ID",
                       help="also include these mods, whatever their layer or tier (they need not be in modlist.toml)")
        p.add_argument("--without", nargs="+", default=[], metavar="ID",
                       help="leave these mods out (a dependency of another mod still comes back)")
        p.add_argument("--update", nargs="+", default=[], metavar="ID",
                       help="move these packages (or 'all') to their latest version instead of the locked one")

    sub.add_parser("index", help="download and cache the Thunderstore package index").set_defaults(fn=cmd_index)

    p = sub.add_parser("resolve", help="pick versions, close over dependencies, write lock + MODLIST.md")
    selection(p)
    p.add_argument("--check", action="store_true", help="fail if the lock file is out of date (CI)")
    p.add_argument("--dry-run", action="store_true", help="report only; write nothing")
    p.set_defaults(fn=cmd_resolve)

    p = sub.add_parser("export", help="write an r2modman profile file (.r2z) to dist/")
    selection(p)
    p.add_argument("--profile-name", help="profile name shown in r2modman")
    p.set_defaults(fn=cmd_export)

    p = sub.add_parser("build", help="write the Thunderstore modpack zip to dist/")
    selection(p)
    p.set_defaults(fn=cmd_build)

    sub.add_parser("diff", help="list locked packages that changed upstream").set_defaults(fn=cmd_diff)

    p = sub.add_parser("search", help="search the cached index by regex (name or description)")
    p.add_argument("pattern")
    p.add_argument("--cat", help="only this Thunderstore category")
    p.add_argument("--since", help="only packages updated on/after YYYY-MM-DD")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--deprecated", action="store_true", help="include deprecated packages")
    p.set_defaults(fn=cmd_search)

    p = sub.add_parser("info", help="show details for one or more Team-Name ids")
    p.add_argument("ids", nargs="+")
    p.set_defaults(fn=cmd_info)

    p = sub.add_parser("install", help="build the local test profile from the lock, laid out as r2modman would")
    selection(p)
    p.add_argument("--fresh-config", action="store_true", help="discard configs written by earlier boots")
    p.add_argument("--no-helpers", action="store_true", help="leave out the [pack].boot_helpers mods")
    p.set_defaults(fn=cmd_install)

    p = sub.add_parser("boot-test", help="install, launch through Steam, wait for the main menu, close, scan the log")
    selection(p)
    p.add_argument("--fresh-config", action="store_true", help="discard configs written by earlier boots")
    p.add_argument("--no-install", action="store_true", help="reuse the test profile as it is")
    p.add_argument("--no-helpers", action="store_true", help="leave out the [pack].boot_helpers mods")
    p.add_argument("--keep-open", action="store_true", help="leave the game running afterwards")
    p.add_argument("--timeout", type=int, default=420, help="give up after this many seconds")
    p.add_argument("--start-timeout", type=int, default=150, help="seconds to wait for BepInEx to start logging")
    p.add_argument("--menu-wait", type=int, default=30,
                   help="seconds to keep watching once the main menu (or the Online/LAN screen) is up")
    p.add_argument("--menu-timeout", type=int, default=150,
                   help="seconds to wait for the main menu after mods finish loading")
    p.add_argument("--settle", type=int, default=15, help="seconds of log silence that count as settled")
    p.add_argument("--max", type=int, default=25, help="error groups to print")
    p.add_argument("--first-launch", dest="cold_cache", action="store_true",
                   help="start as a player's first launch: the bundle cache set aside (put back afterwards) and the "
                        "profile's BepInEx/cache emptied")
    p.add_argument("--memory-every", type=int, default=0, metavar="SECONDS",
                   help="print the game's memory this often while it starts")
    p.set_defaults(fn=cmd_boot_test)

    p = sub.add_parser("smoke-test", help="play a scripted test in the game: host, land on moons, go inside, take off")
    selection(p)
    p.add_argument("--moons", nargs="+", default=["Experimentation"], metavar="NAME",
                   help="moons to land on (parts of their names), or 'all' / 'none'")
    p.add_argument("--skip-moons", nargs="*", default=["Liquidation"], metavar="NAME",
                   help="moons left out of 'all' (default: Liquidation, an unfinished base-game moon with no scene)")
    p.add_argument("--enemies", nargs="*", metavar="NAME",
                   help="also spawn every enemy type once and record errors per enemy; with names (as the report "
                        "prints them), only those, in that order")
    p.add_argument("--together", action="store_true",
                   help="with --enemies NAME NAME: keep each one alive until the last has had its turn, so they meet")
    p.add_argument("--furnish", action="store_true",
                   help="before the first landing, buy every ship unlockable (furniture, upgrades, suits) and record errors per item")
    p.add_argument("--memory-report", action="store_true",
                   help="log what Unity holds by kind of object, and the biggest objects and bundles (menu, orbit, end)")
    p.add_argument("--photos", nargs="?", const="latest", metavar="NAME",
                   help="after every landing, save pictures of the ship and its surroundings to dist/photos/NAME")
    p.add_argument("--no-facility", action="store_true", help="do not walk through the main entrance")
    p.add_argument("--all-entrances", action="store_true",
                   help="also go in and out through every other entrance (fire exits, doors that mods add)")
    p.add_argument("--online", action="store_true", help="host a private Steam lobby instead of LAN mode")
    p.add_argument("--save-baseline", action="store_true",
                   help="record this run's warnings and errors as what the unmodded game prints (run it with no mods)")
    p.add_argument("--surface", type=int, default=20, help="seconds to stay landed on each moon")
    p.add_argument("--land-timeout", type=int, default=420, help="seconds to allow for one landing or take-off")
    p.add_argument("--fresh-config", action="store_true", help="discard configs written by earlier boots")
    p.add_argument("--no-install", action="store_true", help="reuse the test profile as it is")
    p.add_argument("--timeout", type=int, default=1500, help="give up on the whole run after this many seconds")
    p.add_argument("--quit-wait", type=int, default=60,
                   help="seconds to give the game to close by itself once the test has finished")
    p.add_argument("--start-timeout", type=int, default=150, help="seconds to wait for BepInEx to start logging")
    p.add_argument("--max", type=int, default=25, help="error groups to print")
    p.set_defaults(fn=cmd_smoke_test)

    p = sub.add_parser("cleanup", help="tidy up after a test run that was cut off (loader files, test save)")
    p.add_argument("--stop-game", action="store_true", help="close the game first if it is still running")
    p.add_argument("--restore-saves", action="store_true",
                   help="also roll the save folder back to the backup taken before the run")
    p.set_defaults(fn=cmd_cleanup)

    p = sub.add_parser("pull-config", help="copy tuned config files from a profile into pack/config")
    p.add_argument("files", nargs="*", help="file names or globs to start tracking; default: refresh tracked files")
    p.add_argument("--profile", help="r2modman profile name (default: [pack].profile)")
    p.add_argument("--boot", action="store_true", help="read from the local boot-test profile instead")
    p.set_defaults(fn=cmd_pull_config)

    p = sub.add_parser("scan-log", help="summarise errors in the profile's BepInEx/LogOutput.log")
    p.add_argument("--profile", help="r2modman profile name (default: [pack].profile)")
    p.add_argument("--file", help="path to a LogOutput.log (e.g. one sent by a friend)")
    p.add_argument("--boot", action="store_true", help="read the local boot-test profile's log")
    p.add_argument("--max", type=int, default=25, help="error groups to print")
    p.add_argument("--no-fail", action="store_true", help="always exit 0")
    p.set_defaults(fn=cmd_scan_log)

    args = parser.parse_args(argv)
    try:
        return args.fn(args)
    except Fail as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
