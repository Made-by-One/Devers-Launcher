import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from devers.catalog import PRODUCTS, rows
from devers.ecosystem import assign_installations, identity, launch_env, public_fields
from devers.game_lock import bridge_dir


class EcosystemTests(unittest.TestCase):
    def test_old_and_untrusted_packages(self):
        self.assertEqual(identity({"version": "1.0", "game_id": "mbo-demo"}), {})
        self.assertNotIn("game_id", identity({"schema_version": 2, "game_id": "../folder"}))
        self.assertFalse(identity({"schema_version": 2, "game_id": "demo",
                                   "integrations": {"workmods": "true"}})["workmods"])

    def test_multiple_copies_no_implicit_link(self):
        data = {"schema_version": 2, "game_id": "mbo-demo", "game_version": "0.1.0",
                "integrations": {"workmods": True}}
        library = {"demo.dvp": identity(data), "copy.dvp": identity(data)}
        config = {"favorites": ["demo.dvp"]}
        self.assertTrue(assign_installations(library, config))
        self.assertFalse(assign_installations(library, config))
        first, second = library.values()
        self.assertNotEqual(first["installation_id"], second["installation_id"])
        self.assertEqual(config["favorites"], ["demo.dvp"])
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, WORKMODS_CONFIG_DIR=tmp):
            bridge_dir().mkdir()
            path = bridge_dir() / "mbo-demo.json"
            path.write_text(json.dumps({**data, "schema_version": 1, "mods_root": tmp,
                                        "enabled_count": 1, "profile": "Demo"}))
            config["workmods_links"] = {first["installation_id"]: "mbo-demo"}
            public = public_fields(first, config)
            self.assertEqual(public["mods"]["enabled_count"], 1)
            self.assertNotIn(tmp, str(public))
            self.assertEqual(launch_env(first, config)["DEVERS_MODS_ROOT"], tmp)
            self.assertNotIn("mods", public_fields(second, config))
            path.write_text("{")
            self.assertNotIn("mods", public_fields(first, config))

    def test_catalog_link_validation(self):
        data = {"products": {x.lower(): {"repo": "Made-by-One/Devers-" + x,
                                          "version": "v1.4b"} for x in PRODUCTS}}
        self.assertEqual(len(rows(data, "ru")), 4)
        data["products"]["connect"]["version"] = "https://example.com"
        with self.assertRaises(ValueError):
            rows(data, "ru")
