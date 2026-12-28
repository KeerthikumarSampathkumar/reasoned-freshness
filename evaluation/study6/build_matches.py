"""Study 6 phase 1a: build matches.csv without reading any match (only counts are printed)."""
import csv, json, os, re, subprocess, glob
RX = re.compile(r'\b(ttl|time[- ]?to[- ]?live|expir(e|ed|es|y|ing|ation)|lease[sd]?|max[-_ ]?age|stale|outdated|out[- ]of[- ]date|deadline|valid[-_ ]?until|not[-_ ]?after|refresh(ed|es)?)\b', re.I)
CODE_EXT = ('.go', '.java', '.cc', '.h', '.c', '.cpp', '.hpp', '.py', '.rs', '.scala', '.kt', '.lua', '.js', '.ts')
NONCODE = re.compile(r'(_test\.go$|/tests?/|/testdata/|/testutil|Test[^/]*\.java$|[^/]*Test\.java$|src/test/|/it/|test_[^/]*\.py$|_test\.(cc|h|py)$|'
                     r'\.pb\.go$|\.gen\.go$|zz_generated|/generated/|\.pb\.(cc|h)$|_pb2\.py$|'
                     r'(^|/)vendor/|(^|/)third_party/|(^|/)docs?/|(^|/)website/|(^|/)changelogs?/|releasenotes/|(^|/)examples?/|(^|/)bench(mark)?s?/|(^|/)\.github/|(^|/)ci/)')
def is_code(p):
    return p.endswith(CODE_EXT) and not NONCODE.search(p)
PARTA = [('A1','coredns/coredns','coredns'),('A2','ben-manes/caffeine','caffeine'),('A3','cockroachdb/cockroach','cockroach'),
         ('A4','envoyproxy/envoy','envoy'),('A5','grpc/grpc-go','grpc-go'),('A6','apache/cassandra','cassandra')]
R = '/home/claude/repos6/'
per = {}
heads = {}
for pid, repo, d in PARTA:
    heads[pid] = subprocess.check_output(['git','-C',R+d,'rev-parse','HEAD'],text=True).strip()
    out = subprocess.check_output(['git','-C',R+d,'log','--no-merges','--no-renames','--name-only','--format=%x1e%H%x1f%aI%x1f%s%x1f%B%x1f'],text=True,errors='replace')
    rows=[]; total=0
    for rec in out.split('\x1e')[1:]:
        h, date, subj, body, files = rec.split('\x1f', 4)
        total += 1
        if not RX.search(subj + '\n' + body): continue
        fl = [f for f in files.split('\n') if f.strip()]
        if not any(is_code(f) for f in fl): continue
        rows.append(dict(project_id=pid, repository=repo, commit=h, date=date, subject=subj))
    rows.sort(key=lambda x: x['date'], reverse=True)   # newest first (stable: git log order on ties)
    per[pid] = rows
    print(pid, repo, 'commits', total, 'matches', len(rows))
order = []
ids = [p[0] for p in PARTA]; idx = {p: 0 for p in ids}
while any(idx[p] < len(per[p]) for p in ids):
    for p in ids:
        take = per[p][idx[p]:idx[p]+10]; idx[p] += len(take); order += take
for i, r in enumerate(order, 1): r['order'] = i; r['part'] = 'A'
# Part B
AD = R + 'advisory-database/advisories/github-reviewed/'
CWES = {'CWE-613', 'CWE-324', 'CWE-298'}
ECO = {'Go', 'Maven', 'npm', 'PyPI', 'crates.io'}
B = []; scanned = 0
for f in glob.glob(AD + '**/*.json', recursive=True):
    scanned += 1
    a = json.load(open(f))
    cw = set((a.get('database_specific') or {}).get('cwe_ids') or [])
    eco = sorted({x.get('package', {}).get('ecosystem') for x in a.get('affected', [])} & ECO)
    if not eco: continue
    text = (a.get('summary') or '') + '\n' + (a.get('details') or '')
    hit = (cw & CWES) or ('CWE-672' in cw and RX.search(text))
    if not hit: continue
    pk = sorted({x.get('package', {}).get('name') for x in a.get('affected', []) if x.get('package', {}).get('ecosystem') in ECO})
    B.append(dict(part='B', project_id=a['id'], repository=';'.join(pk), commit='', date=a.get('published',''),
                  subject=(a.get('summary') or '').replace('\n',' '), cwe=';'.join(sorted(cw)), ecosystems=';'.join(eco)))
B.sort(key=lambda x: x['date'], reverse=True)
for i, r in enumerate(B, 1): r['order'] = i
print('advisories scanned', scanned, 'matches', len(B), 'by CWE', {c: sum(c in r['cwe'] for r in B) for c in sorted(CWES|{'CWE-672'})})
cols = ['part','order','project_id','repository','commit','date','subject','cwe','ecosystems']
with open('/home/claude/src/reasoned-freshness/evaluation/study6/matches.csv','w',newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
    for r in order + B: w.writerow({k: r.get(k, '') for k in cols})
json.dump({'heads': heads, 'partA_counts': {p: len(per[p]) for p in ids}, 'partA_total': len(order), 'partB_total': len(B), 'advisories_scanned': scanned},
          open('/home/claude/s6work/counts.json','w'), indent=1)
print('part A total', len(order), 'screened at most 400; part B total', len(B), 'screened at most 200')
print('part A within cap by project:', {p: sum(1 for r in order[:400] if r['project_id']==p) for p in ids})
