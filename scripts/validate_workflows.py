#!/usr/bin/env python3
"""Offline validator for n8n workflow JSON files in n8n-heli.

Checks:
1. Valid JSON object with non-empty `nodes` list and `connections` dict.
2. Every http(s) URL in string values uses HTTPS and targets host `getheli.ru`.
3. No strings look like real API keys (`sk-heli-...` or `Bearer sk-...`).
4. Every HTTP Request node uses credential-based authentication.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ALLOWED_HOST = "getheli.ru"

URL_RE = re.compile(r"https?://[^\s\"'`<>)}\]]+")
HELI_KEY_RE = re.compile(r"sk-heli-[A-Za-z0-9._-]{6,}")
BEARER_SK_RE = re.compile(r"(?i)Bearer\s+(sk-[A-Za-z0-9._-]{6,})")

ALLOWED_KEY_PLACEHOLDERS = {
    "sk-heli-...",
    "sk-heli-ваш_ключ",
    "sk-heli-your_key",
    "sk-heli-your-key",
    "sk-heli-placeholder",
    "sk-heli-xxx",
    "sk-heli-xxxx",
    "sk-heli-xxxxxx",
    "sk-heli-xxxxxxxx",
}

TRAILING_PUNCT = ".,;:!?)]}'\""


def _iter_strings(obj: Any, path: str = "$") -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    if isinstance(obj, str):
        items.append((path, obj))
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            items.extend(_iter_strings(value, f"{path}[{idx}]"))
    elif isinstance(obj, dict):
        for key, value in obj.items():
            items.extend(_iter_strings(value, f"{path}.{key}"))
    return items


def _is_allowed_placeholder(token: str) -> bool:
    normalized = token.strip().rstrip(",;:!?").lower()
    if normalized in {p.lower() for p in ALLOWED_KEY_PLACEHOLDERS}:
        return True
    if normalized.startswith("sk-heli-"):
        tail = normalized[len("sk-heli-") :]
        if tail and set(tail) <= {".", "x", "*", "…"}:
            return True
    return False


def _is_allowed_url(raw_url: str) -> tuple[bool, str]:
    cleaned = raw_url.rstrip(TRAILING_PUNCT)
    parsed = urlparse(cleaned)
    if parsed.scheme != "https":
        return False, f"expected https scheme, got '{parsed.scheme}'"
    if parsed.hostname != ALLOWED_HOST:
        return False, f"expected host '{ALLOWED_HOST}', got '{parsed.hostname}'"
    return True, cleaned


def _check_urls_in_text(text: str, location: str, source_name: str) -> list[str]:
    errors: list[str] = []
    for match in URL_RE.finditer(text):
        ok, detail = _is_allowed_url(match.group(0))
        if not ok:
            errors.append(
                f"{source_name} ({location}): disallowed URL '{match.group(0)}' ({detail})"
            )
    return errors


def _check_secrets_in_text(text: str, location: str, source_name: str) -> list[str]:
    errors: list[str] = []
    for match in HELI_KEY_RE.finditer(text):
        token = match.group(0)
        if not _is_allowed_placeholder(token):
            errors.append(
                f"{source_name} ({location}): possible hardcoded API key detected"
            )
    for match in BEARER_SK_RE.finditer(text):
        token = match.group(1)
        if not _is_allowed_placeholder(token):
            errors.append(
                f"{source_name} ({location}): possible hardcoded Bearer token detected"
            )
    return errors


def validate_workflow_data(data: Any, source_name: str = "<memory>") -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{source_name}: workflow root must be a JSON object"]

    nodes = data.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        errors.append(f"{source_name}: 'nodes' must be a non-empty list")
        nodes = []

    connections = data.get("connections")
    if not isinstance(connections, dict):
        errors.append(f"{source_name}: 'connections' must be an object")

    for location, text in _iter_strings(data):
        errors.extend(_check_urls_in_text(text, location, source_name))
        errors.extend(_check_secrets_in_text(text, location, source_name))

    for idx, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"{source_name} ($.nodes[{idx}]): node must be an object")
            continue
        node_type = str(node.get("type", "")).lower()
        node_name = node.get("name") or f"nodes[{idx}]"
        if not node_type.endswith(".httprequest"):
            continue

        params = node.get("parameters")
        if not isinstance(params, dict):
            errors.append(
                f"{source_name} (node '{node_name}'): HTTP node missing 'parameters' object"
            )
            continue

        url = params.get("url")
        if not isinstance(url, str) or not url.strip():
            errors.append(
                f"{source_name} (node '{node_name}'): HTTP node missing non-empty 'url'"
            )
        else:
            ok, detail = _is_allowed_url(url.strip())
            if not ok:
                errors.append(
                    f"{source_name} (node '{node_name}'): HTTP node URL '{url}' rejected ({detail})"
                )

        auth = params.get("authentication")
        if not isinstance(auth, str) or not auth.strip() or auth.strip().lower() == "none":
            errors.append(
                f"{source_name} (node '{node_name}'): HTTP node must enable credential authentication"
            )
        elif auth == "genericCredentialType":
            generic_type = params.get("genericAuthType")
            if not isinstance(generic_type, str) or not generic_type.strip():
                errors.append(
                    f"{source_name} (node '{node_name}'): 'genericCredentialType' requires 'genericAuthType'"
                )
        elif auth == "predefinedCredentialType":
            cred_type = params.get("nodeCredentialType")
            if not isinstance(cred_type, str) or not cred_type.strip():
                errors.append(
                    f"{source_name} (node '{node_name}'): 'predefinedCredentialType' requires 'nodeCredentialType'"
                )

    return errors


def validate_file(path: Path) -> list[str]:
    source_name = str(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [f"{source_name}: failed to read file ({exc})"]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [f"{source_name}: invalid JSON ({exc})"]

    errors = validate_workflow_data(data, source_name)
    # Also scan raw text in case of keys inside unusual formatting
    for err in _check_secrets_in_text(raw, "raw", source_name):
        if "possible hardcoded" in err and not any("possible hardcoded" in e for e in errors):
            errors.append(err)
    return errors


def collect_json_files(paths: list[Path]) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    errors: list[str] = []
    for target in paths:
        if not target.exists():
            errors.append(f"{target}: path does not exist")
        elif target.is_dir():
            found = sorted(target.glob("*.json"))
            if not found:
                errors.append(f"{target}: no .json workflow files found")
            files.extend(found)
        elif target.is_file():
            files.append(target)
        else:
            errors.append(f"{target}: unsupported path type")
    return files, errors


def validate_paths(paths: list[Path]) -> tuple[int, list[str]]:
    files, errors = collect_json_files(paths)
    for file_path in files:
        errors.extend(validate_file(file_path))
    return len(files), errors


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if args:
        targets = [Path(arg) for arg in args]
    else:
        targets = [Path(__file__).resolve().parent.parent / "workflows"]

    checked_count, errors = validate_paths(targets)
    if errors:
        print(f"FAIL: {len(errors)} error(s) across {checked_count} workflow file(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"PASS: validated {checked_count} workflow file(s) offline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
