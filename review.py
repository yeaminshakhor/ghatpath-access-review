#!/usr/bin/env python3
"""Apply AR-1..AR-8 and SOD rules; write findings.csv. Run identity_map.py first."""
import csv, re
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
REVIEW = date(2026, 11, 30)
SINCE = datetime(2026, 9, 1, tzinfo=IST)
NEW_FROM = datetime(2026, 10, 31, tzinfo=IST)
ACTION = {
 "POST_EXIT_ACTIVITY": "Escalate to the security lead today as a possible incident. Disable all of the person's accounts. Keep all logs. Do not contact the former employee.",
 "LEAVER_ENABLED": "Disable within 1 working day.",
 "CONTRACTOR_EXPIRED": "Disable within 1 working day and tell the sponsor.",
 "UNMATCHED_ACCOUNT": "Disable within 1 working day unless an owner is found and recorded.",
 "SOD_CONFLICT": "Remove one of the two roles, or record a signed exception with a compensating control.",
 "EXCESS_ROLE": "Remove the extra roles within 5 working days.",
 "UNREGISTERED_SERVICE": "Register with an owner within 5 working days, or disable.",
 "ORPHANED_OWNER": "Assign a new owner within 5 working days.",
 "DORMANT": "Ask the manager to confirm the need; disable if there is no reply in 10 working days.",
}
SEVERITY = {"POST_EXIT_ACTIVITY": ("AR-2", "Critical"), "LEAVER_ENABLED": ("AR-1", "High"),
 "CONTRACTOR_EXPIRED": ("AR-3", "High"), "UNMATCHED_ACCOUNT": ("AR-6", "High"),
 "SOD_CONFLICT": ("", "High"), "EXCESS_ROLE": ("AR-4", "Medium"),
 "UNREGISTERED_SERVICE": ("AR-7", "Medium"), "ORPHANED_OWNER": ("AR-8", "Medium"),
 "DORMANT": ("AR-5", "Low")}

def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]

def day(s):
    if not s: return None
    fmt = "%Y-%m-%d" if re.match(r"\d{4}-", s) else "%d-%m-%Y"
    return datetime.strptime(s, fmt).date()

def stamp(s, system):
    if not s: return None
    if system == "booking_console":
        return datetime.strptime(s, "%d/%m/%Y %H:%M").replace(tzinfo=IST)
    fmt = "%Y-%m-%d %H:%M:%S UTC" if system == "finance" else "%Y-%m-%dT%H:%M:%SZ"
    return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc).astimezone(IST)

def show(t): return t.strftime("%d %b %Y %H:%M:%S IST") if t else "never"
def split(s): return {x.strip() for x in re.split(r"[;|,]", s) if x.strip() and x.strip().lower() != "none"}
def mail(s): return s.lower().replace("@ghatpathcoaches.example", "@ghatpath.example")

# people
rows = defaultdict(list)
for r in read("hr/hr_roster.csv"): rows[r["employee_id"]].append(r)
people = {}
for pid, rs in rows.items():
    rs.sort(key=lambda r: day(r["join_date"]))
    if len(rs) > 1: print("NOTE repeated employee_id, latest join_date used:", pid)
    r = rs[-1]
    end = day(r["exit_date"])
    left = r["status"] == "Left"
    if left and not end: raise SystemExit(f"Left with no exit_date: {pid}")
    people[pid] = dict(title=r["job_title"], start=day(r["join_date"]), end=end if left else None,
                       gone="LEAVER_ENABLED" if left and end <= REVIEW else "")
for r in read("hr/contractors.csv"):
    end = day(r["access_end"])
    people[r["contractor_id"]] = dict(title=r["contractor_role"], start=day(r["access_start"]), end=end,
                                      gone="CONTRACTOR_EXPIRED" if end < REVIEW else "")

matrix = {r["job_title"]: r for r in read("policy/role_matrix.csv")}
register = {(r["system"], mail(r["account"])): r for r in read("policy/service_accounts_register.csv")}
bad = {s for s, _ in register} - {"directory", "booking_console", "finance", "vpn"}
if bad: raise SystemExit(f"Unknown system names in register: {bad}")
idmap = {(r["system"], r["account"]): r for r in read("identity_map.csv")}

sessions = defaultdict(list)
for s in read("exports/vpn_sessions.csv"):
    s["t"] = stamp(s["start_utc"], "vpn")
    sessions[s["username"].lower()].append(s)

# normalise the four exports
accounts = []
def account(system, name, enabled, roles, last, created, shared=False):
    m = idmap[(system, name)]
    accounts.append(dict(system=system, name=name, on=enabled, roles=roles, last=last,
        created=created, pid=m["person_id"], how=m["matched_by"], shared=shared))

for r in read("exports/directory_accounts.csv"):
    account("directory", r["username"], r["enabled"].upper() == "TRUE", set(),
            stamp(r["last_logon_utc"], "directory"), stamp(r["created_utc"], "directory"))
for r in read("exports/booking_console_users.csv"):
    account("booking_console", r["login_email"], r["status"] in ("Active", "Locked"), split(r["roles"]),
            stamp(r["last_login_ist"], "booking_console"), None)
for r in read("exports/finance_users.csv"):
    account("finance", r["user_code"], r["active"] == "Y", split(r["roles"]),
            stamp(r["last_login"], "finance"), None, r["type"] == "shared")
for r in read("exports/vpn_accounts.csv"):
    ss = sessions.get(r["username"].lower(), [])
    account("vpn", r["username"], r["enabled"] == "yes", split(r["group"]),
            max((s["t"] for s in ss), default=None),
            datetime.combine(day(r["created_on"]), time(), IST))

found = []
def add(kind, a, evidence, rule=None, system=None, name=None, pid=None):
    ref, sev = SEVERITY[kind]
    action = ACTION[kind]
    if kind == "UNREGISTERED_SERVICE" and a["system"] == "finance" and a["shared"]:
        action += " In finance, replace the shared login with named accounts."
    found.append([kind, rule or ref, system or a["system"], name or a["name"],
                  a["pid"] if pid is None else pid, evidence, sev, action])

post = defaultdict(list)
for a in accounts:
    p = people.get(a["pid"])
    if p and p["end"]:
        cut = datetime.combine(p["end"], time(23, 59, 59), IST)
        if a["system"] == "vpn":
            late = sorted((s for s in sessions.get(a["name"].lower(), []) if s["t"] > cut), key=lambda s: s["t"])
            if late:
                detail = "; ".join(f"{show(s['t'])} from {s['client_ip']} (in {s['bytes_in']}, out {s['bytes_out']} bytes)" for s in late)
                post[(a["pid"], "vpn")].append((a, late[-1]["t"], f"Last allowed day {p['end']}; {len(late)} VPN session(s) after it: {detail}."))
        elif a["last"] and a["last"] > cut:
            post[(a["pid"], a["system"])].append((a, a["last"], f"Last allowed day {p['end']}; last sign-in {show(a['last'])}."))

    if not a["on"]: continue
    if a["how"] == "non_person":
        reg = register.get((a["system"], mail(a["name"])))
        if not reg or (a["system"] == "finance" and a["shared"]):
            why = "Shared login in finance, which is never allowed." if a["shared"] and a["system"] == "finance" else "Enabled non-person account not in the service account register."
            add("UNREGISTERED_SERVICE", a, why, pid="")
        if reg:
            o = reg["owner_employee_id"]
            if o not in rows or people[o]["gone"]:
                if o not in rows: print("CHECK BY HAND: register owner not in HR (checker will FAIL):", o)
                add("ORPHANED_OWNER", a, f"Registered owner {o or '(blank)'} is a leaver or not in HR.", pid=o)
        continue
    if not p:
        add("UNMATCHED_ACCOUNT", a, f"Enabled person account with no single matching person; last activity {show(a['last'])}.", pid="")
        continue
    if p["gone"]:
        add(p["gone"], a, f"Account enabled although last allowed day was {p['end']}.")
        continue
    if a["system"] != "directory":
        if p["title"] not in matrix: raise SystemExit(f"Title not in role matrix: {p['title']}")
        allowed = split(matrix[p["title"]][a["system"]])
        extra = a["roles"] - allowed
        if extra or not allowed:
            add("EXCESS_ROLE", a, f"Not allowed for {p['title']}: {', '.join(sorted(extra)) or 'the whole account'}.")
    created = a["created"] or datetime.combine(p["start"], time(), IST)
    if a["system"] == "vpn":
        idle = not (a["last"] and a["last"] >= SINCE) and created < NEW_FROM
    else:
        idle = a["last"] < SINCE if a["last"] else created < NEW_FROM
    if idle:
        add("DORMANT", a, f"No activity since 1 Sep 2026; last activity {show(a['last'])}, created/start {created.date()}.")

for hits in post.values():
    hits.sort(key=lambda h: h[1], reverse=True)
    add("POST_EXIT_ACTIVITY", hits[0][0], " ".join(h[2] for h in hits))

by_person = defaultdict(list)
for a in accounts:
    if a["on"] and a["pid"] in people and not people[a["pid"]]["gone"]:
        by_person[a["pid"]].append(a)
for rule in read("policy/sod_rules.csv"):
    for pid, mine in by_person.items():
        x = [a for a in mine if a["system"] == rule["system_a"] and rule["role_a"] in a["roles"]]
        y = [a for a in mine if a["system"] == rule["system_b"] and rule["role_b"] in a["roles"]]
        if not (x and y): continue
        a, b = x[0], y[0]
        if a["system"] != b["system"]:
            if {a["system"], b["system"]} != {"booking_console", "finance"}:
                raise SystemExit(f"Unsupported cross-system rule: {rule['rule_id']}")
            if a["system"] == "finance": a, b = b, a
            system, name = "booking_console+finance", f"{a['name']}; {b['name']}"
        else:
            system, name = a["system"], a["name"]
        matrix_row = matrix.get(people[pid]["title"], {})
        both = all(rule[f"role_{k}"] in split(matrix_row.get(rule[f"system_{k}"], "")) for k in "ab")
        add("SOD_CONFLICT", a, f"Holds {rule['role_a']} ({rule['system_a']}) and {rule['role_b']} ({rule['system_b']}); " + ("the role matrix itself allows both." if both else "the role matrix does not allow both."),
            rule=rule["rule_id"], system=system, name=name)

order = list(SEVERITY)
found.sort(key=lambda r: (order.index(r[0]), r[2], r[3]))
with open("findings.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow("finding_id,finding_type,rule_ref,system,account,person_id,evidence,severity,action".split(","))
    w.writerows([f"F-{i:03d}", *r] for i, r in enumerate(found, 1))
for k, n in Counter(r[0] for r in found).items(): print(f"{k:22} {n}")
print("total", len(found))
