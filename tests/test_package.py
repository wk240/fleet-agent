import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills/qiguanche-fleet"
PACKAGER = ROOT / "scripts/package-skill.py"


class PackageStructureTests(unittest.TestCase):
    def test_skill_zip_contains_exactly_the_skill_source_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "qiguanche-fleet.zip"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(PACKAGER),
                    "--zip",
                    str(archive_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            with ZipFile(archive_path) as archive:
                self.assertIsNone(archive.testzip())
                names = archive.namelist()
                actual_names = set(names)
                expected_names = {
                    path.relative_to(SOURCE.parent).as_posix()
                    for path in SOURCE.rglob("*")
                    if path.is_file()
                }
                self.assertEqual(len(names), len(actual_names))
                self.assertEqual(actual_names, expected_names)
                self.assertTrue(all(name.startswith("qiguanche-fleet/") for name in actual_names))
                for name in expected_names:
                    self.assertEqual(archive.read(name), (SOURCE.parent / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
