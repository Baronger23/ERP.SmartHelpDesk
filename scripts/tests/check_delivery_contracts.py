"""Validate actual C delivery DTO examples saved by native/HTTP test suites."""
import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    args = parser.parse_args()
    schema = json.loads((ROOT / "docs/implementation/contracts/c-delivery.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    seen = set()
    count = 0
    for path in args.reports:
        report = json.loads(path.read_text(encoding="utf-8"))
        for entry in report["results"]:
            for name, value in entry.get("contract_examples", {}).items():
                Draft202012Validator({**schema, "$ref": "#/$defs/" + name}, format_checker=FormatChecker()).validate(value)
                seen.add(name)
                count += 1
    if seen != {"readiness", "supply", "finance", "catalog"}:
        raise RuntimeError("Native examples missing: " + str({"readiness", "supply", "finance", "catalog"} - seen))
    print(f"PASS: {count} native/HTTP DTO examples; readiness v2, IC-03, IC-04 and catalog schemas")


if __name__ == "__main__":
    main()
