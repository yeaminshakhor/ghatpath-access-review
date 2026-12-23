# Task 2: Quarterly User Access Review

Q3 2026-27 User Access Review, Ghatpath Coach Lines (fictional)

Prepared by: Yeamin. Date: 23 December 2026. Review date: 30 November 2026.

## 1. Summary

I reviewed directory, Booking Console, Finance and VPN accounts against HR and contractor records and raised 48 findings: 3 Critical and 22 High. Today: disable all accounts of the two former staff with post-exit activity, keep the logs and do not contact them.

## 2. Findings by type and system

| finding_type | directory | booking_console | finance | vpn | booking_console+finance | Total |
|---|---|---|---|---|---|---|
| POST_EXIT_ACTIVITY | 1 | 1 | 0 | 1 | 0 | 3 |
| LEAVER_ENABLED | 2 | 3 | 1 | 3 | 0 | 9 |
| CONTRACTOR_EXPIRED | 1 | 1 | 0 | 1 | 0 | 3 |
| UNMATCHED_ACCOUNT | 1 | 1 | 1 | 1 | 0 | 4 |
| SOD_CONFLICT | 0 | 2 | 2 | 0 | 2 | 6 |
| EXCESS_ROLE | 0 | 4 | 3 | 1 | 0 | 8 |
| UNREGISTERED_SERVICE | 1 | 1 | 1 | 0 | 0 | 3 |
| ORPHANED_OWNER | 1 | 0 | 0 | 0 | 0 | 1 |
| DORMANT | 6 | 2 | 1 | 2 | 0 | 11 |
| Total | 13 | 15 | 9 | 9 | 2 | 48 |

## 3. Top three risks

**1. Accounts used after exit (3 findings, 2 former staff).** One account had two VPN sessions after the last working day, from an address not seen in its earlier sessions, logging about 1.0 GB as bytes_out. The other signed in to the Booking Console, which handles sales, refunds and fares. Fix: disable all their accounts today, keep logs, and remove access on the exit date in future.

**2. Payment controls broken by design.** The role matrix lets the Finance Manager add a supplier and approve its payments, and lets a Refunds Officer approve a refund and create the bank payment. Fix: split these roles, or record a signed exception with a compensating control.

**3. One person can create and approve a payment (SOD-1, GCL-0093).** The account holds both payment_creator and payment_approver, which the role matrix does not allow together for this job title. A wrong or fraudulent payment could go out with no second check. Fix: remove one role, or record a signed exception. I also recommend reviewing any payments this account both created and approved.

## 4. Problems in the role matrix itself

- SOD-2: the matrix gives Finance Manager both vendor_master and payment_approver (One person could add a fake supplier and approve payments to it.). Findings under this rule: GCL-0013. Change: remove one of the two roles from the title, or record a signed exception with a compensating control.

- SOD-4: the matrix gives Refunds Officer both refund_approver and payment_creator (One person could approve a refund and create the bank payment for it.). Findings under this rule: GCL-0053, GCL-0088. Change: remove one of the two roles from the title, or record a signed exception with a compensating control.

3 of the 6 SoD findings come from the role matrix itself. The other 3 involve a combination the matrix does not allow for that job title.

## 5. Problems in the data

- Mixed date formats. Example: hr/hr_roster.csv, value "01-03-2015". Action: read as DD-MM-YYYY alongside ISO dates.
- Old email domain. Example: exports/booking_console_users.csv, value "anand.lokhande@ghatpathcoaches.example". Action: treated as the same mailbox as @ghatpath.example.
- Repeated employee_id. Example: hr/hr_roster.csv, value "GCL-0060". Action: used the row with the latest join_date.
- Local time in one export. Example: exports/booking_console_users.csv, value "07/11/2026 18:50". Action: read as day/month/year IST; other sign-in times converted from UTC.
- Blank employee_id in directory. Example: exports/directory_accounts.csv, value "ankita.chougule". Action: matched by work email or exact full name, else left unmatched.

## 6. Method

261 accounts. employee_id: 99, display_name: 11, work_email: 1, unmatched: 6, non_person: 12, directory_email: 90, user_code: 13, directory_username: 29.

Matching followed section 6 of the policy. I used Python 3 (standard library) and tools/check_findings.py. Scripts and draft text were prepared with an AI assistant and run on my machine. Some export content was shared with the assistant, contrary to the brief. To repeat: identity_map.py, then review.py, then the checker.

Interpretations: an exit date of 30 November counts as a leaver; a never-used account created on or after 31 October is not dormant.

## 7. Limits

Directory, Booking Console and Finance show only the last sign-in, and VPN sessions start at 1 September 2026. The exports cannot show who used an account or why. Next time I would ask for full sign-in logs, action logs from Booking Console and Finance, and a record of approved exceptions.
