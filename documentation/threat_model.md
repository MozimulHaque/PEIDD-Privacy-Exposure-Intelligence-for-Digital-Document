# PRIVEX threat model (initial)

| Threat | Impact | Mitigation in code | Status |
|---|---|---|---|
| Unauthorized user | Data exposure | JWT required on every route; deny-by-default roles | Implemented, API-level tests TODO |
| IDOR / seat-guessing by a student | Another student's PII leaks | Ownership condition is inside the SQL (`s.user_id = :uid`); identical `denied` body for missing vs forbidden | Implemented + unit tested (sqlite) |
| Mass assignment (self-assigning roles) | Privilege escalation | `extra="forbid"` on request models; register always creates `student` | Implemented, untested at HTTP level |
| SQL injection | Data theft | Bound parameters only; seat/classroom validated by regex | Implemented; injection case unit tested |
| Malicious upload | RCE / DoS | Extension + magic-byte check, size cap, in-memory parsing, no execution | Implemented, needs malicious-file test corpus |
| Brute force | Account takeover | Argon2id, per-email throttle (in-memory) | Implemented; use Redis for multi-process |
| Token theft | Session hijack | 15-min tokens, revocation list on logout/refresh | Role is read from the token: re-check DB for sensitive actions |
| Log leakage | PII in logs | Audit rows hold ids/actions only; hash-chained | Implemented |
| Model manipulation | Wrong risk score | ML never makes access decisions | By design |
| Insider threat | Misuse | Admin/auditor get no student PII by default | Implemented; DB-level encryption/RLS TODO |

Limitations: heuristic PII detection will miss entities (false negatives); the risk score is not a calibrated probability; no penetration test has been performed.
