import unittest

from verify_live import normalize_title_rank_separator, text_diff_record


class TestRankSeparatorDiagnostic(unittest.TestCase):
    def diagnostic(self, old, new):
        return text_diff_record('1960', '12-30-2022', 'Vespera', 'Latin', 'old', 'new', old, new)

    def test_reports_only_separator_when_complete_normalized_text_identical(self):
        old = 'Dominica ~ II. classis\nOratio'
        new = 'Dominica II. classis\nOratio'
        self.assertTrue(self.diagnostic(old, new).startswith('TEXT-RANK-SEPARATOR '))

    def test_reports_later_change_instead_of_masking_it_with_rank_separator(self):
        old = 'Dominica ~ II. classis\n' + ('Same line\n' * 40) + 'Oratio A'
        new = 'Dominica II. classis\n' + ('Same line\n' * 40) + 'Oratio B'
        text = self.diagnostic(old, new)
        self.assertTrue(text.startswith('TEXT '))
        self.assertIn('Oratio A', text)
        self.assertIn('Oratio B', text)

    def test_never_normalizes_a_rank_or_subsequent_text(self):
        old = 'Dominica ~ III. classis\nBody ~ II. classis'
        new = 'Dominica II. classis\nBody II. classis'
        self.assertTrue(self.diagnostic(old, new).startswith('TEXT '))
        self.assertTrue(normalize_title_rank_separator(old).endswith('Body ~ II. classis'))


if __name__ == '__main__':
    unittest.main()
