import tempfile
import unittest
import zipfile
from pathlib import Path
from devers.archive import extract_package, ExtractionCancelled


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "game.dvp"
        self.output = self.root / "output"

    def package(self, entries):
        with zipfile.ZipFile(self.archive, "w") as archive:
            for name, data in entries:
                archive.writestr(name, data)

    def test_extract_and_progress(self):
        self.package([("game/play.exe", b"x" * 2000000), ("readme.txt", b"ok")])
        values = []
        transferred = []
        extract_package(self.archive, self.output, values.append,
                        transferred=lambda done, total: transferred.append((done, total)))
        self.assertEqual(transferred[0], (0, 2000002))
        self.assertEqual(transferred[-1], (2000002, 2000002))
        self.assertEqual((self.output / "game/play.exe").stat().st_size, 2000000)
        self.assertEqual(values[0], 0)
        self.assertEqual(values[-1], 100)
        self.assertEqual(values, sorted(values))

    def test_reject_unsafe_paths(self):
        for name in ("../escape", "/absolute", "C:/escape", "folder/CON.txt", "a:stream", "a/../b", "a\\..\\b"):
            with self.subTest(name=name):
                self.package([(name, b"bad")])
                with self.assertRaises(ValueError):
                    extract_package(self.archive, self.output)
                self.assertFalse(any(self.output.iterdir()))

    def test_case_collision(self):
        self.package([("Game.exe", b"a"), ("game.exe", b"b")])
        with self.assertRaises(ValueError):
            extract_package(self.archive, self.output)

    def test_cancellation(self):
        self.package([("game.exe", b"data")])
        with self.assertRaises(ExtractionCancelled):
            extract_package(self.archive, self.output, cancelled=lambda: True)

    def test_nonempty_destination(self):
        self.package([("game.exe", b"data")])
        self.output.mkdir()
        (self.output / "keep").write_text("keep")
        with self.assertRaises(ValueError):
            extract_package(self.archive, self.output)
        self.assertEqual((self.output / "keep").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
