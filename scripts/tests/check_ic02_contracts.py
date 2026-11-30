"""Validate IC-02 schemas, synthetic examples and offline provider output."""
import importlib.util
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "docs/implementation/contracts/IC-02"


def run():
    validators = {}
    for name in ("request", "response"):
        schema = json.loads((CONTRACT / f"{name}.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        validators[name] = Draft202012Validator(schema, format_checker=FormatChecker())
    examples = json.loads((CONTRACT / "examples.json").read_text(encoding="utf-8"))
    validators["request"].validate(examples["request"])
    for response in examples["responses"].values():
        validators["response"].validate(response)
    spec = importlib.util.spec_from_file_location("offline_ic02", ROOT / "scripts/tests/test_material_readiness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    case = module.MaterialReadinessTests()
    case.setUp()
    validators["response"].validate({"message": case.read()})
    for bad in ({**examples["request"], "customer": "other"},
                {**examples["request"], "needed_at": "2026-12-01T08:00:00"}):
        if validators["request"].is_valid(bad):
            raise AssertionError("Invalid request accepted by schema")
    print(f"IC-02: schemas valid; {len(examples['responses'])} fixtures and provider output valid")


if __name__ == "__main__":
    run()
