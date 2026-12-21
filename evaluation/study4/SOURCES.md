# Study 4: sources (phase 1a)

21 December 2026, after `METHOD.md` was committed (commit `960dd87`, 21 December 2026 19:59 IST).
Nothing in this file required reading any match beyond its subject line.

## Repositories searched

Each was cloned from GitHub on 21 December 2026 with
`git clone --filter=blob:none --no-checkout` (git 2.43.0). Only the default branch was searched,
at this head:

| # | Repository | Default branch | Head commit | Matches in window |
|---|---|---|---|---|
| R1 | `kubernetes/kubernetes` | master | `b189a4bf65ab63bca315dd11d7594963eaedb7b2` | 266 |
| R2 | `kubernetes-sigs/controller-runtime` | main | `2d47743cb31c055d319b7d84e71babc85a0b52e6` | 11 |
| R3 | `etcd-io/etcd` | main | `2288f7472b9cc2380ca54c5f57b0aa3635e4bdb1` | 44 |
| R4 | `hashicorp/consul` | main | `f0d9b47d7afd4352f4a891ced1c6625fabac3f18` | 57 |
| R5 | `hashicorp/nomad` | main | `d7d6b9c2844222284be750cc647d8c363498c5b4` | 99 |
| R6 | `hashicorp/vault` | main | `1dbd3f21bceca24be1b451bdc071e2d8711686a3` | 82 |
| R7 | `apache/zookeeper` | master | `2af572864349715886bac92d494926ca53c71335` | 12 |
| R8 | `apache/kafka` | trunk | `ac4a8d6de4b8c84210aa57a6e1c7d4c70db6247d` | 234 |
| | **All** | | | **805** |

All 8 could be cloned; none was skipped.

## Search as run

For each repository:

```
git log HEAD --no-merges -i -E --grep="<expression of METHOD section 4.2>" --format=%H%x09%aI%x09%s
```

The expression was read from `METHOD.md` by script, so it is exactly the registered one. Commits
were kept if their author date (`%aI`) is from 2019-01-01 to 2026-11-30.

## Screening order (`matches.csv`)

Built by script from the rule in METHOD section 4.3, with two details that section leaves open,
settled here before any match is read:

- **"Newest first"** means by author date (the date the window uses). Commits with the same date
  keep the order `git log` gives.
- **Turns** go R1 to R8, 10 matches each, repeating; a repository with none left is skipped.

`matches.csv` lists all 805 matches with their place in that order (`order`), repository,
commit, author date and subject line. The cap of 600 matches (METHOD section 4.3) means that, at
most, matches 1 to 600 will be screened. Those 600 come from: R1 150, R2 11, R3 44, R4 57, R5 99,
R6 82, R7 12, R8 145. Screening may stop earlier: when both parts have 15 qualifying cases, and
for any repository that reaches 3 qualifying cases in both parts.

## Acknowledgements

Phase 1a was carried out with the help of Claude (Anthropic), an AI assistant, under the author's
direction. The author directs the work and reviews the results.
