#!/usr/bin/env python3
"""Re-render against the running engine and compare to the committed snapshot.

Writes only a diff report. Exit 0 when nothing differs.
"""
import argparse, gzip, hashlib, json, os, re, sys
from queue import Empty
from multiprocessing import get_context

import importlib.util
spec = importlib.util.spec_from_file_location(
    'cap', os.path.join(os.path.dirname(__file__), 'capture.py'))
cap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cap)

ROOT = os.path.join(os.path.dirname(__file__))
ORDO = os.path.join(ROOT, 'ordo')
TEXT = os.path.join(ROOT, 'text')


# These delimiters separate a Latin rank from the title on the first line.
# Do not normalize subsequent liturgical text, punctuation, ranks or titles.
_TITLE_RANK = re.compile(r'(?<=\S)(?: ~ |\u2003)(?=(?:[IVX]+\. classis)(?:$|[ ;,]))')


def normalize_title_rank_separator(text):
    title, nl, body = text.partition('\n')
    return _TITLE_RANK.sub('\u2003', title, count=1) + nl + body


def text_diff_record(version, date, rite, lang, expected, digest, before, after):
    """Show the first remaining difference; retain both strict raw hashes."""
    left = normalize_title_rank_separator(before)
    right = normalize_title_rank_separator(after)
    if left == right:
        return 'TEXT-RANK-SEPARATOR %s %s %s %s\n  base %s\n  now  %s' % (
            version, date, rite, lang, expected, digest)
    offset = 0
    limit = min(len(left), len(right))
    while offset < limit and left[offset] == right[offset]:
        offset += 1
    start, end = max(0, offset - 80), offset + 200
    return 'TEXT %s %s %s %s\n  base %s %s\n  now  %s %s' % (
        version, date, rite, lang, expected,
        json.dumps(left[start:end], ensure_ascii=False), digest,
        json.dumps(right[start:end], ensure_ascii=False))


def check_version(port, version, kal, q):
    diffs = []
    key = cap.key_of(version)
    for year in cap.ORD_YEARS:
        path = os.path.join(ORDO, key, '%d.jsonl' % year)
        base = [json.loads(l) for l in open(path, encoding='utf-8')]
        page = cap.fetch(port, '/cgi-bin/horas/kalendar.pl', {
            'kyear': year, 'kmonth': 14, 'version': version, 'compare': 0,
        })
        days = cap.parse_ordo(page)
        if [d['date'] for d in days] != [d['date'] for d in base]:
            diffs.append('ORDO %s %d date sequence mismatch' % (version, year))
        if days != base:
            bm = {d['date']: d for d in base}
            for d in days:
                if bm.get(d['date']) != d:
                    diffs.append('ORDO %s %d %s\n  base %s\n  now  %s' % (
                        version, year, d['date'],
                        json.dumps(bm.get(d['date']), ensure_ascii=False),
                        json.dumps(d, ensure_ascii=False)))
            if len(days) != len(base):
                diffs.append('ORDO %s %d length %d vs %d' % (version, year, len(days), len(base)))
    gz = os.path.join(TEXT, key + '.jsonl.gz')
    # Read one captured text at a time; the full corpus is many GB uncompressed.
    # Preserve evidence for each unequal digest, without putting megabytes of
    # Matins text into each report. The source snapshot stays immutable.
    seen = set()
    with gzip.open(gz, 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            date, rite, lang = key3 = (r['date'], r['rite'], r['lang'])
            if key3 in seen:
                raise ValueError('duplicate captured text key: ' + str(key3))
            seen.add(key3)
            expected = r['sha256']
            before = r['text']
            if hashlib.sha256(before.encode('utf-8')).hexdigest() != expected:
                raise ValueError('snapshot digest does not match its text: ' + str(key3))
            script = '/cgi-bin/missa/missa.pl' if rite == 'SanctaMissa' else '/cgi-bin/horas/officium.pl'
            page = cap.fetch(port, script, {
                'date': date, 'command': 'pray' + rite,
                'version': version, 'lang2': lang, 'votive': '', 'content': 1,
            })
            after = cap.strip(page)
            digest = hashlib.sha256(after.encode('utf-8')).hexdigest()
            if expected != digest:
                diffs.append(text_diff_record(
                    version, date, rite, lang, expected, digest, before, after))
    if not seen:
        raise ValueError('no captured text keys')
    q.put((version, diffs))
    print('checked', version, 'diffs', len(diffs), flush=True)


def manifest_versions():
    """The calendars that were snapshotted, with their kalendar file names."""
    man = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
    kal = {}
    for path in ('web/www/Tabulae/data.txt', 'web/www/Tabulae/data.particular.txt'):
        full = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', path))
        if not os.path.isfile(full):
            continue
        for line in open(full, encoding='utf-8'):
            if not line.strip() or line.startswith('#') or line.startswith('version,'):
                continue
            name, kfile = line.split(',', 2)[:2]
            kal[name] = kfile
    out = []
    for name in man['versions']:
        if name not in kal:
            raise SystemExit('snapshot version missing from data files: ' + name)
        out.append((name, kal[name]))
    return out


def main():
    ports = [int(p) for p in os.environ.get('PORTS', '8080,8081,8082,8083,8084,8085,8086,8087').split(',')]
    parser = argparse.ArgumentParser()
    parser.add_argument('--shard', type=int, default=0)
    parser.add_argument('--shards', type=int, default=1)
    parser.add_argument('--version', action='append', help='Exact name; repeat to select calendars')
    parser.add_argument('--report', default=os.path.join(ROOT, 'verify-report.txt'))
    args = parser.parse_args()
    if not 0 <= args.shard < args.shards:
        parser.error('shard must be between zero and shards-1')
    vers = manifest_versions()
    if args.version:
        vers = [v for v in vers if v[0] in args.version]
        if len(vers) != len(set(args.version)):
            parser.error('unknown calendar name')
    vers = vers[args.shard::args.shards]
    if not vers:
        parser.error('empty calendar selection')
    chunks = [[] for _ in ports]
    for i, item in enumerate(vers):
        chunks[i % len(ports)].append(item)
    ctx = get_context("fork")  # POSIX runners; Python 3.14 defaults to forkserver
    q = ctx.Queue()
    procs = []
    for port, chunk in zip(ports, chunks):
        def run(port=port, chunk=chunk):
            for version, kal in chunk:
                try:
                    check_version(port, version, kal, q)
                except Exception as e:
                    q.put((version, ['ERROR %s %s' % (version, e)]))
                    print('ERROR', version, e, flush=True)
        p = ctx.Process(target=run)
        p.start()
        procs.append(p)
    # Drain while workers run. Joining before draining can deadlock when a
    # worker emits a large diff and its queue feeder cannot flush the pipe.
    got = 0
    all_diffs = []
    while got < len(vers):
        try:
            version, diffs = q.get(timeout=5)
        except Empty:
            if all(not p.is_alive() for p in procs):
                break
            continue
        got += 1
        all_diffs.extend(diffs)
    for p in procs:
        p.join()
    report = args.report
    with open(report, 'w', encoding='utf-8') as f:
        f.write('versions %d\ndiffs %d\n' % (got, len(all_diffs)))
        for line in all_diffs:
            f.write(line + '\n')
    print('VERSIONS', got, 'DIFFS', len(all_diffs), flush=True)
    if got != len(vers) or any(p.exitcode for p in procs) or any(d.startswith('ERROR ') for d in all_diffs):
        sys.exit(2)
    sys.exit(3 if all_diffs else 0)


if __name__ == '__main__':
    main()
