#!/usr/bin/env python3
"""Shape checker for your findings.csv (Cyber Security Task 2).

Usage (from the kit folder, or pass the kit path with --kit):
    python tools/check_findings.py path/to/findings.csv
    python tools/check_findings.py path/to/findings.csv --kit path/to/kit

It checks that the file follows section 9 of policy/ACCESS-POLICY.md:
header, allowed values, severities, rule references, that every account
really exists in the export you name, and that there are no duplicates.

It does NOT tell you whether your findings are right or complete.
Standard library only. Prints one PASS or FAIL line per check.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

HEADER = ["finding_id", "finding_type", "rule_ref", "system", "account", "person_id", "evidence", "severity", "action"]
TYPES = {
    "LEAVER_ENABLED": ("AR-1", "High"),
    "POST_EXIT_ACTIVITY": ("AR-2", "Critical"),
    "CONTRACTOR_EXPIRED": ("AR-3", "High"),
    "EXCESS_ROLE": ("AR-4", "Medium"),
    "DORMANT": ("AR-5", "Low"),
    "UNMATCHED_ACCOUNT": ("AR-6", "High"),
    "UNREGISTERED_SERVICE": ("AR-7", "Medium"),
    "ORPHANED_OWNER": ("AR-8", "Medium"),
    "SOD_CONFLICT": ("SOD-", "High"),
}
SYSTEMS = {"directory", "booking_console", "finance", "vpn", "booking_console+finance"}


def load(kit: Path, rel: str, col: str) -> set[str]:
    with open(kit / rel, encoding="utf-8", newline="") as f:
        return {r[col].strip().lower() for r in csv.DictReader(f)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("findings")
    ap.add_argument("--kit", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    kit = Path(args.kit)
    path = Path(args.findings)
    if not path.is_file():
        print(f"FAIL  file not found: {path}")
        return 1
    try:
        accounts = {
            "directory": load(kit, "exports/directory_accounts.csv", "username"),
            "booking_console": load(kit, "exports/booking_console_users.csv", "login_email"),
            "finance": load(kit, "exports/finance_users.csv", "user_code"),
            "vpn": load(kit, "exports/vpn_accounts.csv", "username"),
        }
        people = load(kit, "hr/hr_roster.csv", "employee_id") | load(kit, "hr/contractors.csv", "contractor_id")
    except FileNotFoundError as e:
        print(f"FAIL  kit files not found ({e.filename}). Use --kit to point at the kit folder.")
        return 1

    raw = path.read_bytes()
    results: list[tuple[bool, str]] = []
    try:
        text = raw.decode("utf-8-sig")
        results.append((True, "file is UTF-8"))
    except UnicodeDecodeError:
        print("FAIL  file is not UTF-8. Save it as 'CSV UTF-8'.")
        return 1
    rows = list(csv.reader(text.splitlines()))
    if not rows:
        print("FAIL  file is empty")
        return 1
    header = [h.strip() for h in rows[0]]
    results.append((header == HEADER, f"header is exactly: {','.join(HEADER)}"))
    if header != HEADER:
        for ok, msg in results:
            print(("PASS  " if ok else "FAIL  ") + msg)
        print(f"      your header: {','.join(header)}")
        return 1
    data = [dict(zip(HEADER, [c.strip() for c in r])) for r in rows[1:] if any(c.strip() for c in r)]
    results.append((len(data) > 0, f"file has finding rows ({len(data)})"))
    bad_len = [i + 2 for i, r in enumerate(rows[1:]) if any(c.strip() for c in r) and len(r) != len(HEADER)]
    results.append((not bad_len, "every row has 9 columns" + (f" (check lines {bad_len[:5]})" if bad_len else "")))

    ids = [r["finding_id"] for r in data]
    results.append((all(re.fullmatch(r"F-\d{3}", i) for i in ids), "every finding_id looks like F-001"))
    results.append((len(ids) == len(set(ids)), "finding_id values are unique"))

    bad_type = [r["finding_id"] for r in data if r["finding_type"] not in TYPES]
    results.append((not bad_type, "finding_type is one of the 9 codes" + (f" (bad: {bad_type[:5]})" if bad_type else "")))
    bad_rule, bad_sev = [], []
    for r in data:
        if r["finding_type"] in TYPES:
            rule, sev = TYPES[r["finding_type"]]
            if r["finding_type"] == "SOD_CONFLICT":
                if not re.fullmatch(r"SOD-[1-4]", r["rule_ref"]):
                    bad_rule.append(r["finding_id"])
            elif r["rule_ref"] != rule:
                bad_rule.append(r["finding_id"])
            if r["severity"] != sev:
                bad_sev.append(r["finding_id"])
    results.append((not bad_rule, "rule_ref matches the finding_type" + (f" (bad: {bad_rule[:5]})" if bad_rule else "")))
    results.append((not bad_sev, "severity matches the finding_type" + (f" (bad: {bad_sev[:5]})" if bad_sev else "")))

    bad_sys = [r["finding_id"] for r in data if r["system"] not in SYSTEMS]
    results.append((not bad_sys, "system is one of the allowed names" + (f" (bad: {bad_sys[:5]})" if bad_sys else "")))
    sod4 = [r for r in data if r["rule_ref"] == "SOD-4"]
    results.append((all(r["system"] == "booking_console+finance" for r in sod4),
                    "SOD-4 rows use system booking_console+finance"))

    missing = []
    for r in data:
        if r["system"] == "booking_console+finance":
            parts = [p.strip().lower() for p in r["account"].split(";")]
            if len(parts) != 2 or parts[0] not in accounts["booking_console"] or parts[1] not in accounts["finance"]:
                missing.append(r["finding_id"])
        elif r["system"] in accounts and r["account"].lower() not in accounts[r["system"]]:
            missing.append(r["finding_id"])
    results.append((not missing, "every account exists in the export of that system (exact spelling)"
                    + (f" (not found: {missing[:6]})" if missing else "")))

    bad_pid = [r["finding_id"] for r in data if r["person_id"] and r["person_id"].lower() not in people]
    results.append((not bad_pid, "every person_id exists in hr_roster.csv or contractors.csv"
                    + (f" (bad: {bad_pid[:5]})" if bad_pid else "")))
    blank_pid = [r["finding_id"] for r in data if not r["person_id"]
                 and r["finding_type"] not in ("UNMATCHED_ACCOUNT", "UNREGISTERED_SERVICE")]
    results.append((not blank_pid, "person_id is filled in where the policy needs it"
                    + (f" (blank: {blank_pid[:5]})" if blank_pid else "")))

    seen, dups = set(), []
    for r in data:
        k = (r["finding_type"], r["rule_ref"], r["system"], r["account"].lower())
        if k in seen:
            dups.append(r["finding_id"])
        seen.add(k)
    results.append((not dups, "no duplicate findings for the same rule and account" + (f" (dups: {dups[:5]})" if dups else "")))
    no_ev = [r["finding_id"] for r in data if len(r["evidence"]) < 10]
    no_act = [r["finding_id"] for r in data if len(r["action"]) < 10]
    results.append((not no_ev, "every row has evidence" + (f" (empty: {no_ev[:5]})" if no_ev else "")))
    results.append((not no_act, "every row has an action" + (f" (empty: {no_act[:5]})" if no_act else "")))

    fails = 0
    for ok, msg in results:
        print(("PASS  " if ok else "FAIL  ") + msg)
        fails += not ok
    counts: dict[str, int] = {}
    for r in data:
        counts[r["finding_type"]] = counts.get(r["finding_type"], 0) + 1
    print("\nYour counts by finding_type (for your report, not a score):")
    for t in TYPES:
        print(f"  {t:<22} {counts.get(t, 0)}")
    print(f"\n{len(results) - fails} PASS, {fails} FAIL")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
