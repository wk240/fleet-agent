"""Check or refresh the Skill's MCP tool contract snapshot."""
import argparse
import json
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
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
    if not isinstance(document, dict):
        raise ValueError("MCP contract must be a JSON object.")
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


def validate_schema(name, schema):
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise ValueError(f"Tool has no object inputSchema: {name}")
    if not isinstance(schema.get("properties", {}), dict):
        raise ValueError(f"Tool inputSchema properties are invalid: {name}")


def update_snapshot(contract_path):
    snapshot = load_json(SNAPSHOT)
    contract_path = contract_path.resolve()

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(contract_path.parent), *args],
            check=True, capture_output=True,
        ).stdout

    try:
        commit = git("rev-parse", "HEAD").decode("ascii").strip()
        prefix = git("rev-parse", "--show-prefix").decode("utf-8").rstrip("\n")
        source_path = prefix + contract_path.name
        if source_path != snapshot["source_contract"]:
            raise ValueError(f"Expected source contract at {snapshot['source_contract']}.")
        committed = git("show", f"{commit}:{source_path}")
    except subprocess.CalledProcessError as error:
        raise ValueError("Provide the committed MCP contract from an AI Server Git checkout.") from error

    if contract_path.read_bytes() != committed:
        raise ValueError("The AI Server contract has uncommitted changes. Commit it before updating.")

    tools = contract_tools(json.loads(committed))
    referenced = documents_tool_names()
    missing = referenced - tools.keys()
    if missing:
        raise ValueError("Skill tools missing from live MCP contract: " + ", ".join(sorted(missing)))

    selected = []
    for name in sorted(referenced):
        tool = tools[name]
        validate_schema(name, tool.get("inputSchema"))
        if not isinstance(tool.get("description"), str):
            raise ValueError(f"Tool description is missing or invalid: {name}")
        selected.append({field: tool[field] for field in ("name", "description", "inputSchema")})

    updated = {
        "source_repository": snapshot["source_repository"],
        "source_commit": commit,
        "source_contract": source_path,
        "tools": selected,
    }
    content = json.dumps(updated, ensure_ascii=False, indent=2) + "\n"
    if SNAPSHOT.read_text(encoding="utf-8") != content:
        with NamedTemporaryFile(dir=SNAPSHOT.parent, delete=False) as output:
            temporary = Path(output.name)
        try:
            temporary.write_bytes(content.encode("utf-8"))
            temporary.chmod(SNAPSHOT.stat().st_mode & 0o777)
            temporary.replace(SNAPSHOT)
        finally:
            temporary.unlink(missing_ok=True)
    return len(selected)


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
        try:
            validate_schema(name, tool.get("inputSchema"))
        except ValueError as error:
            errors.append(str(error))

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
                        f"Tool {field} changed for {name}. Review the Skill, then run with --update."
                    )

    return errors, len(referenced)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--contract",
        type=Path,
        help="also compare the pinned snapshot with an authoritative MCP contract JSON",
    )
    parser.add_argument("--update", action="store_true", help="refresh the snapshot from --contract")
    args = parser.parse_args()
    if args.update and args.contract is None:
        parser.error("--update requires --contract")

    try:
        if args.update:
            count = update_snapshot(args.contract)
            print(f"Synchronized {count} Skill tools. Review the snapshot diff before committing.")
            return
        errors, count = compare_contract(args.contract)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"MCP contract check failed: {error}\n")

    if errors:
        parser.exit(1, "MCP contract check failed:\n- " + "\n- ".join(errors) + "\n")
    print(f"Checked {count} Skill tool references against the pinned MCP contract.")
    if args.contract is not None:
        print(f"Compared the snapshot with {args.contract}.")


if __name__ == "__main__":
    sys.exit(main())
