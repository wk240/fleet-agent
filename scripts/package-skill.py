"""Build the public Skill ZIP or synchronize the website distribution."""
import argparse
import io
import re
from pathlib import Path
from zipfile import ZipFile, ZipInfo

SOURCE = Path(__file__).resolve().parents[1] / "skills/qiguanche-fleet"
PUBLIC_PATH = Path("static/tools/ai-fleet/skills")
ZIP_NAME = Path("qiguanche-fleet.zip")
WORKBUDDY_FIELDS = """display_name: 企管车-车辆管理专家
display_name_en: Qiguanche Fleet Management Expert
description_zh: 通过企管车官方 MCP 查询车辆档案，排查保险、年检和保养到期，核验加油票据，分析车队费用和里程。使用企业数据前需完成企管车授权。
description_en: Use the official Qiguanche MCP to look up vehicle records, check insurance, inspection and maintenance deadlines, verify fuel receipts, and analyze fleet costs and mileage. Authorize your Qiguanche account before accessing company data.
author: 企管车
examples_zh:
  - 排查未来30天要办理的保险、年检和保养
  - 核对这张加油票据是不是已经登记过
  - 找出本月车队费用上涨的原因
examples_en:
  - Check which insurance renewals, inspections, and maintenance tasks are due in the next 30 days.
  - Check whether this fuel receipt is already recorded.
  - Find out why fleet costs rose this month.
"""


def workbuddy_skill(content):
    opening, frontmatter, body = content.decode("utf-8").split("---\n", 2)
    version = re.search(r"^  ai\.workbuddy\.version: (\S+)\s*$", frontmatter, re.MULTILINE)
    if not version:
        raise ValueError("SKILL.md is missing metadata.ai.workbuddy.version")
    return (
        f"{opening}---\n{frontmatter}version: {version[1]}\n"
        f"{WORKBUDDY_FIELDS}---\n{body}"
    ).encode("utf-8")


def distribution(workbuddy=False):
    sources = [SOURCE / "SKILL.md", *SOURCE.glob("references/*.md"), *SOURCE.glob("scripts/*.py")]
    files = {
        source.relative_to(SOURCE.parent): source.read_bytes()
        for source in sorted(sources)
    }
    if workbuddy:
        skill_path = SOURCE.relative_to(SOURCE.parent) / "SKILL.md"
        files[skill_path] = workbuddy_skill(files[skill_path])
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
    parser.add_argument("--workbuddy", action="store_true", help="include WorkBuddy marketplace fields in the ZIP")
    parser.add_argument("--check", action="store_true", help="verify existing files without writing")
    args = parser.parse_args()
    if args.workbuddy and args.zip is None:
        parser.error("--workbuddy requires --zip")
    expected = distribution(workbuddy=args.workbuddy)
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
