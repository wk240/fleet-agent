import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts/check-tool-contract.py"
SNAPSHOT = ROOT / "contracts/mcp-tool-contract.json"


class ToolContractTests(unittest.TestCase):
    def run_checker(self, contract=None):
        command = [sys.executable, "-B", str(CHECKER)]
        if contract is not None:
            command.extend(["--contract", str(contract)])
        return subprocess.run(command, capture_output=True, text=True)

    def test_skill_tool_references_match_the_contract_snapshot(self):
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_live_contract_must_keep_every_referenced_tool(self):
        snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        live_contract = {
            "full": [
                {
                    "name": tool["name"],
                    "description": tool["description"],
                    "inputSchema": tool["inputSchema"],
                }
                for tool in snapshot["tools"][1:]
            ]
        }

        with tempfile.TemporaryDirectory() as directory:
            contract_path = Path(directory) / "mcp_contract.json"
            contract_path.write_text(json.dumps(live_contract), encoding="utf-8")
            result = self.run_checker(contract_path)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing from live MCP contract", result.stderr + result.stdout)

    def test_live_contract_must_keep_referenced_tools_and_schemas(self):
        snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
        live_contract = {
            "full": [
                {
                    "name": tool["name"],
                    "description": tool["description"],
                    "inputSchema": tool["inputSchema"],
                }
                for tool in snapshot["tools"]
            ]
        }
        expiry_tool = next(
            tool for tool in live_contract["full"] if tool["name"] == "analyze_expiry_warnings"
        )
        expiry_tool["inputSchema"]["properties"].pop("days_ahead")

        with tempfile.TemporaryDirectory() as directory:
            contract_path = Path(directory) / "mcp_contract.json"
            contract_path.write_text(json.dumps(live_contract), encoding="utf-8")
            result = self.run_checker(contract_path)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inputSchema changed", result.stderr + result.stdout)

    def test_update_uses_committed_schema_and_preserves_snapshot_on_error(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            agent = workspace / "fleet-agent"
            for path in (CHECKER, SNAPSHOT, ROOT / "skills"):
                target = agent / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                if path.is_dir():
                    shutil.copytree(path, target)
                else:
                    shutil.copyfile(path, target)

            snapshot_path = agent / SNAPSHOT.relative_to(ROOT)
            contract_path = workspace / "ai-server/src/mcp_contract.json"
            contract_path.parent.mkdir(parents=True)
            tools = json.loads(snapshot_path.read_text(encoding="utf-8"))["tools"]
            expiry_tool = next(tool for tool in tools if tool["name"] == "analyze_expiry_warnings")
            expiry_tool["inputSchema"]["properties"]["days_ahead"]["type"] = "string"
            contract = {"full": tools + [{"name": "unreferenced_tool"}], "guest_notice": "excluded"}

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", str(contract_path.parents[1]), *args],
                    text=True,
                    stderr=subprocess.PIPE,
                ).strip()

            def commit_contract():
                contract_path.write_text(json.dumps(contract), encoding="utf-8")
                git("add", "src/mcp_contract.json")
                git("-c", "user.name=Test", "-c", "user.email=test@example.com",
                    "-c", "commit.gpgsign=false", "commit", "-m", "Update tools")

            git("init")
            commit_contract()
            command = [
                sys.executable, "-B", str(agent / CHECKER.relative_to(ROOT)),
                "--contract", str(contract_path),
            ]
            result = subprocess.run(command + ["--update"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            updated = snapshot_path.read_bytes()
            snapshot = json.loads(updated)
            self.assertEqual(snapshot["source_commit"], git("rev-parse", "HEAD"))
            self.assertEqual(snapshot["tools"], tools)
            self.assertNotIn("guest_notice", snapshot)
            subprocess.run(command + ["--update"], check=True, capture_output=True)
            self.assertEqual(snapshot_path.read_bytes(), updated)
            subprocess.run(command, check=True, capture_output=True)

            contract["full"].remove(expiry_tool)
            contract_path.write_text(json.dumps(contract), encoding="utf-8")
            result = subprocess.run(command + ["--update"], capture_output=True, text=True)
            self.assertIn("uncommitted changes", result.stderr)
            self.assertEqual(snapshot_path.read_bytes(), updated)

            commit_contract()
            result = subprocess.run(command + ["--update"], capture_output=True, text=True)
            self.assertIn("missing from live MCP contract", result.stderr)
            self.assertEqual(snapshot_path.read_bytes(), updated)


if __name__ == "__main__":
    unittest.main()
