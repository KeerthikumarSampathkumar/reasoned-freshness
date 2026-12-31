# Study 7: screening (phase 1b), notes and counts

31 December 2026, after `SOURCES.md`, `matches.csv` and `build_matches.py` were committed (commit
`c9fb0ff`, 14:29 IST). Every match is in `candidates.csv` with its decision, a provisional Q2 label
(fix class, check pattern) for qualifying cases, the reason and what was read. The rules are METHOD
section 5.1, with the boundaries of section 5.4. The script that writes `candidates.csv` (and checks
the caps and draws the blind sample) was run on decisions written by hand.

## Counts

All 126 matches were screened (fewer than the cap of 400; the stop at 12 qualifying cases was not
reached).

| Project | Screened | Qualify (used) | Rejected |
|---|---|---|---|
| C1 aws-sdk-go-v2 | 7 | 0 | 7 |
| C2 azure-sdk-for-go | 7 | 0 | 7 |
| C3 google-cloud-go `auth/` | 12 | 2 | 10 |
| C4 go-spiffe | 8 | 1 | 7 |
| C5 external-secrets | 36 | 3 | 33 |
| C6 cert-manager | 56 | 2 | 54 |
| **All** | **126** | **8** | **118** |

No case was over the per-project cap (C5 reached 3 with its last qualifying match). Yield: 8 of
126 (6.3%). **8 ≥ 5, so the study is not inconclusive by METHOD section 2.**

**Blind sample:** 3 of the 8, drawn with `random.Random(20261231).sample` from the sorted list before
any conversion: **#32, #83, #86** (column `blind_sample`). They are added to `evaluation/blind/` in
phase 2.

## The 8 cases, with provisional Q2 labels

Labels are provisional: METHOD section 5.2 has them written into `cases.py`, before any checker runs,
after reading each case's code in full.

| Case | Project | What went wrong | Fix class | Check pattern |
|---|---|---|---|---|
| #16 | google-cloud-go | ID tokens cached for one hour from receipt instead of until their `exp`, so expired or nearly expired tokens were handed out | E3 | OT |
| #18 | google-cloud-go | a token inside the early-refresh window was returned while a background refresh ran and could expire in flight | E1 | CW |
| #32 | go-spiffe | resumed TLS sessions skipped peer verification, accepting a peer certificate that had expired since the full handshake | E1 | CW |
| #70 | cert-manager | the webhook's renewal timer used the monotonic clock, which stops during suspend, so the serving certificate was kept past its renewal moment | E3 | OT |
| #83 | external-secrets | a cached Vault token checked as valid could expire before the operation that used it | E1 | CW |
| #86 | cert-manager | an issuer's already expired certificate was stored | E1 | NC |
| #96 | external-secrets | a refresh timestamp taken after a slow fetch let the synced secret reach up to two refresh intervals old | E3 | OT |
| #100 | external-secrets | no requeue after a sync, so the synced secret was not refreshed when its interval passed | E1 | NC |

Provisional totals: E1 5, E3 3; CW 3, NC 2, OT 3. Three cases are check-then-wait (#18, #32, #83),
the pattern the time rule exists for.

## Borderline decisions, stated so they can be checked

Each was decided by the written conditions, and each was decided **against** qualifying. All are
time-related, so together they lean against the time rule; an independent screener may decide them
differently.

- **#51 (cert-manager): rejected.** A Certificate kept reporting Ready=True after its NotAfter,
  because nothing re-checked it at expiry. The certificate is not acted on or handed out by this code;
  what goes stale is a status about it (condition 2; named rejection for status of expiry).
- **#115 (cert-manager): rejected.** Automatic renewal of the webhook certificates was added where
  the code carried a TODO for it; before, they were renewed only when their Secret changed. Read as a
  feature (condition 1). Its consequence, a webhook serving a certificate towards expiry, is the same
  as #70's, which qualifies.
- **ACME orders, authorizations and challenges (#47, #49, #101, #117, #124, #125, #126): rejected
  as not credentials** (condition 2 names credentials, tokens, certificates, secrets and identity
  documents). Several of them act on an expired order or authorization.
- **#37 and #40 (external-secrets): rejected as features.** Each adds a new cache of sessions or
  tokens; their long messages describe expired-session or rejected-token fixes made inside the same
  pull request, to code that had not been released.

## How the matches were read, and the shortfall

For each match the first 1,500 characters of the message and the list of changed files were read;
the diff was read for 20 matches (column `read_via`), and the linked issue or pull request for #16
and #57. **Shortfall against METHOD section 5.1 ("every code-changing message is read in full"):**
33 messages were longer than 1,500 characters. Their remainders were searched for time-related
words (`expir`, `stale`, `in flight`, `401`, `ttl`, `lifetime`, `outlive`) and read around every hit
(13 messages); the other 20 remainders had no such word and were not read line by line. None of the
decisions changed on reading those passages.

## Notes

- Projects: the three cloud SDKs gave 2 cases between them (both C3). C1 and C2 histories in their
  credential paths are short and their qualifying-looking commits were features (changelog types
  checked for #4 and #8).
- Q1 is not decided here. Whether the time rule is needed depends on the conversion (METHOD 5.2) and
  on the frozen checkers, in phases 2 and 3.
