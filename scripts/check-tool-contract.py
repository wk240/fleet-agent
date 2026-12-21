"""Check Skill tool references against the pinned and optional live MCP contract."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/qiguanche-fleet"
SNAPSHOT = ROOT / "contracts/mcp-tool-contract.json"
TOOL_NAME = re.compile(
    r"\b(?:query|analyze|create|correct|revoke)_[a-z0-9_]+\b|\b(?:login|get_started)\b"
)


def load_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def documents_tool_names():
    paths = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
    text = "\n".join(path.read_text(encoding="utf-8") for path in paths)
    return set(TOOL_NAME.findall(text))


def contract_tools(document):
    tools = document.get("full", document.get("tools"))
    if not isinstance(tools, list):
        raise ValueError("MCP contract must contain a full or tools array.")

    indexed = {}
    for tool in tools:
        if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
            raise ValueError("Every MCP tool entry must include a name.")
        if tool["name"] in indexed:
            raise ValueError(f"Duplicate MCP tool name: {tool['name']}")
        indexed[tool["name"]] = tool
    return indexed


def compare_contract(live_path):
    snapshot = load_json(SNAPSHOT)
    snapshot_tools = contract_tools(snapshot)
    referenced = documents_tool_names()
    snapshot_names = set(snapshot_tools)

    missing_snapshot = referenced - snapshot_names
    unused_snapshot = snapshot_names - referenced
    errors = []
    if missing_snapshot:
        errors.append(
            "Skill tools missing from pinned contract: "
            + ", ".join(sorted(missing_snapshot))
        )
    if unused_snapshot:
        errors.append(
            "Pinned contract tools no longer referenced by Skill: "
            + ", ".join(sorted(unused_snapshot))
        )

    for name, tool in snapshot_tools.items():
        schema = tool.get("inputSchema")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            errors.append(f"Pinned tool has no object inputSchema: {name}")
        elif not isinstance(schema.get("properties", {}), dict):
            errors.append(f"Pinned tool inputSchema properties are invalid: {name}")

    if live_path is not None:
        live_tools = contract_tools(load_json(live_path))
        missing_live = referenced - set(live_tools)
        if missing_live:
            errors.append(
                "Skill tools missing from live MCP contract: "
                + ", ".join(sorted(missing_live))
            )
        for name in sorted(referenced & set(live_tools) & snapshot_names):
            for field in ("description", "inputSchema"):
                if live_tools[name].get(field) != snapshot_tools[name].get(field):
                    errors.append(
                        f"Tool {field} changed for {name}; refresh the pinned contract."
                    )

    return errors, len(referenced)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--contract",
        type=Path,
        help="also compare the pinned snapshot with an authoritative MCP contract JSON",
    )
    args = parser.parse_args()

    try:
        errors, count = compare_contract(args.contract)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        parser.exit(1, f"MCP contract check failed: {error}\n")

    if errors:
        parser.exit(1, "MCP contract check failed:\n- " + "\n- ".join(errors) + "\n")
    print(f"Checked {count} Skill tool references against the pinned MCP contract.")
    if args.contract is not None:
        print(f"Compared the snapshot with {args.contract}.")


if __name__ == "__main__":
    sys.exit(main())
