from __future__ import annotations

import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR_PATH = REPO_ROOT / "scripts" / "validate_workflows.py"

spec = importlib.util.spec_from_file_location("validate_workflows", VALIDATOR_PATH)
assert spec is not None and spec.loader is not None
validator = importlib.util.module_from_spec(spec)
sys.modules["validate_workflows"] = validator
spec.loader.exec_module(validator)


def make_valid_workflow() -> dict:
    return {
        "name": "Sample valid workflow",
        "nodes": [
            {
                "parameters": {
                    "content": "Set Authorization header to Bearer sk-heli-... (placeholder)."
                },
                "id": "1",
                "name": "Note",
                "type": "n8n-nodes-base.stickyNote",
                "typeVersion": 1,
                "position": [0, -200],
            },
            {
                "parameters": {},
                "id": "2",
                "name": "Manual Trigger",
                "type": "n8n-nodes-base.manualTrigger",
                "typeVersion": 1,
                "position": [0, 0],
            },
            {
                "parameters": {
                    "method": "POST",
                    "url": "https://getheli.ru/v1/chat/completions",
                    "authentication": "genericCredentialType",
                    "genericAuthType": "httpHeaderAuth",
                    "sendBody": True,
                    "specifyBody": "json",
                    "jsonBody": "={{ JSON.stringify({ model: 'google/gemma-4-26b-a4b-it:free', messages: [{ role: 'user', content: 'hi' }] }) }}",
                },
                "id": "3",
                "name": "Heli Chat Completion",
                "type": "n8n-nodes-base.httpRequest",
                "typeVersion": 4.2,
                "position": [240, 0],
            },
        ],
        "connections": {
            "Manual Trigger": {
                "main": [[{"node": "Heli Chat Completion", "type": "main", "index": 0}]]
            }
        },
        "settings": {"executionOrder": "v1"},
        "pinData": {},
    }


class TestValidateWorkflows(unittest.TestCase):
    def test_repository_workflows_pass(self) -> None:
        workflows_dir = REPO_ROOT / "workflows"
        count, errors = validator.validate_paths([workflows_dir])
        self.assertEqual(count, 3)
        self.assertEqual(errors, [])

    def test_valid_synthetic_workflow_passes(self) -> None:
        errors = validator.validate_workflow_data(make_valid_workflow(), "valid.json")
        self.assertEqual(errors, [])

    def test_disallowed_urls_fail(self) -> None:
        for bad_url in (
            "https://example.com/v1/chat/completions",
            "http://getheli.ru/v1/chat/completions",
            "https://getheli.ru.example.com/v1/chat/completions",
        ):
            with self.subTest(bad_url=bad_url):
                wf = copy.deepcopy(make_valid_workflow())
                wf["nodes"][2]["parameters"]["url"] = bad_url
                errors = validator.validate_workflow_data(wf, "bad_url.json")
                self.assertTrue(any("URL" in e for e in errors), errors)

    def test_hardcoded_api_keys_fail(self) -> None:
        for leak in (
            "sk-heli-9a8b7c6d5e4f3a2b1c",
            "Bearer sk-test12345678",
        ):
            with self.subTest(leak=leak):
                wf = copy.deepcopy(make_valid_workflow())
                wf["nodes"][0]["parameters"]["content"] = f"Do not commit {leak}"
                errors = validator.validate_workflow_data(wf, "leak.json")
                self.assertTrue(any("hardcoded" in e for e in errors), errors)

    def test_http_node_without_credential_fails(self) -> None:
        cases = [
            ("missing", None),
            ("none", "none"),
            ("generic_missing_type", "genericCredentialType"),
        ]
        for label, auth_value in cases:
            with self.subTest(case=label):
                wf = copy.deepcopy(make_valid_workflow())
                params = wf["nodes"][2]["parameters"]
                if auth_value is None:
                    params.pop("authentication", None)
                else:
                    params["authentication"] = auth_value
                    if label == "generic_missing_type":
                        params.pop("genericAuthType", None)
                errors = validator.validate_workflow_data(wf, f"{label}.json")
                self.assertTrue(errors, f"expected errors for {label}")

    def test_malformed_json_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_file = Path(tmpdir) / "broken.json"
            bad_file.write_text("{not valid json", encoding="utf-8")
            errors = validator.validate_file(bad_file)
            self.assertEqual(len(errors), 1)
            self.assertIn("invalid JSON", errors[0])


if __name__ == "__main__":
    unittest.main()
