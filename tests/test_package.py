import re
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

    def test_workbuddy_zip_adds_marketplace_fields_to_the_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "qiguanche-fleet.zip"
            command = [sys.executable, "-B", str(PACKAGER), "--zip", str(archive_path), "--workbuddy"]
            subprocess.run(command, check=True, capture_output=True, text=True)
            subprocess.run([*command, "--check"], check=True, capture_output=True, text=True)

            with ZipFile(archive_path) as archive:
                self.assertIsNone(archive.testzip())
                expected_names = {
                    path.relative_to(SOURCE.parent).as_posix()
                    for path in SOURCE.rglob("*")
                    if path.is_file()
                }
                self.assertCountEqual(archive.namelist(), expected_names)
                skill_name = "qiguanche-fleet/SKILL.md"
                for name in expected_names - {skill_name}:
                    self.assertEqual(archive.read(name), (SOURCE.parent / name).read_bytes())

                _, frontmatter, body = archive.read(skill_name).decode("utf-8").split("---\n", 2)
                _, source_frontmatter, source_body = (SOURCE / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
                self.assertEqual(body, source_body)
                version = re.search(r"^  ai\.workbuddy\.version: (\S+)$", source_frontmatter, re.MULTILINE)
                self.assertIsNotNone(version)
                self.assertIn(f"\nversion: {version[1]}\n", frontmatter)
                self.assertIn("\ndisplay_name: 企管车-车辆管理专家\n", frontmatter)
                for field in ("name", "description", "display_name_en", "description_zh", "description_en", "author"):
                    self.assertRegex(frontmatter, rf"(?m)^{field}: .+$")


if __name__ == "__main__":
    unittest.main()
