# Study 7: sources (phase 1a)

31 December 2026, after `METHOD.md` was committed (commit `083389b`, 31 December 2026 14:25 IST).
Nothing in this file required reading any match: the script printed only counts.

## Commit histories

Cloned from GitHub on 31 December 2026 with `git clone --filter=blob:none --no-checkout`
(git 2.43.0). Only the default branch was searched, at this head:

| Id | Repository | Branch | Head commit | Commits in the paths | Matches |
|---|---|---|---|---|---|
| C1 | `aws/aws-sdk-go-v2` | main | `dabcc4e24717a8c090e1eec592b8bd892c35c0c3` | 661 | 7 |
| C2 | `Azure/azure-sdk-for-go` | main | `110ecd311563634c928b3791895a6f39291d2de5` | 884 | 7 |
| C3 | `googleapis/google-cloud-go` | main | `d2951911355fd1aa44e903a98802d7d100eeb586` | 360 | 12 |
| C4 | `spiffe/go-spiffe` | main | `452c3510511956523803f4947885c29e2665e7fd` | 311 | 8 |
| C5 | `external-secrets/external-secrets` | main | `80b4542966098c009db172e4993725c8ea914937` | 4,330 | 36 |
| C6 | `cert-manager/cert-manager` | master | `debd93e0ad53f02403dd8a83435aa809431ad733` | 8,312 | 56 |
| | **All** | | | | **126** |

"Commits in the paths" counts non-merge commits that touch the paths of METHOD section 4 (the
whole repository for C4 to C6).

How a match is found (script `build_matches.py`, committed with this file): study 6's script with
three changes required by METHOD.

- **Paths.** For C1 to C3 the history is limited to the paths in METHOD section 4 (`git log --
  <paths>`), so a commit's file list contains only files inside them.
- **Same as study 6:** merges excluded, file lists with `--no-renames`, the regular expression of
  METHOD section 4 on subject and full message, at least one non-test source file by study 6's
  restated classifier, newest first within a project, 10 per project in turns.
- **Mechanical exclusion (METHOD 5.4).** Every hexadecimal token of 7 to 40 characters in these
  sources, at these heads, was collected; a match is excluded if its commit's first 9 characters
  begin such a token:

  | Source | Head | Tokens |
  |---|---|---|
  | `KeerthikumarSampathkumar/keyed-values` | `a2b3dc2665258f9726b0c9197b96599dbbd3ac0e` | 2,547 |
  | `KeerthikumarSampathkumar/witness-testing-review` | `203e42d0392ca93d51137c1ac88d50577306092b` | 19,043 |
  | this repository's `evaluation/` (study 7 itself left out) | `833252bcd452046434b01b5c958b70020a85c346` | 5,252 |

  **No match was excluded.** As a check beyond the registered rule, the same test with 7
  characters also excluded nothing.

## Size and the cap

All 126 matches are within the cap of 400, so **every match will be screened**, in the order of
`matches.csv`; screening still stops at 12 qualifying cases. The three cloud SDKs give few matches
(7, 7 and 12): their histories inside the credential paths are short, and their messages rarely use
the search words. This was not known when the method was written; it makes a shortfall of
qualifying cases (fewer than 5, "inconclusive") more likely than METHOD section 7 assumed. No rule
is changed because of it.

## Files

- `build_matches.py` (SHA-256 `ce67a089fad7003015c73980fe23f0ef836ee45583b5e271b4497a1bd470f7de`)
- `matches.csv`, 126 rows (SHA-256 `739bfd26220d3b8a88e6d841dd3123fb593ab66b6e4d8a8cdeaac3dd8d101af6`)
- `counts.json`: heads, counts per project, and the (empty) lists of excluded matches
