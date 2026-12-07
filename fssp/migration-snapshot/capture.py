#!/usr/bin/env python3
"""Snapshot the running Divinum Officium engine before the overlay migration.

Reads the live CGI (kalendar.pl, officium.pl, missa.pl). Writes:

  ordo/<version-key>/<year>.jsonl     one day per line
  text/<version-key>.jsonl.gz         plain-text Office and Mass
  manifest.json                       what was captured

Resumable: an ordo year with the right number of days is skipped; text is
rewritten only with --force-text.
"""
import argparse, calendar, gzip, hashlib, html, json, os, re, sys, time, urllib.parse, urllib.request
from multiprocessing import Process

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'fssp', 'migration-snapshot')
DATA = os.path.join(ROOT, 'web/www/Tabulae/data.txt')
DIALOG = os.path.join(ROOT, 'web/www/horas/horas.dialog')
KAL = os.path.join(ROOT, 'web/www/Tabulae/Kalendaria')

ORD_YEARS = list(range(2010, 2041))  # covers 2022-2035 and more Easter dates
HOURS = ('Matutinum', 'Laudes', 'Vespera', 'Completorium')
RITES = HOURS + ('SanctaMissa',)

TD_RE = re.compile(r'<TD[^>]*>(.*?)</TD>', re.S)
ROW_RE = re.compile(r"callbrevi\('(\d\d-\d\d-\d{4})'\).*?</TR>", re.S)
TAG_RE = re.compile(r'<[^>]+>')
BOLD_RE = re.compile(r'<B>(.*?)</B>', re.S)
COLOR_RE = re.compile(r'COLOR\s*=\s*["\']?([A-Za-z]+)', re.I)
RANK_RE = re.compile(r'(I{1,3}V?\. classis|I{1,3}\. classis|classis)', re.I)


def strip(s):
    s = re.sub(r'(?i)<br\s*/?>', '\n', s)
    s = re.sub(r'(?i)</(p|div|tr|h\d|li|table)>', '\n', s)
    s = TAG_RE.sub('', s)
    s = html.unescape(s).replace('\xa0', ' ').replace('\u2002', ' ')
    lines = [re.sub(r'[ \t]+', ' ', ln).strip() for ln in s.splitlines()]
    return '\n'.join(ln for ln in lines if ln)


def key_of(version):
    k = re.sub(r'[^A-Za-z0-9]+', '-', version).strip('-')
    return k


def languages():
    """Folder codes from horas.dialog [languages], chant notation excluded."""
    lines = open(DIALOG, encoding='utf-8').read().splitlines()
    i = lines.index('[languages]')
    out = []
    for part in lines[i + 1].split(','):
        part = part.strip()
        if not part:
            continue
        folder = part.split('/')[-1]
        if 'gabc' in folder.lower():
            continue
        out.append(folder)
    return out


def versions():
    """Every Rubrics 1960 calendar on this fork, general 1960 included as the control."""
    out = []
    for line in open(DATA, encoding='utf-8'):
        if not line.startswith('Rubrics 1960 -'):
            continue
        name, kal = line.split(',', 2)[:2]
        out.append((name, kal))
    return out


def own_dates(kal):
    path = os.path.join(KAL, kal + '.txt')
    dates = []
    if not os.path.isfile(path):
        return dates
    for line in open(path, encoding='utf-8'):
        if line.startswith('#') or '=' not in line:
            continue
        d = line.split('=', 1)[0].strip()
        if re.fullmatch(r'\d\d-\d\d', d):
            dates.append(d)
    return dates


def sunday_after_epiphany(year):
    """Sunday that falls on 7-13 January (the Holy Family Sunday in 1960)."""
    for day in range(7, 14):
        if calendar.weekday(year, 1, day) == calendar.SUNDAY:
            return '%02d-%02d' % (1, day)
    return '01-11'


def sample_dates():
    """(year, mm-dd, label) rendered for every calendar, in every language."""
    items = []
    y = 2026
    # A feria and a Sunday in ordinary time, checked against the calendar.
    items.append((y, '01-14', 'feria'))          # Wednesday
    items.append((y, '01-18', 'sunday'))         # Sunday
    items.append((y, sunday_after_epiphany(y), 'sunday-after-epiphany'))
    for d, label in (
        ('02-22', 'chair-of-peter'),
        ('02-23', 'chair-of-peter-transferred-2026'),
        ('03-07', 'thomas-aquinas'),
        ('03-19', 'st-joseph'),
        ('03-25', 'annunciation'),
        ('09-26', 'north-american-martyrs'),
        ('10-25', 'isidore'),
        ('12-12', 'guadalupe'),
    ):
        items.append((y, d, label))
    # Christmas Day 2022 was a Sunday. 30 December is the case Fr. Franco checked.
    for day in range(26, 32):
        items.append((2022, '12-%02d' % day, 'christmas-octave-2022'))
    # 2024: Easter was 31 March, so 25 March falls in Holy Week and is transferred.
    items.append((2024, '03-25', 'annunciation-impeded-2024'))
    items.append((2024, '04-08', 'annunciation-transfer-window-2024'))
    items.append((2024, '04-09', 'annunciation-transfer-window-2024'))
    # Sacramento cathedral dedication falls on one of these, depending on the year.
    for d in ('06-27', '06-28', '06-30', '07-01', '07-02', '07-03', '07-06'):
        items.append((2026, d, 'sacramento-window'))
    return items


def fetch(port, path, params, timeout=120):
    url = 'http://127.0.0.1:%d%s?%s' % (port, path, urllib.parse.urlencode(params))
    last = None
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                data = r.read()
            return data.decode('utf-8', 'replace')
        except Exception as e:
            last = e
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError('%s %s' % (url, last))


def parse_ordo(page):
    days = []
    for m in ROW_RE.finditer(page):
        date = m.group(1)  # mm-dd-yyyy
        tds = TD_RE.findall(m.group(0))
        # The match starts inside the day-number cell, so the four following
        # cells are de Tempore, Sanctorum, Vespera, weekday.
        if len(tds) < 4:
            continue
        tempore, sancti, vespera, weekday = tds[-4], tds[-3], tds[-2], tds[-1]
        blob = tempore + sancti
        bm = BOLD_RE.search(blob)
        winner_html = bm.group(1) if bm else ''
        cm = COLOR_RE.search(winner_html)
        rank_m = re.search(r'(?:I|V|X)+\. classis', strip(blob))
        # classis string sits in the maroon span next to the bold title
        rank = ''
        rm = re.search(r'COLOR\s*=\s*["\']?maroon["\']?[^>]*>([^<]+)', blob, re.I)
        if rm:
            rank = strip(rm.group(1))
        days.append({
            'date': date[0:5],
            'winner': strip(winner_html),
            'color': (cm.group(1).lower() if cm else ''),
            'rank': rank,
            'tempora': strip(tempore),
            'sanctorum': strip(sancti),
            'vespera': strip(vespera),
            'weekday': strip(weekday),
        })
    return days


def capture_ordo(port, version, years):
    k = key_of(version)
    dest = os.path.join(OUT, 'ordo', k)
    os.makedirs(dest, exist_ok=True)
    for y in years:
        path = os.path.join(dest, '%d.jsonl' % y)
        if os.path.isfile(path) and sum(1 for _ in open(path, encoding='utf-8')) in (365, 366):
            continue
        page = fetch(port, '/cgi-bin/horas/kalendar.pl', {
            'kyear': y, 'kmonth': 14, 'version': version, 'compare': 0,
        })
        days = parse_ordo(page)
        expect = 366 if calendar.isleap(y) else 365
        if len(days) != expect:
            raise RuntimeError('%s %d parsed %d days, wanted %d' % (version, y, len(days), expect))
        with open(path, 'w', encoding='utf-8') as f:
            for d in days:
                f.write(json.dumps(d, ensure_ascii=False, sort_keys=True) + '\n')


def text_jobs(version, kal):
    """(year, mm-dd) pairs whose Office and Mass are stored.

    The general 1960 book is sampled on the fixed days only. Particular
    calendars also render every feast they themselves assign, in 2026 and 2027.
    """
    jobs = {(y, d) for y, d, _ in sample_dates()}
    if kal != '1960':
        for d in own_dates(kal):
            jobs.add((2026, d))
            jobs.add((2027, d))
    return sorted(jobs)


def capture_text(port, version, kal, langs):
    k = key_of(version)
    dest = os.path.join(OUT, 'text', k + '.jsonl.gz')
    if os.path.isfile(dest) and os.path.getsize(dest) > 0 and not os.environ.get('FORCE_TEXT'):
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + '.tmp'
    jobs = text_jobs(version, kal)
    nfetch = 0
    with gzip.open(tmp, 'wt', encoding='utf-8') as f:
        for year, md in jobs:
            date = '%s-%04d' % (md, year)
            for lang in langs:
                for rite in RITES:
                    if rite == 'SanctaMissa':
                        page = fetch(port, '/cgi-bin/missa/missa.pl', {
                            'date': date, 'command': 'praySanctaMissa',
                            'version': version, 'lang2': lang, 'votive': '', 'content': 1,
                        })
                    else:
                        page = fetch(port, '/cgi-bin/horas/officium.pl', {
                            'date': date, 'command': 'pray' + rite,
                            'version': version, 'lang2': lang, 'votive': '', 'content': 1,
                        })
                    text = strip(page)
                    f.write(json.dumps({
                        'date': date, 'rite': rite, 'lang': lang,
                        'sha256': hashlib.sha256(text.encode('utf-8')).hexdigest(),
                        'text': text,
                    }, ensure_ascii=False) + '\n')
                    nfetch += 1
                    if nfetch % 100 == 0:
                        print('  port %d %s text %d' % (port, version, nfetch), flush=True)
    os.replace(tmp, dest)


def worker(port, chunk, years, langs, do_text):
    for i, (version, kal) in enumerate(chunk, 1):
        t0 = time.time()
        capture_ordo(port, version, years)
        if do_text:
            capture_text(port, version, kal, langs)
        print('port %d  %d/%d  %s  %.1fs' % (port, i, len(chunk), version, time.time() - t0), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ports', default='8080,8081,8082,8083,8084,8085,8086,8087')
    ap.add_argument('--ordo-only', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='first N calendars, for a trial')
    args = ap.parse_args()
    ports = [int(p) for p in args.ports.split(',')]
    vers = versions()
    if args.limit:
        vers = vers[:args.limit]
    langs = languages()
    os.makedirs(OUT, exist_ok=True)
    manifest = {
        'base_commit': 'b1bafe75994dbc3aa1d239c176782ce7c1ff3ee5',
        'ordo_years': ORD_YEARS,
        'languages': langs,
        'hours': list(RITES),
        'versions': [v for v, _ in vers],
        'sample_dates': [{'year': y, 'date': d, 'label': lab} for y, d, lab in sample_dates()],
        'note': (
            'Ordo is the full year for every Rubrics 1960 calendar, 2010-2040. '
            'Text is Latin and every vernacular in horas.dialog except chant notation, '
            'for the sample days and for each calendar\'s own feast dates in 2026 and 2027.'
        ),
    }
    with open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    chunks = [[] for _ in ports]
    for i, item in enumerate(vers):
        chunks[i % len(ports)].append(item)
    procs = []
    for port, chunk in zip(ports, chunks):
        if not chunk:
            continue
        p = Process(target=worker, args=(port, chunk, ORD_YEARS, langs, not args.ordo_only))
        p.start()
        procs.append(p)
    failed = 0
    for p in procs:
        p.join()
        failed += p.exitcode or 0
    if failed:
        sys.exit('a worker failed')
    print('done', len(vers), 'calendars', flush=True)


if __name__ == '__main__':
    main()
