"""Study 8 phase 1: find candidate lines (METHOD 4.1, 4.2) and put them in sample order (4.3).

Prints only counts. Reads no line for classification.
    python3 build_candidates.py <project id> <checkout directory> <pinned commit>
writes candidates_<id>.csv with: order (sample order), path, line, code (the line as found).
"""
import csv, os, random, re, sys

EXT = ('.c', '.cc', '.cpp', '.cxx', '.h', '.hpp')
EXCL = {'test', 'tests', 'unit_test', 'unittest', 'gtest', 'examples', 'example', 'docs', 'doc',
        'tools', 'sitl', 'simulation', 'sim', 'third_party', '3rdparty', 'vendor', 'build'}
WORDS = re.compile(r'''\b(timestamp|time_?usec|time_?boot_?ms|last_?update\w*|last_?(time|ms|us|seen|recv\w*)\w*|_last_\w*(ms|us|time)\w*|age|stale\w*|timeout\w*|timed_?out|valid\w*|healthy|elapsed\w*)\b|hrt_elapsed_time\s*\(|hrt_absolute_time\s*\(|millis\s*\(\s*\)|micros\s*\(\s*\)|millis64\s*\(\s*\)|micros64\s*\(\s*\)|CFE_TIME_\w+|getTime\s*\(''', re.I)
BRANCH = re.compile(r'(^|[^\w])(if|while)\s*\(|\?')


def strip_comments(text):
    """Remove /* */ and // comments, keeping line breaks, and leave string literals alone."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"' or c == "'":
            q = c; j = i + 1
            while j < n and text[j] != q and text[j] != '\n':
                j += 2 if text[j] == '\\' else 1
            out.append(text[i:j + 1]); i = j + 1
        elif text.startswith('//', i):
            j = text.find('\n', i); j = n if j < 0 else j
            i = j
        elif text.startswith('/*', i):
            j = text.find('*/', i + 2); j = n if j < 0 else j + 2
            out.append('\n' * text.count('\n', i, j)); i = j
        else:
            out.append(c); i += 1
    return ''.join(out)


def excluded(rel):
    return any(part.lower() in EXCL for part in rel.split('/')[:-1])


def main(pid, root, commit):
    rows = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x != '.git')
        for f in sorted(files):
            if not f.endswith(EXT):
                continue
            path = os.path.join(d, f); rel = os.path.relpath(path, root)
            if excluded(rel):
                continue
            try:
                text = open(path, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            for k, line in enumerate(strip_comments(text).split('\n'), 1):
                if BRANCH.search(line) and WORDS.search(line):
                    rows.append((rel, k, line.strip()[:300]))
    rows.sort(key=lambda r: (r[0], r[1]))
    order = list(rows)
    random.Random('study8-' + pid).shuffle(order)
    with open(f'candidates_{pid}.csv', 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['order', 'path', 'line', 'code', 'commit'])
        for i, (rel, k, code) in enumerate(order, 1):
            w.writerow([i, rel, k, code, commit])
    print(pid, 'candidate lines', len(rows), 'files', len({r[0] for r in rows}))


if __name__ == '__main__':
    main(*sys.argv[1:4])
