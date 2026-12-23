# Ghatpath Coach Lines — User Access Review Standard

**Version 1.3 · Owner: Security lead, IT team · Applies to: the Q3 2026-27 review**

Ghatpath Coach Lines Pvt Ltd is a fictional company created for Torodo. This document is the rulebook for the review. Where this document and your own opinion differ, follow this document, and write your opinion in the report.

---

## 1. Scope

The review covers four systems. Use these exact system names in `findings.csv`:

| System name | What it is | Export file |
| --- | --- | --- |
| `directory` | Staff directory and email sign-in | `exports/directory_accounts.csv` |
| `booking_console` | Booking Console: seat sales, refunds, fares, routes | `exports/booking_console_users.csv` |
| `finance` | Finance System: supplier bills and bank payments | `exports/finance_users.csv` |
| `vpn` | Remote-access VPN (it has its own local accounts) | `exports/vpn_accounts.csv` and `exports/vpn_sessions.csv` |

**Review date:** Monday 30 November 2026. All four exports were taken at 09:00 IST that morning.

People data comes from `hr/hr_roster.csv` (employees) and `hr/contractors.csv` (agency and vendor staff).

## 2. Dates and times

- HR dates (`join_date`, `exit_date`, `title_changed_on`) and contractor dates (`access_start`, `access_end`) are **calendar days in IST**.
- `exit_date` is the person's **last working day**. Their access is allowed until **23:59:59 IST on that day**. `access_end` for contractors works the same way: it is the last allowed day.
- Timestamps in the exports:
  - `directory`: `created_utc` and `last_logon_utc` are in **UTC**.
  - `finance`: `last_login` is in **UTC**.
  - `vpn_sessions.csv`: `start_utc` and `end_utc` are in **UTC**. A session counts at its **start** time.
  - `booking_console`: `last_login_ist` is in **IST**, written by the Booking Console as day/month/year and 24-hour time.
- IST is UTC + 5 hours 30 minutes.
- "In the last 90 days" means on or after **1 September 2026 00:00 IST** (that is 31 August 2026 18:30 UTC).

## 3. Which HR record is current

- Normally there is one row per `employee_id`.
- If an `employee_id` appears more than once, the row with the **latest `join_date`** is the current record. Older rows are history.
- A person is a **leaver** if their current record has `status` = `Left` and an `exit_date` on or before the review date.
- A contractor is **expired** if `access_end` is before the review date.

## 4. What "enabled" means in each system

| System | Enabled | Not enabled |
| --- | --- | --- |
| `directory` | `enabled` = `TRUE` | `FALSE` |
| `booking_console` | `status` = `Active` **or** `Locked` | `Disabled` |
| `finance` | `active` = `Y` | `N` |
| `vpn` | `enabled` = `yes` | `no` |

A `Locked` Booking Console account still counts as enabled. Any user admin can unlock it in a few seconds, and it keeps all its roles.

Disabled accounts are **not** findings, except as evidence for rule AR-2.

## 5. Person accounts and non-person accounts

| System | Person account | Non-person account |
| --- | --- | --- |
| `directory` | `account_type` = `user` | `service`, `shared` |
| `booking_console` | `user_type` = `staff` | `shared`, `api` |
| `finance` | `type` = `named` | `shared`, `system` |
| `vpn` | every account | — |

Non-person accounts must be listed in `policy/service_accounts_register.csv` with an owner. **Shared logins are never allowed in `finance`**, even if someone registers one.

## 6. Matching accounts to people

Match in this order. Stop at the first rule that gives exactly one person.

1. **directory** — use the `employee_id` column (`GCL-####` for employees, `CTR-##` for contractors). If it is blank:
   - if `email` equals a contractor's `work_email`, it is that contractor;
   - otherwise compare `display_name` with HR `full_name` and contractor `full_name`, after you ignore upper/lower case and extra spaces and turn `LASTNAME, Firstname` into `Firstname Lastname`. It is a match only if **exactly one** person has that name.
2. **booking_console** — use `login_email`. Compare it without caring about upper/lower case. Until 2024 staff emails ended in `@ghatpathcoaches.example`; that is the **same mailbox** as `@ghatpath.example`. Find the directory account with that email, then use that account's person. Contractor logins can also be matched to `work_email`.
3. **finance** — `user_code` is the `employee_id` without the hyphen. `GCL0042` is `GCL-0042`.
4. **vpn** — `username` is the same as the directory `username`. Use that directory account's person.

Never match on initials, a partial name or a guess. If a person account cannot be matched to exactly one person, it is unmatched (rule AR-6). You may write a guess in the `evidence` column, but the finding stays.

## 7. Review rules

`rule_ref` is the value to put in the `rule_ref` column of `findings.csv`.

| rule_ref | finding_type | Severity | Rule |
| --- | --- | --- | --- |
| AR-1 | `LEAVER_ENABLED` | High | An enabled account (any kind) belongs to a leaver. |
| AR-2 | `POST_EXIT_ACTIVITY` | Critical | A leaver's account shows a logon, login or VPN session that started **after** 23:59:59 IST on their `exit_date` (or, for a contractor, after their `access_end`). Raise one finding per system that shows it, even if the account is disabled now. |
| AR-3 | `CONTRACTOR_EXPIRED` | High | An enabled account belongs to an expired contractor. |
| AR-4 | `EXCESS_ROLE` | Medium | An enabled person account in `booking_console`, `finance` or `vpn` holds a role or VPN group that `policy/role_matrix.csv` does not list for the person's **current** `job_title` (contractors: their `contractor_role`). If the matrix says `none` for that system, the whole account is excess. Raise **one** finding per account and list every extra role in `evidence`. |
| AR-5 | `DORMANT` | Low | An enabled person account of a current employee or contractor has no activity since 1 September 2026 00:00 IST, **or** has never been used and was created more than 30 days before the review date (before 31 October 2026). |
| AR-6 | `UNMATCHED_ACCOUNT` | High | An enabled person account cannot be matched to exactly one employee or contractor (section 6). |
| AR-7 | `UNREGISTERED_SERVICE` | Medium | An enabled non-person account is not in the register for that system, or it is a shared login in `finance`. |
| AR-8 | `ORPHANED_OWNER` | Medium | A registered non-person account's owner is a leaver or does not exist in HR. |
| SOD-1 … SOD-4 | `SOD_CONFLICT` | High | One person holds **both** roles of a rule in `policy/sod_rules.csv` on enabled accounts. This is a finding **even when the role matrix allows both roles**. Raise one finding per person per rule. |

**Notes on activity for AR-5**

- `directory`: `last_logon_utc`. Created date: `created_utc`.
- `booking_console`: `last_login_ist`. There is no created date; use the person's HR `join_date` (contractors: `access_start`).
- `finance`: `last_login`. There is no created date; use the HR `join_date`.
- `vpn`: the latest session `start_utc` for that username in `vpn_sessions.csv`. That file holds every session from 1 September 2026 00:00 IST to the export, so a VPN account with no session in the file has had no activity in the last 90 days. Created date: `created_on`.

**Precedence**

- If an account gets AR-1 or AR-3, do **not** also raise AR-4 or AR-5 for that account, and do not raise SoD findings for that person. Removing the account fixes those problems.
- AR-2 is always raised in addition to AR-1 or AR-3.
- AR-4 and SoD findings can both apply to the same person. Raise both.
- Role-matrix and SoD rules apply to person accounts only. Rules AR-7 and AR-8 cover non-person accounts.

## 8. Required action for each finding type

| finding_type | Action to write in `action` |
| --- | --- |
| `POST_EXIT_ACTIVITY` | Escalate to the security lead today as a possible incident. Disable all of the person's accounts. Keep all logs. Do not contact the former employee. |
| `LEAVER_ENABLED` | Disable within 1 working day. |
| `CONTRACTOR_EXPIRED` | Disable within 1 working day and tell the sponsor. |
| `UNMATCHED_ACCOUNT` | Disable within 1 working day unless an owner is found and recorded. |
| `SOD_CONFLICT` | Remove one of the two roles, or record a signed exception with a compensating control. |
| `EXCESS_ROLE` | Remove the extra roles within 5 working days. |
| `UNREGISTERED_SERVICE` | Register with an owner within 5 working days, or disable. In `finance`, replace the shared login with named accounts. |
| `ORPHANED_OWNER` | Assign a new owner within 5 working days. |
| `DORMANT` | Ask the manager to confirm the need; disable if there is no reply in 10 working days. |

## 9. findings.csv format

One row per finding. UTF-8, comma-separated, with this header:

```
finding_id,finding_type,rule_ref,system,account,person_id,evidence,severity,action
```

- `finding_id`: `F-001`, `F-002`, … in any order you like.
- `system`: one of `directory`, `booking_console`, `finance`, `vpn`. For SOD-4 (two systems) write `booking_console+finance`.
- `account`: the account name **exactly as it appears in the export** (`username`, `login_email`, `user_code`). For SOD-4 write both, separated by `; ` (booking login first).
- `person_id`: the matched `employee_id` or `contractor_id`. For AR-8, the owner's `employee_id`. Leave it blank when there is no person (AR-6, AR-7).
- `evidence`: the facts that prove the finding, with the dates converted to IST where it matters. Keep it to one or two sentences.
- `severity` and `action`: from sections 7 and 8.
