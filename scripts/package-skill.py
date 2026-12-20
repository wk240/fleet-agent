"""Build the public Skill ZIP or synchronize the website distribution."""
import argparse
import io
from pathlib import Path
from zipfile import ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parents[1] / "skills/qiguanche-fleet"
PUBLIC_PATH = Path("static/tools/ai-fleet/skills")
ZIP_NAME = Path("qiguanche-fleet.zip")


def distribution():
    sources = [SOURCE / "SKILL.md", *SOURCE.glob("references/*.md"), *SOURCE.glob("scripts/*.py")]
    files = {
        source.relative_to(SOURCE.parent): source.read_bytes()
        for source in sorted(sources)
    }
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for path, content in files.items():
            archive.writestr(ZipInfo(path.as_posix()), content)
    files[ZIP_NAME] = buffer.getvalue()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--zip", type=Path, help="write the standalone Skill ZIP")
    destination.add_argument("--website-web", type=Path, help="path to the website's web directory")
    parser.add_argument("--check", action="store_true", help="verify existing files without writing")
    args = parser.parse_args()
    expected = distribution()
    if args.zip is not None:
        targets = {args.zip: expected[ZIP_NAME]}
    else:
        target = args.website_web / PUBLIC_PATH
        targets = {target / relative: content for relative, content in expected.items()}

    for path, content in targets.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                parser.exit(1, f"Fleet Skill distribution differs: {path}\n")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)


if __name__ == "__main__":
    main()
