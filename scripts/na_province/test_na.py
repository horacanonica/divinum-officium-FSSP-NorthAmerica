#!/usr/bin/env python3
"""Tests for the FSSP North American Province calendars.

Needs the running web container (renders the real engine).  Run:
    python3 -I -m unittest scripts/na_province/test_na.py     (from the repo root)
or  python3 -I scripts/na_province/test_na.py [--update-golden]
"""
import json, os, re, subprocess, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
import napcal as n, render

GOLDEN = os.path.join(n.ROOT, 'fssp/golden_usa_chain.json')
USA_CHAIN = ['Rubrics 1960 - 1960', 'Rubrics 1960 - FSSP', 'Rubrics 1960 - USA 1960', 'Rubrics 1960 - FSSP USA']
YEARS = (2026, 2027)
_cache = {}


def yr(v, y):
    if (v, y) not in _cache:
        _cache[(v, y)] = render.year(v, y)
    return _cache[(v, y)]


def ancestors(v, rows):
    out = []
    while v and v in rows:
        out.append(v)
        v = rows[v][4] if len(rows[v]) > 4 else ''
    return out


def canadian_versions(rows):
    return [v for v in rows if 'Rubrics 1960 - FSSP Canada' in ancestors(v, rows)]


class OpenQuestionMarker(unittest.TestCase):
    def test_confirmed_is_not_open(self):
        self.assertTrue(n.is_open({'note': 'CONFIRM the date'}))
        self.assertTrue(n.is_open({'status': 'pending'}))
        self.assertFalse(n.is_open({'note': 'CONFIRMED correct by the owner'}))
        self.assertFalse(n.is_open({'note': 'ANSWERED'}))


class ParticularOverlaySources(unittest.TestCase):
    def test_all_local_versions_have_registry_and_menu_entries(self):
        from pathlib import Path
        base = Path(n.TAB)
        local = (base / 'data.particular.txt').read_text(encoding='utf-8').splitlines()[1:]
        versions = [l.split(',', 1)[0] for l in local if l and not l.startswith('#')]
        menu = (Path(n.ROOT) / 'web/www/horas/horas.particular.versions').read_text(encoding='utf-8').strip().split(',')
        self.assertEqual(menu, versions)
        self.assertEqual(len(versions), len(set(versions)))
        for path in ('web/www/horas/horas.dialog', 'web/www/missa/missa.dialog'):
            stock = (Path(n.ROOT) / path).read_text(encoding='utf-8').splitlines()
            self.assertFalse(set(versions) & set(stock[stock.index('[versions]') + 1].split(',')))
        rows = n.read_data_txt()
        self.assertEqual(rows['Rubrics 1960 - Sacramento'][4], 'Rubrics 1960 - FSSP USA')
        self.assertEqual(rows['Rubrics 1960 - Guadalajara'][4], 'Rubrics 1960 - FSSP')
        self.assertEqual(n.read_kalendar('Sacramento')['06-30'], '06-30s')
        self.assertEqual(n.read_kalendar('Guadalajara')['10-12'], '10-12g')
        self.assertEqual(n.read_kalendar('Guadalajara')['12-12'], '12-12s')
        for path in (base / 'Transfer' / 'Particular').glob('*.txt'):
            self.assertNotRegex(path.read_text(encoding='utf-8'), r'(?m);;Sacramento\s*$')



# Exact wording changes verified against upstream b1478da49f Latin Sancti.
# Normalize only the same saint on its own date; title, rank, and obligations
# are still checked. Keep fssp/golden_usa_chain.json unchanged.
_COMM_TITLE_ALIASES = {
    '01-23': ('S. Emerentianæ Virgini et Martyris', 'S. Emerentianæ Virginis et Martyris'),  # 01-23o
    '06-12': ('Ss. Basilidis, Cyrini, Naboris and Nazarii Martyrum', 'Ss. Basilidis, Cyrini, Naboris et Nazarii Martyrum'),  # 06-12o
    '10-08': ('Ss. Sergii, Bacchi, Marcelli et Apuleji Martyrum', 'Ss. Sergii, Bacchi, Marcelli et Apulei Martyrum'),  # 10-07cc
    '10-09': ('S. Dionysii Epíscopi, Rustici et Eleutherii Martyrum', 'Ss. Dionysii Epíscopi, Rustici et Eleutherii Martyrum'),  # 10-09t
    '11-04': ('Ss. Mart. Vitalis et Agricolæ', 'Ss. Vitalis et Agricolæ, Martyrum'),  # 11-04cc
    '11-26': ('S. Petri Alexandrini Martyris', 'S. Petri Alexandrini Episcopi et Martyris'),  # 11-26t
}

_EXTRA_SECTION = re.compile(r'(?=(?:Tempora|Scriptura):|Commemoratio(?::|\s+ad\s)|(?:Vespera|Vesp\.) (?:a cap|de ))')
_VESPERS_ABBR = re.compile(r'(era|itulo|uenti|memoratio|edenti|urente|ore|icio)\.?')


def ordo_sections(day, extra):
    """Canonical labels for presentation changes only, not occurrence logic."""
    parts = []
    for fragment in _EXTRA_SECTION.split(' '.join(extra.split())):
        fragment = fragment.strip()
        if not fragment:
            continue
        if fragment.startswith(('Vespera ', 'Vesp. ')):
            fragment = _VESPERS_ABBR.sub('.', fragment)
        if day in _COMM_TITLE_ALIASES:
            old, new = _COMM_TITLE_ALIASES[day]
            prefix = 'Commemoratio ad Laudes tantum: '
            if fragment == prefix + old:
                fragment = prefix + new
        # The old Ordo listed these two distinct commemorations in one cell.
        if day == '12-04':
            prefix = 'Commemoratio: '
            match = re.fullmatch(r'Commemoratio: ((?:Feria VI|Sabbato) infra Hebd I Adventus) & (S\. Barbaræ Virginis et Martyris)', fragment)
            if match:
                parts.extend(prefix + item for item in match.groups())
                continue
        parts.append(fragment)
    return sorted(parts)


def compare_golden_ordo_row(day, old, current):
    old_title, old_rank, old_extra = old
    new_title, new_rank, new_extra = current
    if day == '11-12' and old_title == 'S. Martini Papæ et Martyris':
        old_title = 'S. Martini I Papæ et Martyris'
    old_parts, new_parts = (ordo_sections(day, x) for x in (old_extra, new_extra))
    # The upstream renderer prints a previously unlisted temporal feria before
    # the winner's commemorations. Drop only the one new informational label,
    # never a commemoration, a previous label, or an Ordo Vespers decision.
    temporal = [s for s in new_parts if s.startswith('Tempora:')]
    if (not any(s.startswith('Tempora:') for s in old_parts)
            and len(temporal) == 1
            and re.match(r'^Tempora: (?:Feria |Sabbato )', temporal[0])
            and any(s.startswith('Commemoratio') for s in old_parts)):
        new_parts.remove(temporal[0])
    return (old_title, old_rank, old_parts), (new_title, new_rank, new_parts)


class GoldenOrdoCompatibility(unittest.TestCase):
    def test_abbreviation_does_not_ignore_a_changed_vespers_choice(self):
        row = ['Test', 'I. classis', 'Vespera de sequenti; commemoratio de præcedenti']
        same = ['Test', 'I. classis', 'Vesp. de seq.; com. de præc.']
        different = ['Test', 'I. classis', 'Vesp. de præc.; com. de seq.']
        old, new = compare_golden_ordo_row('03-01', row, same)
        self.assertEqual(old, new)
        old, new = compare_golden_ordo_row('03-01', row, different)
        self.assertNotEqual(old, new)

    def test_added_ferial_label_does_not_hide_a_lost_commemoration(self):
        old = ['Test', 'III. classis', 'Commemoratio ad Laudes tantum: S. Felicis']
        same = ['Test', 'III. classis', 'Tempora: Feria IV infra Hebd I post Epiphaniam ' + old[2]]
        lost = ['Test', 'III. classis', 'Tempora: Feria IV infra Hebd I post Epiphaniam']
        a, b = compare_golden_ordo_row('01-14', old, same)
        self.assertEqual(a, b)
        a, b = compare_golden_ordo_row('01-14', old, lost)
        self.assertNotEqual(a, b)

    def test_known_title_alias_does_not_hide_rank_change(self):
        old = ['S. Martini Papæ et Martyris', 'III. classis', '']
        new = ['S. Martini I Papæ et Martyris', 'II. classis', '']
        a, b = compare_golden_ordo_row('11-12', old, new)
        self.assertNotEqual(a, b)


class UsaRegression(unittest.TestCase):
    """The FSSP / USA1960 / FSSP USA output must not change when local layers are added."""

    def test_usa_chain_matches_golden(self):
        gold = json.load(open(GOLDEN, encoding='utf-8'))
        for v in USA_CHAIN:
            for y in YEARS:
                cur = {d: [x['title'], x['rank'], x['extra']] for d, x in yr(v, y).items()}
                old = gold['%s|%d' % (v, y)]
                if y == 2026 and 'FSSP' in v:
                    # the one intended change: Chair of St. Peter (FSSP, I class) moves Feb 22 -> Feb 23, 2026
                    for d in ('02-22', '02-23'):
                        cur.pop(d); old.pop(d)
                self.assertEqual(set(cur), set(old), '%s %d date coverage changed' % (v, y))
                for day in sorted(old):
                    with self.subTest(calendar=v, year=y, day=day):
                        before, after = compare_golden_ordo_row(day, old[day], cur[day])
                        self.assertEqual(after, before)


class NoUsaInCanada(unittest.TestCase):
    USA_KAL = n.read_kalendar('USA1960')

    def test_canadian_chains_do_not_inherit_usa(self):
        rows = n.read_data_txt()
        cvs = canadian_versions(rows)
        self.assertTrue(len(cvs) >= 10)
        for v in cvs:
            anc = ancestors(v, rows)
            self.assertNotIn('Rubrics 1960 - FSSP USA', anc, v)
            self.assertNotIn('Rubrics 1960 - USA 1960', anc, v)
            self.assertFalse(any(rows[a][1] == 'USA1960' for a in anc), v)

    def test_no_usa_feast_in_any_canadian_calendar(self):
        rows = n.read_data_txt()
        banned_titles = ['Petri Claver', 'Isaaci Jogues', 'Isidori Agricolae', 'Cabrini', 'Seton',
                         'Neumann', 'Pro Pace']
        ca_kal_dates = {}
        for v in canadian_versions(rows):
            # entries a Canadian layer defines itself are allowed (except the USA texts)
            for a in ancestors(v, rows):
                if rows[a][1].startswith(('Dio', 'Site', 'CAN')):
                    for d, f in n.read_kalendar(rows[a][1]).items():
                        ca_kal_dates.setdefault(v, set()).add(d)
            for y in YEARS:
                days = yr(v, y)
                base = yr('Rubrics 1960 - FSSP', y)
                for d, x in days.items():
                    txt = x['title'] + ' ' + x['extra']
                    for b in banned_titles:
                        self.assertNotIn(b, txt, '%s %d %s shows USA feast' % (v, y, d))
                # explicit dates
                for d in ('01-04', '01-05', '01-22', '09-09', '11-13', '10-25'):
                    if d in ca_kal_dates.get(v, ()):
                        continue
                    self.assertEqual(days[d]['title'], base[d]['title'], '%s %d %s' % (v, y, d))
                # Sep 26: universal 1960 day, not the USA martyrs (Canada form is pending)
                if '09-26' not in ca_kal_dates.get(v, ()):
                    self.assertEqual(days['09-26']['title'], base['09-26']['title'], '%s %d 09-26' % (v, y))

    def test_every_usa1960_entry_absent_from_canada(self):
        rows = n.read_data_txt()
        for v in canadian_versions(rows):
            for a in ancestors(v, rows):
                self.assertNotEqual(rows[a][1], 'USA1960')
        # Dec 12 lives independently in CAN1960
        self.assertEqual(n.read_kalendar('CAN1960').get('12-12'), '12-12np')
        self.assertEqual(set(n.read_kalendar('CAN1960')), {'12-12'})

    def test_can1960_dec12_is_iii_class(self):
        d = yr('Rubrics 1960 - FSSP Canada', 2026)['12-12']
        self.assertEqual(d['rank'], 'III. classis', d)


class SitesRender(unittest.TestCase):
    def test_every_generated_version_renders_full_years_and_is_recognised(self):
        man = json.load(open(os.path.join(n.ROOT, 'fssp/generated_manifest.json')))
        rows = n.read_data_txt()
        dialog = open(os.path.join(n.ROOT, 'web/www/horas/horas.dialog'), encoding='utf-8').read()
        extra_path = os.path.join(n.ROOT, 'web/www/horas/horas.particular.versions')
        if os.path.isfile(extra_path):
            dialog += '\n' + open(extra_path, encoding='utf-8').read()
        for v in man['versions']:
            self.assertIn(v, dialog, v + ' missing from horas.dialog [versions]')
            self.assertIn(v, rows)
            for y in YEARS:
                days = yr(v, y)
                self.assertEqual(len(days), 365, '%s %d' % (v, y))


class OrdoSpotChecks(unittest.TestCase):
    def rank(self, v, y, d):
        x = yr(v, y)[d]
        return x['title'], x['rank']

    def test_sacramento_legacy_chain(self):
        # sacramento-st-stephen is held back as an open question; the legacy calendar covers it
        v = 'Rubrics 1960 - Sacramento'
        self.assertEqual(self.rank(v, 2026, '12-12')[1], 'I. classis')
        self.assertEqual(self.rank(v, 2026, '03-17')[1], 'I. classis')

    def test_guadalajara_legacy_chain(self):
        v = 'Rubrics 1960 - Guadalajara'
        for d, title in (('08-30', 'Ros'), ('10-12', 'Zapopan'),
                         ('10-22', 'Dedicationis'), ('12-12', 'Guadalupe')):
            name, rank = self.rank(v, 2026, d)
            self.assertIn(title, name)
            self.assertEqual(rank, 'I. classis')
        # Mexican calendar inherits FSSP but never USA.
        self.assertEqual(self.rank(v, 2026, '03-07')[1], 'II. classis')
        for d in ('09-09', '09-26', '10-25', '11-13'):
            self.assertEqual(self.rank(v, 2026, d),
                             self.rank('Rubrics 1960 - FSSP', 2026, d))

    def test_indianapolis(self):
        v = 'Rubrics 1960 - Archdiocese of Indianapolis'
        self.assertEqual(self.rank(v, 2026, '12-21')[1], 'I. classis')
        self.assertIn('Dedicationis', self.rank(v, 2026, '12-21')[0])
        t, r = self.rank(v, 2026, '12-22')
        self.assertEqual(r, 'II. classis')
        self.assertIn('Thomæ', t)

    def test_fort_wayne_dedication_dec9(self):
        v = 'Rubrics 1960 - Diocese of Fort Wayne-South Bend'
        t, r = self.rank(v, 2026, '12-09')
        self.assertIn('Dedicationis', t)
        self.assertEqual(r, 'I. classis')
        self.assertNotIn('Dedicationis', self.rank(v, 2026, '12-08')[0])

    def test_charles_borromeo_only_in_seminary(self):
        man = json.load(open(os.path.join(n.ROOT, 'fssp/generated_manifest.json')))
        for v in man['versions']:
            t, r = self.rank(v, 2026, '11-04')
            if 'Denton' in v:
                self.assertEqual(r, 'I. classis', v)
                self.assertIn('Caroli', t)
            else:
                self.assertNotEqual(r, 'I. classis', '%s has Nov 4 as I class' % v)

    def test_olgs_propers_in_both_calendar_options(self):
        for v in ('Rubrics 1960 - OLG Seminary',
                  'Rubrics 1960 - Our Lady of Guadalupe Seminary Denton NE'):
            for y in YEARS:
                for date, title in (('01-18', 'Dedicationis Capellæ'), ('11-04', 'Caroli')):
                    t, r = self.rank(v, y, date)
                    self.assertIn(title, t, (v, y, date))
                    self.assertEqual(r, 'I. classis', (v, y, date))

    def test_canada_sites_have_no_usa_feast_on_key_dates(self):
        rows = n.read_data_txt()
        for v in canadian_versions(rows):
            for d in ('01-04', '01-05', '09-09', '11-13'):
                t = yr(v, 2026)[d]['title']
                for b in ('Seton', 'Neumann', 'Claver', 'Cabrini'):
                    self.assertNotIn(b, t)

    def test_chair_of_peter_2026_transferred_to_feb_23(self):
        for v in ('Rubrics 1960 - FSSP', 'Rubrics 1960 - FSSP USA', 'Rubrics 1960 - FSSP Canada'):
            d = yr(v, 2026)
            self.assertIn('Cathedra', d['02-23']['title'], v)
            self.assertEqual(d['02-23']['rank'], 'I. classis')
            self.assertNotIn('Cathedra', d['02-22']['title'])
        self.assertIn('Cathedra', yr('Rubrics 1960 - FSSP', 2027)['02-22']['title'])

    def test_fssp_layer_items(self):
        k = n.read_kalendar('FSSP')
        self.assertEqual(set(k), {'02-22', '03-07', '08-01'})
        self.assertEqual(yr('Rubrics 1960 - FSSP', 2027)['02-22']['rank'], 'I. classis')
        self.assertEqual(yr('Rubrics 1960 - FSSP', 2026)['03-07']['rank'], 'II. classis')
        self.assertEqual(yr('Rubrics 1960 - FSSP', 2026)['08-01']['rank'], 'III. classis')


class ElPasoGuadalupe(unittest.TestCase):
    """El Paso keeps Guadalupe as a I-class feast, using the existing 12-12s office."""

    DIOCESE = 'Rubrics 1960 - Diocese of El Paso'
    PARISH = 'Rubrics 1960 - Immaculate Conception Church El Paso TX'
    COLLECT = 'singulári patrocínio'

    def test_kalendar_and_yaml_keep_patrick_and_dedication(self):
        k = n.read_kalendar('DioElPaso')
        self.assertEqual(k['12-12'], '12-12s')
        self.assertEqual(k['03-17'], '03-17nl1')
        self.assertEqual(k['11-29'], '11-29ndc')
        yaml = n.load_yaml()
        elpaso = next(d for d in yaml['dioceses'] if d['id'] == 'el-paso')
        titles = {f['date']: f for f in elpaso['feasts']}
        self.assertEqual(titles['03-17']['kind'], 'patron_principal')
        self.assertIn('Principal Patron', titles['03-17']['title'])
        self.assertEqual(titles['11-29']['kind'], 'dedication_cathedral')
        self.assertEqual(titles['12-12']['rank'], 'I')
        self.assertEqual(titles['12-12']['kind'], 'other')
        self.assertNotIn('Principal Patron', titles['12-12']['title'])
        self.assertEqual(n.read_kalendar('SiteElPasoImmaculateConception'), {})

    def test_rank_and_2027_transfer(self):
        for v in (self.DIOCESE, self.PARISH):
            self.assertEqual(yr(v, 2026)['12-12']['rank'], 'I. classis', v)
            self.assertIn('Guadalupe', yr(v, 2026)['12-12']['title'])
            self.assertEqual(yr(v, 2026)['03-17']['rank'], 'I. classis')
            self.assertIn('Patric', yr(v, 2026)['03-17']['title'])
            self.assertIn('Dedicationis', yr(v, 2026)['12-01']['title'])
            self.assertEqual(yr(v, 2026)['12-01']['rank'], 'I. classis')
            # 2027: Advent III Sunday impedes the I-class feast; RG 1960 n. 96
            # transfers it to the next day that is not I or II class (13 Dec).
            self.assertIn('Dominica III Adventus', yr(v, 2027)['12-12']['title'])
            self.assertIn('Guadalupe', yr(v, 2027)['12-13']['title'])
            self.assertEqual(yr(v, 2027)['12-13']['rank'], 'I. classis')
            self.assertNotIn('Luci', yr(v, 2027)['12-13']['title'])
            self.assertEqual(yr(v, 2028)['12-12']['rank'], 'I. classis')
            self.assertIn('Guadalupe', yr(v, 2028)['12-12']['title'])
            self.assertIn('Dedicationis', yr(v, 2027)['11-29']['title'])
        # Neighbouring and national calendars stay as they were.
        self.assertEqual(yr('Rubrics 1960 - FSSP USA', 2026)['12-12']['rank'], 'III. classis')
        self.assertEqual(yr('Rubrics 1960 - Diocese of Fort Worth', 2026)['12-12']['rank'], 'III. classis')
        self.assertEqual(yr('Rubrics 1960 - Archdiocese of Oklahoma City', 2026)['12-12']['rank'], 'II. classis')
        self.assertEqual(yr('Rubrics 1960 - Diocese of Dallas', 2026)['12-12']['rank'], 'I. classis')
        self.assertIn('Luci', yr('Rubrics 1960 - FSSP USA', 2027)['12-13']['title'])

    def test_office_and_mass(self):
        for v in (self.DIOCESE, self.PARISH):
            eve = _office(v, '12-11-2026', 'prayVesperae')
            self.assertIn('Guadalupe', eve)
            self.assertIn('I. classis', eve)
            self.assertIn('Quæ est ista', eve)
            matins = _office(v, '12-12-2026', 'prayMatutinum')
            self.assertIn('I. classis', matins)
            for lectio in range(1, 10):
                self.assertIn('Lectio %d' % lectio, matins)
            self.assertIn('Elégi et sanctificávi', matins)
            for cmd in ('prayLaudes', 'prayPrima', 'prayTertia', 'praySexta', 'prayNona',
                        'prayVesperae', 'prayCompletorium'):
                text = _office(v, '12-12-2026', cmd)
                self.assertIn('Guadalupe', text, cmd)
                self.assertIn('I. classis', text, cmd)
            self.assertIn(self.COLLECT, _office(v, '12-12-2026', 'prayLaudes'))
            mass = _office(v, '12-12-2026', 'praySanctaMissa', 'missa/missa.pl')
            self.assertIn('Guadalupe', mass)
            self.assertIn('I. classis', mass)
            self.assertIn(self.COLLECT, mass)
            # 2027 Sunday is Advent III; the transferred feast is kept on Monday.
            sunday = _office(v, '12-12-2027', 'prayLaudes')
            self.assertIn('Dominica III Adventus', sunday)
            self.assertNotIn(self.COLLECT, sunday)
            monday_matins = _office(v, '12-13-2027', 'prayMatutinum')
            self.assertIn('Guadalupe', monday_matins)
            self.assertIn('I. classis', monday_matins)
            for lectio in range(1, 10):
                self.assertIn('Lectio %d' % lectio, monday_matins)
            monday_lauds = _office(v, '12-13-2027', 'prayLaudes')
            self.assertIn(self.COLLECT, monday_lauds)
            self.assertNotIn('Luciæ', monday_lauds)
            monday_mass = _office(v, '12-13-2027', 'praySanctaMissa', 'missa/missa.pl')
            self.assertIn('I. classis', monday_mass)
            self.assertIn(self.COLLECT, monday_mass)
            self.assertIn(self.COLLECT, _office(v, '12-12-2028', 'prayLaudes'))
            self.assertIn('I. classis', _office(v, '12-12-2028', 'praySanctaMissa', 'missa/missa.pl'))


class LocalFeastsWin(unittest.TestCase):
    """Every I-class local entry wins on its date, or has been transferred (2026, 2027)."""

    def test_local_i_class_feasts(self):
        import check
        rows = n.read_data_txt()
        man = json.load(open(os.path.join(n.ROOT, 'fssp/generated_manifest.json')))
        tr = json.load(open(os.path.join(n.ROOT, 'fssp/transfers_report.json')))
        moved = {(v, y, d) for v, y, d, *_ in tr['transferred']}
        ii = {(v, y, d) for v, y, d, *_ in tr['ii_class_impeded_not_transferred']}
        ii |= {(v, y, d) for v, y, d, *_ in tr['failed']}   # no free day before year end; listed in the report
        for v in man['versions']:
            if not rows[v][1].startswith(('Dio', 'Site')):
                continue
            for y in YEARS:
                for b in check.check(v, y, rows):
                    if b['layer'] != v:
                        continue   # reported under the owning layer
                    k = (v, y, b['date'])
                    self.assertTrue(k in moved or k in ii, 'unexplained: %s' % (k,) + str(b))


class QuincyDedication(unittest.TestCase):
    """Dec 2 at Quincy is the Common of the Dedication, not St. Bibiana."""

    def test_office_file_is_the_common_only(self):
        with open(os.path.join(n.SANCTI, '12-02q.txt'), encoding='utf-8') as fh:
            text = fh.read()
        self.assertFalse(text.lstrip().startswith('@'), text[:40])
        self.assertNotIn('@Sancti/12-02', text)
        self.assertIn('ex C8;', text)
        self.assertNotIn('[Oratio]', text)
        self.assertNotIn('[Lectio4]', text)
        with open(os.path.join(n.TAB, 'Kalendaria', 'Quincy.txt'), encoding='utf-8') as fh:
            line = [l for l in fh if l.startswith('12-02=')][0]
        self.assertEqual(line.split('=')[1], '12-02q')

    def test_hours_use_c8_and_omit_bibiana(self):
        import urllib.parse, html as htmlmod
        checks = (
            ('horas/officium.pl', '12-01-2026', 'prayVesperae', False),  # 1st Vespers
            ('horas/officium.pl', '12-02-2026', 'prayMatutinum', True),
            ('horas/officium.pl', '12-02-2026', 'prayLaudes', False),
            ('horas/officium.pl', '12-02-2026', 'prayTertia', False),
            ('horas/officium.pl', '12-02-2026', 'prayVesperae', False),
            ('missa/missa.pl', '12-02-2026', 'praySancta Missa', False),
        )
        for script, mdy, command, lesson in checks:
            q = urllib.parse.urlencode({
                'date': mdy, 'version': 'Rubrics 1960 - Quincy', 'lang2': 'Latin', 'command': command})
            out = subprocess.run(
                ['docker', 'exec', render.CONTAINER, 'curl', '-s',
                 'http://localhost:8080/cgi-bin/%s?%s' % (script, q)],
                capture_output=True, text=True, check=True).stdout
            text = htmlmod.unescape(re.sub(r'<[^>]+>', '\n', out))
            self.assertIn('síngulos annos', text, '%s %s collect' % (mdy, command))
            if lesson:
                # The drop-cap splits the first letter off the lesson incipit.
                self.assertIn('altáris vel templi festivitátem', text, '%s lesson 4' % mdy)
                self.assertIn('Sermo sancti Augustini', text)
                self.assertNotIn('Bibiana virgo', text)
            self.assertNotIn('Bibián', text, '%s %s' % (mdy, command))


class DedicationDoesNotInheritTheSaint(unittest.TestCase):
    """No dedication office may @-include the saint who happens to fall that day."""

    def test_dedication_files_do_not_include_a_sancti_file(self):
        horas = os.path.join(n.ROOT, 'web/www/horas')
        bad = []
        for dirpath, _, files in os.walk(horas):
            # Fork-specific dedication texts live directly in each language's Sancti directory.
            # Upstream nested regional calendars have their own rules.
            if os.path.relpath(dirpath, horas).count(os.sep) != 1 or os.path.basename(dirpath) != 'Sancti':
                continue
            for fn in files:
                if not fn.endswith('.txt'):
                    continue
                path = os.path.join(dirpath, fn)
                with open(path, encoding='utf-8', errors='replace') as fh:
                    text = fh.read()
                if 'Dedicationis Ecclesi' not in text:
                    continue
                incs = re.findall(r'^@Sancti/\S+', text, re.M)
                if incs:
                    bad.append('%s: %s' % (os.path.relpath(path, n.ROOT), ', '.join(incs)))
        self.assertEqual(bad, [])



# Incipit of the C8 collect for the anniversary (not the day of consecration).
C8_ANNIVERSARY = 'síngulos annos'
BIBIANA_MARKS = ('Bibián', 'Bibiana', 'Bibianæ', 'largítor bonórum')


def dedication_basenames():
    """Latin offices that are a I-class anniversary of a dedication (ex C8)."""
    out = []
    for fn in sorted(os.listdir(n.SANCTI)):
        if not fn.endswith('.txt'):
            continue
        with open(os.path.join(n.SANCTI, fn), encoding='utf-8') as fh:
            text = fh.read()
        if 'Duplex I classis' in text and 'ex C8' in text:
            out.append((fn[:-4], text))
    return out


def _office(version, mdy, command, script='horas/officium.pl', lang2='Latin', **extra):
    import urllib.parse, html as htmlmod
    q = urllib.parse.urlencode({'date': mdy, 'version': version, 'lang2': lang2, 'command': command, **extra})
    out = subprocess.run(
        ['docker', 'exec', render.CONTAINER, 'curl', '-s',
         'http://localhost:8080/cgi-bin/%s?%s' % (script, q)],
        capture_output=True, text=True, check=True).stdout
    return htmlmod.unescape(re.sub(r'<[^>]+>', '\n', out))


class MassRenders(unittest.TestCase):
    def test_ascension_vigil_yields_to_second_class_local_feast(self):
        cases = (
            ('Archdiocese of Cincinnati', '05-13-2026', r'S\. Roberti Bellarmino Episcopi Confessoris et Ecclesiæ Doctoris'),
            ('Guadalajara', '05-16-2012', r'S\. Joannis Nepomucéni Martyris'),
        )
        for calendar, date, feast in cases:
            with self.subTest(calendar=calendar, date=date):
                rendered = _office('Rubrics 1960 - ' + calendar, date, 'praySanctaMissa', 'missa/missa.pl', content=1, votive='')
                self.assertRegex(rendered, feast + r'\s+II\. classis')
                self.assertRegex(' '.join(rendered.split()), r'Commemoratio\s+In Vigilia Ascensionis\s+D\s*eus, a quo bona cuncta procédunt')

    def test_ascension_vigil_still_precedes_third_class_feast(self):
        rendered = _office('Rubrics 1960 - 1960', '05-13-2026', 'praySanctaMissa', 'missa/missa.pl', content=1, votive='')
        self.assertRegex(rendered, r'In Vigilia Ascensionis\s+II\. classis')

    def test_english_mass_qui_tecum_uses_third_person(self):
        rendered = _office('Rubrics 1960 - Sacramento', '10-25-2026', 'praySanctaMissa', 'missa/missa.pl', 'English', content=1, votive='')
        rendered = ' '.join(rendered.split())
        self.assertRegex(rendered, r'W\s*ho liveth and reigneth with thee')
        self.assertNotRegex(rendered, r'W\s*ho livest and reignest with thee')


class DedicationSources(unittest.TestCase):
    """Dedication anniversaries are the Common of the Dedication, with no saint tail."""

    def test_offices_do_not_inherit_the_day_saint(self):
        found = dedication_basenames()
        self.assertGreater(len(found), 40)
        for name, text in found:
            head = text.split('[Officium]')[0]
            self.assertNotIn('@', head, '%s inherits another office' % name)
            self.assertIn('ex C8;', text, name)
            self.assertNotIn('[Oratio]', text, '%s supplies its own collect' % name)
            for mark in BIBIANA_MARKS:
                self.assertNotIn(mark, text, name)

    def test_kalendar_and_transfer_lines_have_no_saint_tail(self):
        names = {name for name, _ in dedication_basenames()}
        bad = []
        for dirpath, _, files in os.walk(n.TAB):
            for fn in files:
                if not fn.endswith('.txt'):
                    continue
                path = os.path.join(dirpath, fn)
                with open(path, encoding='utf-8') as fh:
                    lines = list(enumerate(fh, 1))
                for i, line in lines:
                    if line.startswith('#') or '~' not in line:
                        continue
                    m = re.match(r'(?:\d\d-\d\d)=([^;\n=]+)', line)
                    if not m:
                        continue
                    parts = m.group(1).split('~')
                    if parts[0] in names and len(parts) > 1:
                        bad.append('%s:%d %s' % (os.path.relpath(path, n.ROOT), i, line.strip()))
        self.assertEqual(bad, [], 'dedication lines still commemorate a saint:\n' + '\n'.join(bad))


class DedicationRenders(unittest.TestCase):
    """The engine says the C8 collect and does not commemorate the occurring saint."""

    def assert_c8(self, version, mdy, command, script='horas/officium.pl', lang2='Latin'):
        text = _office(version, mdy, command, script, lang2)
        self.assertIn(C8_ANNIVERSARY if lang2 == 'Latin' else 'every year', text,
                      '%s %s %s missing the dedication collect' % (version, mdy, command))
        for mark in BIBIANA_MARKS:
            self.assertNotIn(mark, text, '%s %s %s still has %s' % (version, mdy, command, mark))
        return text

    def test_quincy_hours_and_mass(self):
        v = 'Rubrics 1960 - Quincy'
        # 1st Vespers, said on the eve
        eve = self.assert_c8(v, '12-01-2026', 'prayVesperae')
        self.assertIn('Vespera de sequenti', eve)
        self.assertIn('nihil de præcedenti', eve)
        self.assertNotRegex(eve, r'Commemoratio:.*Bibi')
        for cmd in ('prayLaudes', 'prayTertia', 'praySexta', 'prayNona', 'prayVesperae'):
            self.assert_c8(v, '12-02-2026', cmd)
        # Matins and Prime take the C8 antiphons. Prime keeps its own collect
        # (Breviary 1960, n. 248); the feast collect is not said at Prime.
        for cmd in ('prayMatutinum', 'prayPrima'):
            text = _office(v, '12-02-2026', cmd)
            self.assertIn('Domum tuam, Dómine', text, cmd)
            for mark in BIBIANA_MARKS:
                self.assertNotIn(mark, text, cmd)
        self.assert_c8(v, '12-02-2026', 'prayLaudes', lang2='English')
        self.assert_c8(v, '12-02-2026', 'praySancta Missa', script='missa/missa.pl')
        # St. Rose of Lima, Quincy, inherits the Springfield diocese dedication (12-02ndc).
        rose = 'Rubrics 1960 - St. Rose of Lima Parish Quincy IL'
        self.assert_c8(rose, '12-01-2026', 'prayVesperae')
        matins = self.assert_c8(rose, '12-02-2026', 'prayMatutinum')
        self.assertIn('altáris vel templi festivitátem', matins)
        self.assertIn('Sermo sancti Augustini', matins)
        self.assert_c8(rose, '12-02-2026', 'prayLaudes')
        self.assert_c8(rose, '12-02-2026', 'prayVesperae')
        self.assert_c8(rose, '12-02-2026', 'praySancta Missa', script='missa/missa.pl')
        day = yr(v, 2026)['12-02']
        self.assertIn('Dedicationis', day['title'])
        self.assertEqual(day['rank'], 'I. classis')
        for mark in ('Bibián', 'Bibian'):
            self.assertNotIn(mark, day['extra'])
        # Advent feria remains: it is a privileged commemoration (RG 1960 n. 108e).
        self.assertIn('Advent', day['extra'])

    def test_olgs_chapel_dedication_and_patron(self):
        for v in ('Rubrics 1960 - OLG Seminary',
                  'Rubrics 1960 - Our Lady of Guadalupe Seminary Denton NE'):
            for date, cmd, script in (
                    ('01-17-2027', 'prayVesperae', 'horas/officium.pl'),
                    ('01-18-2027', 'prayLaudes', 'horas/officium.pl'),
                    ('01-18-2027', 'praySanctaMissa', 'missa/missa.pl')):
                text = self.assert_c8(v, date, cmd, script)
                self.assertNotRegex(text, r'Prisc[æaá]')
            for date, cmd, script in (
                    ('11-03-2026', 'prayVesperae', 'horas/officium.pl'),
                    ('11-04-2026', 'prayLaudes', 'horas/officium.pl'),
                    ('11-04-2026', 'praySanctaMissa', 'missa/missa.pl')):
                text = _office(v, date, cmd, script)
                self.assertRegex(' '.join(text.split()), r'sancti C[áa]r[óo]li')
            matins = _office(v, '11-04-2026', 'prayMatutinum')
            self.assertIn('Borromæórum família natus', ' '.join(matins.split()))

    def test_other_dedications_omit_the_saint(self):
        # Baltimore cathedral, 15 Nov: St. Albert the Great is III class and is not commemorated.
        v = 'Rubrics 1960 - Baltimore'
        self.assert_c8(v, '11-15-2026', 'prayLaudes')
        extra = yr(v, 2026)['11-15']['extra']
        self.assertNotIn('Albert', extra)

    def test_sacramento_cathedral_dedication_stays_on_30_june(self):
        # The office stays on the real anniversary, 30 June (a fixed Kalendar line); a Sunday
        # observance is only an external solemnity, not a transfer of the office
        # (docs/sacramento-cathedral-dedication.md).  The Sunday-nearest-30-June Transfer lines
        # (`;;Sacramento`) were removed; see that file to restore them.
        # https://github.com/horacanonica/divinum-officium-FSSP-NorthAmerica/pull/16
        sac = 'Rubrics 1960 - Sacramento'
        for y in (2025, 2026, 2027, 2028, 2029, 2030):
            days = yr(sac, y)
            self.assertIn('Sacramentensis', days['06-30']['title'], y)
            self.assertEqual(days['06-30']['rank'], 'I. classis', y)
            # I class: the ordinary III-class commemoration of St. Paul is omitted (RG 1960 n. 111 a)
            self.assertNotIn('Pauli', days['06-30']['extra'], y)
            elsewhere = [d for d, x in days.items() if d != '06-30' and 'Sacramentensis' in x['title']]
            self.assertEqual(elsewhere, [], '%d: dedication also placed on %s' % (y, elsewhere))
        # 2026: Tuesday 30 June is the dedication office, ex C8, no saint tail ...
        for cmd in ('prayMatutinum', 'prayLaudes'):
            self.assert_c8(sac, '06-30-2026', cmd)
        self.assert_c8(sac, '06-30-2026', 'praySancta Missa', script='missa/missa.pl')
        # Vespers: the 30 June evening Vespers are those of 1 July (Precious Blood, a Feast of the
        # Lord, I class); the dedication office has no second Vespers.  On 29 June the Vespers are of
        # Ss. Peter and Paul with a commemoration of the dedication (engine behaviour, recorded in the docs).
        vday = yr(sac, 2026)['06-30']['extra']
        self.assertRegex(vday, r'(?:Vespera de sequenti|Vesp\. de seq\.)')
        self.assertRegex(vday, r'(?:nihil de præcedenti|nihil de præc\.)')
        evening = _office(sac, '06-30-2026', 'prayVesperae')
        self.assertIn('Pretiosissimi Sanguinis', evening)
        self.assertNotIn('Sacramentensis', evening)
        self.assertIn('Sacramentensis', _office(sac, '06-29-2026', 'prayVesperae'))
        # ... and Sunday 28 June (formerly the transferred office) is the ordinary Sunday.
        sunday = yr(sac, 2026)['06-28']
        self.assertEqual(sunday['title'], 'Dominica V Post Pentecosten')
        self.assertNotIn('Sacramentensis', sunday['title'] + sunday['extra'])
        self.assertNotIn('Sacramentensis', _office(sac, '06-28-2026', 'prayLaudes'))
        # Sunday 30 June 2030: the I-class dedication still takes the day from the Sunday.
        self.assertIn('Sacramentensis', yr(sac, 2030)['06-30']['title'])
        # The parent calendars are untouched.
        self.assertNotIn('Sacramentensis', ' '.join(x['title'] for x in yr('Rubrics 1960 - FSSP USA', 2026).values()))


if __name__ == '__main__':
    if '--update-golden' in sys.argv:
        gold = {}
        for v in USA_CHAIN:
            for y in YEARS:
                gold['%s|%d' % (v, y)] = {d: [x['title'], x['rank'], x['extra']] for d, x in render.year(v, y).items()}
        json.dump(gold, open(GOLDEN, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('golden written')
    else:
        unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:]])
