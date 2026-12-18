import datetime as dt
import unittest
from unittest.mock import patch

import check_public_engine as smoke


def fixture(year, missing=None, repeat=None):
    lines = ["<H1>Rubrics 1960 - Sacramento</H1>"]
    d = dt.date(year, 1, 1)
    while d.year == year:
        if d != missing:
            row = (
                f'<TR><TD><A HREF=# onclick="callbrevi(\'{d:%m-%d-%Y}\');">{d.day}</A>'
                "</TD><TD><B><FONT>Winner</FONT></B></TD><TD>Rank</TD></TR>"
            )
            lines.append(row)
            if d == repeat:
                lines.append(row)
        d += dt.timedelta(days=1)
    return "\n".join(lines)


class SmokeFixtureTests(unittest.TestCase):
    def run_fixture(self, input, year):
        with patch.object(smoke, "get", return_value=(input, "")):
            smoke.check_year("Rubrics 1960 - Sacramento", year)

    def test_standard_and_leap_year(self):
        for year in (2026, 2028):
            with self.subTest(year=year):
                self.run_fixture(fixture(year), year)

    def test_missing_leap_day_fails(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            self.run_fixture(fixture(2028, missing=dt.date(2028, 2, 29)), 2028)

    def test_duplicate_date_fails(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.run_fixture(fixture(2026, repeat=dt.date(2026, 12, 12)), 2026)

    def test_manifest_contains_key_scope(self):
        versions = smoke.versions()
        for name in ("Sacramento", "Guadalajara", "Quincy", "FSSP Canada", "FSSP USA"):
            self.assertIn("Rubrics 1960 - " + name, versions)
