"""Additive DVP 2 metadata and local, explicitly linked Workmods profiles."""
import json
import os
from pathlib import Path
import re
import uuid

from .game_lock import bridge_dir, valid_id


def identity(manifest):
    if manifest.get("schema_version") != 2:
        return {}
    game = manifest.get("game_id")
    version = manifest.get("game_version")
    data = {"schema_version": 2}
    if valid_id(game):
        data["game_id"] = game
        flags = manifest.get("integrations")
        data["workmods"] = isinstance(flags, dict) and flags.get("workmods") is True
    if isinstance(version, str) and re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+_-]{0,63}", version):
        data["game_version"] = version
    return data


def assign_installations(manifests, config):
    """Preserve existing library keys and stats even for old or external games."""
    ids = config.setdefault("installation_ids", {})
    changed = False
    for key, meta in manifests.items():
        if key not in ids:
            ids[key] = uuid.uuid4().hex
            changed = True
        meta["installation_id"] = ids[key]
    return changed


def linked(meta, config):
    game = meta.get("game_id")
    return (valid_id(game) and meta.get("workmods") is True
            and config.get("workmods_links", {}).get(meta.get("installation_id")) == game)


def mods(meta, config):
    if not linked(meta, config):
        return None
    game = meta["game_id"]
    try:
        path = bridge_dir() / (game + ".json")
        with path.open("rb") as stream:
            value = json.loads(stream.read(65537))
        if (not isinstance(value, dict) or value.get("schema_version") != 1
                or value.get("game_id") != game or not isinstance(value.get("profile"), str)
                or type(value.get("enabled_count")) is not int
                or not 0 <= value["enabled_count"] <= 1000000
                or not isinstance(value.get("mods_root"), str)
                or not Path(value["mods_root"]).is_absolute()):
            return None
        return value
    except (OSError, ValueError, RecursionError):
        return None


def profiles(status):
    values = (status or {}).get("profiles")
    if not isinstance(values, list):
        return []
    return [v for v in values[:100] if isinstance(v, str) and v.isprintable()
            and 0 < len(v) <= 80 and not v.startswith("-")]


def public_fields(meta, config):
    result = {}
    if valid_id(meta.get("game_id")):
        result["catalog_game_id"] = meta["game_id"]
    if meta.get("game_version"):
        result["game_version"] = meta["game_version"]
    status = mods(meta, config)
    if status:
        result["mods"] = {"enabled_count": status["enabled_count"],
                          "profile": status["profile"][:80]}
    return result


def launch_env(meta, config):
    env = os.environ.copy()
    for key in ("DEVERS_GAME_ID", "DEVERS_MODS_ROOT"):
        env.pop(key, None)
    value = mods(meta, config)
    if value and Path(value["mods_root"]).is_dir():
        env.update(DEVERS_GAME_ID=meta["game_id"], DEVERS_MODS_ROOT=value["mods_root"])
    return env
