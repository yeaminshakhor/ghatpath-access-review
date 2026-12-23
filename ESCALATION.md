# Task 2: Quarterly User Access Review

## Escalation: activity after exit

To: Security lead. Date: 30 November 2026. Priority: act today.

### GCL-0181 Aarti Deshpande

Still enabled: directory: aarti.deshpande, vpn: aarti.deshpande.

- Source address: the three earlier sessions for this account used 198.51.100.23. Both post-exit sessions used 192.0.2.201.
- Volume: the earlier sessions each logged 2,331,902 bytes_out. The post-exit sessions logged 389,551,210 (about 167 times) and 612,904,335 (about 263 times).
- Timing: the directory sign-in on 21 Nov was 55 seconds after that night's VPN session began. This does not prove the same actor.
- Also seen: 192.0.2.201 appears once on vinayak.pujari (29 Nov 2026, 11:05:13 to 13:42:13 IST). That account's address changes often and the session's volume is in its usual range, so no link is established.

- directory (aarti.deshpande): Last allowed day 2026-11-14; last sign-in 21 Nov 2026 22:11:07 IST.

- vpn (aarti.deshpande): Last allowed day 2026-11-14; 2 VPN session(s) after it: 15 Nov 2026 00:35:33 IST from 192.0.2.201 (in 2118004, out 389551210 bytes); 21 Nov 2026 22:10:12 IST from 192.0.2.201 (in 1004877, out 612904335 bytes).

    - Session 15 Nov 2026 00:35:33 to 15 Nov 2026 03:18:02 IST

    - Session 21 Nov 2026 22:10:12 to 21 Nov 2026 23:32:40 IST

### GCL-0138 Ashwini Ghorpade

Still enabled: booking_console: ashwini.ghorpade@ghatpath.example.

- booking_console (ashwini.ghorpade@ghatpath.example): Last allowed day 2026-10-31; last sign-in 02 Nov 2026 10:12:00 IST.

## Immediate steps

- Disable all of each person's accounts.

- Keep all logs.

- Do not contact the former employee.

## Limits

The exports do not show who used an account or why. Directory, Booking Console and Finance show only the last sign-in.
