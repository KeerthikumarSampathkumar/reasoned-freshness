"""Study 7 phase 1a: build matches.csv without reading any match (only counts are printed).

Search, classifier and turn-taking are study 6's (evaluation/study6/build_matches.py), with the
path restrictions and the mechanical exclusion of METHOD sections 4 and 5.4.
"""
import csv, json, re, subprocess
RX = re.compile(r'\b(ttl|time[- ]?to[- ]?live|expir(e|ed|es|y|ing|ation)|lease[sd]?|max[-_ ]?age|stale|outdated|out[- ]of[- ]date|deadline|valid[-_ ]?until|not[-_ ]?after|refresh(ed|es)?)\b', re.I)
CODE_EXT = ('.go', '.java', '.cc', '.h', '.c', '.cpp', '.hpp', '.py', '.rs', '.scala', '.kt', '.lua', '.js', '.ts')
NONCODE = re.compile(r'(_test\.go$|/tests?/|/testdata/|/testutil|Test[^/]*\.java$|[^/]*Test\.java$|src/test/|/it/|test_[^/]*\.py$|_test\.(cc|h|py)$|'
                     r'\.pb\.go$|\.gen\.go$|zz_generated|/generated/|\.pb\.(cc|h)$|_pb2\.py$|'
                     r'(^|/)vendor/|(^|/)third_party/|(^|/)docs?/|(^|/)website/|(^|/)changelogs?/|releasenotes/|(^|/)examples?/|(^|/)bench(mark)?s?/|(^|/)\.github/|(^|/)ci/)')
def is_code(p):
    return p.endswith(CODE_EXT) and not NONCODE.search(p)

R = '/home/claude/repos7/'
PROJECTS = [
    ('C1', 'aws/aws-sdk-go-v2', 'aws-sdk-go-v2', ['credentials/', 'config/', 'aws/credential_cache.go', 'aws/credentials.go']),
    ('C2', 'Azure/azure-sdk-for-go', 'azure-sdk-for-go', ['sdk/azidentity/', 'sdk/azcore/']),
    ('C3', 'googleapis/google-cloud-go', 'google-cloud-go', ['auth/']),
    ('C4', 'spiffe/go-spiffe', 'go-spiffe', []),
    ('C5', 'external-secrets/external-secrets', 'external-secrets', []),
    ('C6', 'cert-manager/cert-manager', 'cert-manager', []),
]
# Mechanical exclusion (METHOD 5.4): texts of the sibling repositories and of this repository's evaluation/ folder.
EXCL_SOURCES = {
    'keyed-values': R + 'ext/keyed-values',
    'witness-testing-review': R + 'ext/witness-testing-review',
    'reasoned-freshness/evaluation': '/home/claude/src/reasoned-freshness/evaluation',
}
def corpus(path):
    out = subprocess.run(['grep', '-rhoiE', '[0-9a-f]{7,40}', path, '--exclude-dir=.git', '--exclude-dir=study7'],
                         capture_output=True, text=True, errors='replace').stdout
    return set(x.lower() for x in out.split())
EXCL = {name: corpus(p) for name, p in EXCL_SOURCES.items()}
PREFIX = {n: {name: {t[:n] for t in toks if len(t) >= n} for name, toks in EXCL.items()} for n in (7, 9)}
def excluded_by(h, n):
    """Names of the sources in which the commit's first n characters appear as (the start of) a hex token."""
    return [name for name, pre in PREFIX[n].items() if h[:n] in pre]

per, heads, info = {}, {}, {}
for pid, repo, d, paths in PROJECTS:
    heads[pid] = subprocess.check_output(['git', '-C', R + d, 'rev-parse', 'HEAD'], text=True).strip()
    cmd = ['git', '-C', R + d, 'log', '--no-merges', '--no-renames', '--name-only',
           '--format=%x1e%H%x1f%aI%x1f%s%x1f%B%x1f']
    if paths:
        cmd += ['--'] + paths
    out = subprocess.check_output(cmd, text=True, errors='replace')
    rows, total, excl9, excl7_only = [], 0, [], []
    for rec in out.split('\x1e')[1:]:
        h, date, subj, body, files = rec.split('\x1f', 4)
        total += 1
        if not RX.search(subj + '\n' + body):
            continue
        fl = [f for f in files.split('\n') if f.strip()]
        if not any(is_code(f) for f in fl):
            continue
        by9 = excluded_by(h, 9)
        if by9:
            excl9.append(dict(project_id=pid, commit=h, matched=';'.join(by9)))
            continue
        by7 = excluded_by(h, 7)
        if by7:   # reported only; the registered rule uses 9 characters
            excl7_only.append(dict(project_id=pid, commit=h, matched=';'.join(by7)))
        rows.append(dict(project_id=pid, repository=repo, commit=h, date=date, subject=subj))
    rows.sort(key=lambda x: x['date'], reverse=True)
    per[pid] = rows
    info[pid] = dict(commits_searched=total, matches=len(rows), excluded=excl9, seven_char_only=excl7_only)
    print(pid, repo, 'commits in paths', total, 'matches', len(rows), 'excluded', len(excl9), '7-char-only', len(excl7_only))
order = []
ids = [p[0] for p in PROJECTS]
idx = {p: 0 for p in ids}
while any(idx[p] < len(per[p]) for p in ids):
    for p in ids:
        take = per[p][idx[p]:idx[p] + 10]
        idx[p] += len(take)
        order += take
for i, r in enumerate(order, 1):
    r['order'] = i
cols = ['order', 'project_id', 'repository', 'commit', 'date', 'subject']
with open('/home/claude/src/reasoned-freshness/evaluation/study7/matches.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    for r in order:
        w.writerow({k: r.get(k, '') for k in cols})
json.dump({'heads': heads, 'info': info, 'total': len(order),
           'within_cap': {p: sum(1 for r in order[:400] if r['project_id'] == p) for p in ids},
           'exclusion_tokens': {k: len(v) for k, v in EXCL.items()}},
          open('/home/claude/src/reasoned-freshness/evaluation/study7/counts.json', 'w'), indent=1)
print('total', len(order), 'within cap of 400:', {p: sum(1 for r in order[:400] if r['project_id'] == p) for p in ids})
