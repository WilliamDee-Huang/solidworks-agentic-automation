"""Domain adapter skeleton.

This file describes the handoff boundary. It does not launch SolidWorks until a
project-specific geometry implementation has been supplied.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_contract(path: str | Path) -> dict[str, Any]:
    """Load a YAML contract when PyYAML is available, with a clear error otherwise."""
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "Install PyYAML in the domain adapter environment or replace this loader "
            "with the project's preferred schema parser."
        ) from exc
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def build_domain_model(contract: dict[str, Any], output_dir: Path) -> dict[str, Any]:
    """Implement deterministic domain geometry here.

    Import the reusable core from the parent repository, use a working copy, and
    return the model plus expected artifact paths. Do not report success from this
    placeholder: the domain must provide real CAD and acceptance checks.
    """
    del contract, output_dir
    raise NotImplementedError(
        "Implement build_domain_model() with the project's deterministic geometry "
        "and acceptance checks before running SolidWorks."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a project SolidWorks adapter")
    parser.add_argument("--contract", default="adapter.yaml")
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args()
    contract = load_contract(args.contract)
    result = build_domain_model(contract, Path(args.output_dir))
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
