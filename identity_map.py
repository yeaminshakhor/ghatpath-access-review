#!/usr/bin/env python3
"""Build identity_map.csv (policy section 6). Run from the kit folder."""
import csv
from collections import Counter, defaultdict


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def name_key(name):
    if "," in name:
        last, first = name.split(",", 1)
        name = f"{first} {last}"
    return " ".join(name.split()).casefold()


def mail_key(mail):
    return mail.lower().replace("@ghatpathcoaches.example", "@ghatpath.example")


def only(ids):
    """Return the person only if there is exactly one candidate."""
    return next(iter(ids)) if ids and len(ids) == 1 else ""


hr = read("hr/hr_roster.csv")
contractors = read("hr/contractors.csv")
employee_ids = {r["employee_id"] for r in hr}
people = employee_ids | {r["contractor_id"] for r in contractors}

names, work_mail = defaultdict(set), defaultdict(set)
for r in hr:
    names[name_key(r["full_name"])].add(r["employee_id"])
for r in contractors:
    names[name_key(r["full_name"])].add(r["contractor_id"])
    if r["work_email"]:
        work_mail[mail_key(r["work_email"])].add(r["contractor_id"])

out = []


def add(system, account, person, rule):
    out.append([system, account, person, rule if person or rule == "non_person" else "unmatched"])


# 1. directory
by_user, by_mail = {}, defaultdict(set)
for r in read("exports/directory_accounts.csv"):
    person, rule = "", "non_person"
    if r["account_type"].lower() == "user":
        if r["employee_id"]:
            person = r["employee_id"] if r["employee_id"] in people else ""
            rule = "employee_id"
        else:
            person, rule = only(work_mail.get(mail_key(r["email"]))), "work_email"
            if not person:
                person, rule = only(names.get(name_key(r["display_name"]))), "display_name"
    add("directory", r["username"], person, rule)
    by_user[r["username"].lower()] = person
    if r["email"]:
        by_mail[mail_key(r["email"])].add(person)

# 2. booking console
for r in read("exports/booking_console_users.csv"):
    person, rule = "", "non_person"
    if r["user_type"].lower() == "staff":
        key = mail_key(r["login_email"])
        person, rule = only(by_mail.get(key)), "directory_email"
        if not person:
            person, rule = only(work_mail.get(key)), "work_email"
    add("booking_console", r["login_email"], person, rule)

# 3. finance
codes = {i.replace("-", ""): i for i in employee_ids}
for r in read("exports/finance_users.csv"):
    if r["type"].lower() == "named":
        add("finance", r["user_code"], codes.get(r["user_code"], ""), "user_code")
    else:
        add("finance", r["user_code"], "", "non_person")

# 4. vpn (every account is a person account)
for r in read("exports/vpn_accounts.csv"):
    add("vpn", r["username"], by_user.get(r["username"].lower(), ""), "directory_username")

repeats = [k for k, n in Counter((r[0], r[1].lower()) for r in out).items() if n > 1]
if repeats:
    raise SystemExit(f"Accounts listed more than once in an export: {repeats}")

with open("identity_map.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["system", "account", "person_id", "matched_by"])
    w.writerows(out)

for key, n in sorted(Counter((r[0], r[3]) for r in out).items()):
    print(*key, n)
