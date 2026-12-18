"""Shared helpers for build.py and check.py."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


class ToolError(Exception):
    """A user-facing error: printed without a traceback."""


def load_yaml(path: Path):
    if not path.is_file():
        raise ToolError(f"missing file: {path}")
    try:
        with path.open(encoding="utf-8") as fh:
            return yaml.safe_load(fh)
    except yaml.YAMLError as exc:
        raise ToolError(f"{path}: invalid YAML: {exc}") from exc


def load_schema(root: Path, kind: str) -> dict:
    """Schema from <root>/schema, falling back to the repo's own schema dir."""
    for base in (root / "schema", REPO_ROOT / "schema"):
        p = base / f"{kind}.schema.json"
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
    raise ToolError(f"schema not found: {kind}.schema.json")


def add_root_arg(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--root", type=Path, default=REPO_ROOT,
                    help="library root holding entities/, archetypes/, states/, build/ (default: repo root)")


def run_main(fn) -> int:
    try:
        return fn() or 0
    except ToolError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
