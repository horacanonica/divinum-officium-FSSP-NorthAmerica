#!/usr/bin/env python3
"""Re-render against the running engine and compare to the committed snapshot.

Writes only a diff report. Exit 0 when nothing differs.
"""
import gzip, hashlib, json, os, sys
from multiprocessing import Process, Queue

import importlib.util
spec = importlib.util.spec_from_file_location(
    'cap', os.path.join(os.path.dirname(__file__), 'capture.py'))
cap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cap)

ROOT = os.path.join(os.path.dirname(__file__))
ORDO = os.path.join(ROOT, 'ordo')
TEXT = os.path.join(ROOT, 'text')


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
    want = {}
    with gzip.open(gz, 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            want[(r['date'], r['rite'], r['lang'])] = r['sha256']
    for year, md in cap.text_jobs(version, kal):
        date = '%s-%04d' % (md, year)
        for lang in cap.languages():
            for rite in cap.RITES:
                if rite == 'SanctaMissa':
                    page = cap.fetch(port, '/cgi-bin/missa/missa.pl', {
                        'date': date, 'command': 'praySanctaMissa',
                        'version': version, 'lang2': lang, 'votive': '', 'content': 1,
                    })
                else:
                    page = cap.fetch(port, '/cgi-bin/horas/officium.pl', {
                        'date': date, 'command': 'pray' + rite,
                        'version': version, 'lang2': lang, 'votive': '', 'content': 1,
                    })
                digest = hashlib.sha256(cap.strip(page).encode('utf-8')).hexdigest()
                keyt = (date, rite, lang)
                if want.get(keyt) != digest:
                    diffs.append('TEXT %s %s %s %s' % (version, date, rite, lang))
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
    vers = manifest_versions()
    chunks = [[] for _ in ports]
    for i, item in enumerate(vers):
        chunks[i % len(ports)].append(item)
    q = Queue()
    procs = []
    for port, chunk in zip(ports, chunks):
        def run(port=port, chunk=chunk):
            for version, kal in chunk:
                try:
                    check_version(port, version, kal, q)
                except Exception as e:
                    q.put((version, ['ERROR %s %s' % (version, e)]))
                    print('ERROR', version, e, flush=True)
        p = Process(target=run)
        p.start()
        procs.append(p)
    # collect as they finish; also join
    got = 0
    all_diffs = []
    # The workers put one result per version, but we join after. Drain after join
    # so a full queue cannot deadlock: each result is small.
    for p in procs:
        p.join()
    while not q.empty():
        version, diffs = q.get()
        got += 1
        all_diffs.extend(diffs)
    report = os.path.join(ROOT, 'verify-report.txt')
    with open(report, 'w', encoding='utf-8') as f:
        f.write('versions %d\ndiffs %d\n' % (got, len(all_diffs)))
        for line in all_diffs:
            f.write(line + '\n')
    print('VERSIONS', got, 'DIFFS', len(all_diffs), flush=True)
    sys.exit(1 if all_diffs or got != len(vers) else 0)


if __name__ == '__main__':
    main()
