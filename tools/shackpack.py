#!/usr/bin/env python3
"""shackpack - build tooling for the Lethal Shack Pack.

Standard library only (Python 3.11+).

    python3 tools/shackpack.py index          # cache the Thunderstore package index
    python3 tools/shackpack.py resolve        # modlist.toml -> modlist.lock.json + docs/MODLIST.md
    python3 tools/shackpack.py export         # lock + config -> dist/*.r2z (r2modman "import from file")
    python3 tools/shackpack.py scan-log       # triage the profile's BepInEx/LogOutput.log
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
import re
import shutil
import struct
import sys
import tomllib
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "pack"
MODLIST = PACK / "modlist.toml"
LOCK = PACK / "modlist.lock.json"
CONFIG_DIR = PACK / "config"
ALLOWLIST = PACK / "log-allowlist.txt"
TS_README = PACK / "thunderstore" / "README.md"
MODLIST_MD = ROOT / "docs" / "MODLIST.md"
CACHE = ROOT / ".cache" / "index.json.gz"
DIST = ROOT / "dist"

COMMUNITY = "lethal-company"
INDEX_URL = f"https://thunderstore.io/c/{COMMUNITY}/api/v1/package-listing-index/"
R2_PROFILES = Path.home() / ".config" / "r2modmanPlus-local" / "LethalCompany" / "profiles"
KEEP_VERSIONS = 40           # versions of history kept per package in the cache
ZIP_DATE = (2026, 1, 1, 0, 0, 0)  # fixed timestamp so builds are reproducible

ID_RE = re.compile(r"^[A-Za-z0-9_]+-[A-Za-z0-9_]+$")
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


def select(mods, all_layers: bool, with_test: list[str]):
    """Mods that go into the pack: enabled layers, tier 'use', plus named test-tier mods."""
    known = {m["id"] for m in mods}
    unknown = set(with_test) - {"all"} - known
    if unknown:
        raise Fail(f"--with-test: not in modlist.toml: {', '.join(sorted(unknown))}")
    chosen = []
    for m in mods:
        if not (all_layers or m["layer_enabled"]):
            if m["id"] in with_test:
                print(f"note: {m['id']} is in layer '{m['layer']}', which is not enabled; skipped")
            continue
        if m["tier"] == "test" and not ("all" in with_test or m["id"] in with_test):
            continue
        chosen.append(m)
    return chosen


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
    selected = select(mods, args.all_layers, args.with_test)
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
    trial = args.all_layers or bool(args.with_test)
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


def _config_files() -> list[tuple[str, Path]]:
    if not CONFIG_DIR.is_dir():
        return []
    files = [p for p in sorted(CONFIG_DIR.rglob("*")) if p.is_file() and p.name != ".gitkeep"]
    return [(p.relative_to(CONFIG_DIR).as_posix(), p) for p in files]


def _packages_for(args) -> tuple[dict, list[dict], bool]:
    """(pack, [{id, version}], trial). From the lock, or a fresh resolve for a trial selection."""
    trial = args.all_layers or bool(args.with_test)
    if trial:
        pack, _, _, _, records, errors, _ = _run_resolve(args)
        if errors:
            raise Fail("cannot export: resolve reported errors")
        packages = [{"id": r["id"], "version": r["version"]} for r in records.values()]
    else:
        pack, _, _ = load_modlist()
        packages = load_lock()["packages"]
        if not packages:
            raise Fail("lock file is empty. Run: python3 tools/shackpack.py resolve")
    return pack, sorted(packages, key=lambda p: p["id"].lower()), trial


def cmd_export(args) -> int:
    pack, packages, trial = _packages_for(args)
    profile = args.profile_name or (pack["profile"] + (" (trial)" if trial else ""))
    lines = [f"profileName: {json.dumps(profile)}", "mods:"]
    for p in packages:
        major, minor, patch = vkey(p["version"])
        lines += [f"  - name: {json.dumps(p['id'])}", "    version:", f"      major: {major}",
                  f"      minor: {minor}", f"      patch: {patch}", "    enabled: true"]
    DIST.mkdir(exist_ok=True)
    out = DIST / f"{pack['name']}-{pack['version']}{'-trial' if trial else ''}.r2z"
    configs = _config_files()
    with zipfile.ZipFile(out, "w") as zf:
        _zip_add(zf, "export.r2x", ("\n".join(lines) + "\n").encode())
        for rel, path in configs:
            _zip_add(zf, f"config/{rel}", path.read_bytes())
    print(f"Wrote {out.relative_to(ROOT)}: profile \"{profile}\", {len(packages)} packages, "
          f"{len(configs)} config file(s).")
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
    configs = _config_files()
    with zipfile.ZipFile(out, "w") as zf:
        _zip_add(zf, "manifest.json", (json.dumps(manifest, indent=2) + "\n").encode())
        _zip_add(zf, "icon.png", icon.read_bytes())
        _zip_add(zf, "README.md", readme.encode())
        _zip_add(zf, "CHANGELOG.md", (ROOT / "CHANGELOG.md").read_bytes())
        for rel, path in configs:
            _zip_add(zf, f"config/{rel}", path.read_bytes())
    print(f"Wrote {out.relative_to(ROOT)}: {len(packages)} dependencies, {len(configs)} config file(s).")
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
    src = _profile_dir(args.profile) / "BepInEx" / "config"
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


LINE_RE = re.compile(r"^\[(Debug|Info|Message|Warning|Error|Fatal)\s*:\s*(.+?)\] (.*)$")
LOAD_FAIL_RE = re.compile(r"Skipping \[|Could not load \[|Error loading \[|missing dependenc|incompatible", re.I)
SIGNATURES = ["TypeLoadException", "MissingMethodException", "MissingFieldException",
              "ReflectionTypeLoadException", "HarmonyException", "Could not load file or assembly",
              "FileNotFoundException", "Failed to patch"]


def cmd_scan_log(args) -> int:
    path = Path(args.file) if args.file else _profile_dir(args.profile) / "BepInEx" / "LogOutput.log"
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
    allow = []
    if ALLOWLIST.exists():
        for raw in ALLOWLIST.read_text(encoding="utf-8").splitlines():
            if raw.strip() and not raw.lstrip().startswith("#"):
                allow.append(re.compile(raw.strip()))

    stamp = dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    loaded = [e for e in entries if e[1] == "BepInEx" and e[2].startswith("Loading [")]
    complete = any("Chainloader startup complete" in e[2] for e in entries)
    banner = next((e[2] for e in entries if e[2].startswith("BepInEx ")), "BepInEx version line not found")
    print(f"Log: {path}\n     written {stamp}, {len(entries)} entries")
    print(f"{banner}\nPlugins loaded: {len(loaded)} | chainloader finished: {'yes' if complete else 'NO'}")

    load_failures = [e for e in entries if e[1] == "BepInEx" and e[0] in ("Warning", "Error", "Fatal")
                     and LOAD_FAIL_RE.search(e[2])]
    if load_failures:
        print(f"\nPlugins skipped or failed to load ({len(load_failures)}):")
        for e in load_failures[: args.max]:
            print(f"  [{e[0]}] {e[2][:260]}")

    groups: dict[tuple, list] = {}
    allowed = 0
    for e in entries:
        if e[0] not in ("Error", "Fatal"):
            continue
        text = e[2] + "\n" + "\n".join(e[3])
        if any(rx.search(text) for rx in allow):
            allowed += 1
            continue
        key = (e[1], re.sub(r"\d+", "#", e[2])[:180])
        groups.setdefault(key, []).append(e)
    n_errors = sum(len(v) for v in groups.values())
    print(f"\nErrors: {n_errors} in {len(groups)} group(s)" + (f" (+{allowed} allowlisted)" if allowed else ""))
    for (source, _), items in sorted(groups.items(), key=lambda kv: -len(kv[1]))[: args.max]:
        first = items[0]
        print(f"  x{len(items):<4} [{source}] {first[2][:240]}")
        for extra in [ln.strip() for ln in first[3] if ln.strip()][:3]:
            print(f"          {extra[:200]}")
    if len(groups) > args.max:
        print(f"  ... {len(groups) - args.max} more group(s); raise --max to see them")

    blob_counts = collections.Counter()
    for e in entries:
        if e[0] in ("Error", "Fatal", "Warning"):
            text = e[2] + " " + " ".join(e[3][:4])
            for sig in SIGNATURES:
                if sig in text:
                    blob_counts[sig] += 1
    if blob_counts:
        print("\nBreakage signatures: " + ", ".join(f"{k} x{v}" for k, v in blob_counts.most_common()))

    warn = collections.Counter(e[1] for e in entries if e[0] == "Warning")
    print(f"\nWarnings: {sum(warn.values())}" + (" (top sources: " + ", ".join(
        f"{s} x{n}" for s, n in warn.most_common(6)) + ")" if warn else ""))
    failed = n_errors > 0 or bool(load_failures) or not complete
    print("\nRESULT: " + ("problems found" if failed else "clean boot"))
    return 1 if failed and not args.no_fail else 0


# --------------------------------------------------------------------------- cli

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="shackpack", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def selection(p):
        p.add_argument("--all-layers", action="store_true", help="treat every layer as enabled (validation/trials)")
        p.add_argument("--with-test", nargs="+", default=[], metavar="ID",
                       help="also include these test-tier mods, or 'all'")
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

    p = sub.add_parser("pull-config", help="copy tuned config files from the r2modman profile into pack/config")
    p.add_argument("files", nargs="*", help="file names or globs to start tracking; default: refresh tracked files")
    p.add_argument("--profile", help="r2modman profile name (default: [pack].profile)")
    p.set_defaults(fn=cmd_pull_config)

    p = sub.add_parser("scan-log", help="summarise errors in the profile's BepInEx/LogOutput.log")
    p.add_argument("--profile", help="r2modman profile name (default: [pack].profile)")
    p.add_argument("--file", help="path to a LogOutput.log (e.g. one sent by a friend)")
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
