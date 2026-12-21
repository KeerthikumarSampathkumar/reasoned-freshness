# Study 3: where each bug list was looked for (18 December 2026)

This log records every attempt to obtain the lists named in `METHOD.md` section 4, before any
entry was read. It supports Amendment 1.

| Source | What was tried | Result |
|---|---|---|
| T1: Dai, He, Gu, Lu, IC2E 2018 (156 timeout bugs) | the paper (tingdai.github.io/files/understanding_IC2E18.pdf); the IC2E slides; a web search for a dataset or repository | No list. The paper gives per-system counts (Table I) and cites about 30 bug IDs as examples; no artifact or dataset URL. **Not obtainable.** |
| T2: He, Dai, Gu, TFix+, IEEE TDSC (arXiv 2110.04101; 91 bugs) | the paper | The 91 bugs are "collected by our previous study" (T1); only the 16 reproduced bugs are listed (Tables 2, 4); no dataset URL. **Not obtainable.** |
| T3: Leesatapornwongsa et al., TaxDC, ASPLOS 2016 (104 bugs) | the project page ucare.cs.uchicago.edu/projects/taxDC (unreachable); the linked database page ucare.cs.uchicago.edu/projects/cbs; the Internet Archive (blocked for this tool); the first author's dissertation (knowledge.uchicago.edu) | The database page says the drive holding the databases could not be restored. The dissertation lists categories and counts, not the 104 IDs, and has no appendix. **Not obtainable.** |
| T4 (added by Amendment 1): Stoica et al., SOSP 2024 (70 retry issues) | the paper (knowledge.uchicago.edu record 14028), which points to github.com/bastoica/wasabi | `wasabi-static/retry_issue_set_artifact.xlsx`, sheet "Issue set": 70 rows plus a header (columns Application, Issue, Keyword, Priority, Category, Subcategory, IF-subtype), commit `e64238cf632b04a80c9a7c42f233538e16b829aa`. Only the row count and the headings were read. **Obtainable.** |
| V1: Acto, SOSP 2023 (56 bugs) | github.com/xlab-uiuc/acto | The README points to `bugs.md`, commit `a0d0fb7bb8404023af9d2e42da4c494d6bd0ab8d`. Not yet read. **Obtainable.** |
| V2: OAT, NSDI 2026 (86 bugs) | the paper (par.nsf.gov purl 10664809), which names its artifact as github.com/xlab-uiuc/acto, branch `nsdi26-ae`; the slides say OAT is now part of Acto | Branch `nsdi26-ae` at commit `0a15324f978f8d3b467c1b9716326f7dcfe6b103`. The bugs found by OAT are the 86 bug folders under `test/oat_tests/` (87 entries listed; the extra one is checked when the list is read). Only the number of entries was looked at. The file `nsdi26ae.csv` on the same branch is **not** the OAT bug list: its header (Operator, Bug ID, Bug Link, Bug Title, Root Cause Location, Consequence, Interaction, Pattern, Operation Semantics) and its 412 rows match the paper's study of 412 real-world operator failures; only the header and row count were read. **Pinned on 18 December 2026, before reading.** |

## Notes on how V1 was read (18 December 2026)

- V1 is the table "Bugs found" in `bugs.md` (61 operator bugs found by Acto, matching the file's
  "byproduct bugs excluded" total). The other tables in that file (byproduct bugs in Helm charts and
  other components, bugs in Kubernetes and Go, "Others") are not bugs of the operators Acto tested
  and were not screened.

Access notes: this workspace reaches GitHub directly. Apache JIRA and other issue trackers are
read through a web-fetch tool, which returns a summary of the page rather than its full text.
Where that summary is not enough to decide, the candidate is recorded as unreadable (section 4).
