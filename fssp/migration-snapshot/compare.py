#!/usr/bin/env python3
"""Compare a fresh capture directory with the committed baseline.

Usage:
  python3 fssp/migration-snapshot/compare.py fssp/migration-snapshot fssp/migration-snapshot-after

Prints one line per differing ordo day or office text, and a count by version.
Exit 0 when the two trees match.
"""
import gzip, json, os, sys


def ordo_files(root):
    base = os.path.join(root, 'ordo')
    out = {}
    for dirpath, _, files in os.walk(base):
        for f in files:
            if f.endswith('.jsonl'):
                rel = os.path.relpath(os.path.join(dirpath, f), base)
                out[rel] = os.path.join(dirpath, f)
    return out


def load_jsonl(path):
    opener = gzip.open if path.endswith('.gz') else open
    rows = []
    with opener(path, 'rt', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def text_files(root):
    base = os.path.join(root, 'text')
    out = {}
    if not os.path.isdir(base):
        return out
    for f in os.listdir(base):
        if f.endswith('.jsonl.gz') or f.endswith('.jsonl'):
            out[f] = os.path.join(base, f)
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit('usage: compare.py BASELINE FRESH')
    a, b = sys.argv[1], sys.argv[2]
    diffs = 0
    ao, bo = ordo_files(a), ordo_files(b)
    for rel in sorted(set(ao) | set(bo)):
        if rel not in ao or rel not in bo:
            print('ORDO-MISSING', rel, 'baseline' if rel not in ao else 'fresh')
            diffs += 1
            continue
        left, right = load_jsonl(ao[rel]), load_jsonl(bo[rel])
        lm = {r['date']: r for r in left}
        rm = {r['date']: r for r in right}
        for date in sorted(set(lm) | set(rm)):
            if lm.get(date) != rm.get(date):
                diffs += 1
                print('ORDO', rel, date)
                print('  base ', json.dumps(lm.get(date), ensure_ascii=False))
                print('  fresh', json.dumps(rm.get(date), ensure_ascii=False))
    at, bt = text_files(a), text_files(b)
    for name in sorted(set(at) | set(bt)):
        if name not in at or name not in bt:
            print('TEXT-MISSING', name)
            diffs += 1
            continue
        left = {(r['date'], r['rite'], r['lang']): r for r in load_jsonl(at[name])}
        right = {(r['date'], r['rite'], r['lang']): r for r in load_jsonl(bt[name])}
        for key in sorted(set(left) | set(right)):
            ls = left.get(key, {}).get('sha256')
            rs = right.get(key, {}).get('sha256')
            if ls != rs:
                diffs += 1
                print('TEXT', name, key[0], key[1], key[2])
    print('DIFFS', diffs)
    sys.exit(1 if diffs else 0)


if __name__ == '__main__':
    main()
