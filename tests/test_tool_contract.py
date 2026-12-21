import json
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
        live_contract["full"][0]["inputSchema"]["properties"].pop(
            next(iter(live_contract["full"][0]["inputSchema"]["properties"]))
        )

        with tempfile.TemporaryDirectory() as directory:
            contract_path = Path(directory) / "mcp_contract.json"
            contract_path.write_text(json.dumps(live_contract), encoding="utf-8")
            result = self.run_checker(contract_path)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inputSchema changed", result.stderr + result.stdout)


if __name__ == "__main__":
    unittest.main()
