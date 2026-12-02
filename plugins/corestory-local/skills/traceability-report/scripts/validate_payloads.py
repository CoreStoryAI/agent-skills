#!/usr/bin/env python3
"""Check traceability payloads against assets/payload-schema.json (value types only).

Usage: python3 validate_payloads.py <payload.json> [<payload.json> ...]

The payload kind comes from the file name prefix: stories-*, legacy-*, target-*, ber-*.
Sections that only some legacy systems have (message types, disposition codes, work-area
contracts, trigger writers, messaging, error vocabulary) may be absent. `extra_sections`
is the one allowed addition: a list of {title, note, columns, rows} tables.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = json.load(open(os.path.join(HERE, os.pardir, "assets", "payload-schema.json"), encoding="utf-8"))
KINDS = ("stories", "legacy", "target", "ber")
OPTIONAL = {"message_types", "message_types_note", "disposition_codes", "disposition_codes_note",
            "wka_contract", "wka_contract_note", "trigger_estate", "trigger_estate_note",
            "messaging", "error_vocabulary", "error_note", "extra_sections"}
problems = []


def tname(v):
    return {str: "str", int: "int", list: "list", dict: "dict", bool: "bool", float: "float"}.get(type(v), type(v).__name__)


def check(s, v, path):
    if isinstance(s, dict):
        if not isinstance(v, dict):
            problems.append(f"{path}: expected object, got {tname(v)}"); return
        for k, sub in s.items():
            if k not in v:
                if k not in OPTIONAL:
                    problems.append(f"{path}.{k}: missing")
                continue
            check(sub, v[k], f"{path}.{k}")
        for k in v:
            if k not in s and k != "extra_sections":
                problems.append(f"{path}.{k}: not in schema")
    elif isinstance(s, list):
        if not isinstance(v, list):
            problems.append(f"{path}: expected list, got {tname(v)}"); return
        if s and isinstance(s[0], (dict, str)):
            for i, item in enumerate(v):
                check(s[0], item, f"{path}[{i}]")
    elif s == "<str>":
        if not isinstance(v, str):
            problems.append(f"{path}: expected str, got {tname(v)}")
    elif s == "<int>":
        if not isinstance(v, int) or isinstance(v, bool):
            problems.append(f"{path}: expected int, got {tname(v)}")


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        kind = os.path.basename(p).split("-", 1)[0]
        if kind not in KINDS:
            problems.append(f"{p}: file name must start with one of {', '.join(k + '-' for k in KINDS)}"); continue
        obj = json.load(open(p, encoding="utf-8"))
        check(SCHEMA[kind], obj, os.path.basename(p))
        for sec in obj.get("extra_sections", []) or []:
            for k in ("title", "note", "columns", "rows"):
                if k not in sec:
                    problems.append(f"{p}.extra_sections: {k} missing")
            cols = sec.get("columns", [])
            for r in sec.get("rows", []):
                if set(r) != set(cols):
                    problems.append(f"{p}.extra_sections[{sec.get('title')}]: row keys != columns")
    if problems:
        print("\n".join(problems)); sys.exit(1)
    print(f"ok: {len(sys.argv) - 1} payload(s) match the schema")


if __name__ == "__main__":
    main()
