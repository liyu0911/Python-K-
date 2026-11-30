import copy
import unittest

import analysis
from calculator import calculate_product

PRODUCT = calculate_product({
    'productName': '無線耳機',
    'platforms': [
        {'name': 'Shopee', 'price': 800, 'currency': 'TWD', 'exchange_rate': 1, 'shipping': 60, 'fee': 0, 'discount': 50},
        {'name': 'Taobao', 'price': 150, 'currency': 'CNY', 'exchange_rate': 4.5, 'shipping': 100, 'fee': 20, 'discount': 30},
        {'name': 'momo', 'price': 850, 'fee': 0},
    ]})  # totals: 810 / 765 / 850


def rec(t, name, *totals):
    return {'productName': name, 'updatedAt': t,
            'platforms': [{'name': f'P{i}', 'total': x} for i, x in enumerate(totals)]}


class AnalysisTests(unittest.TestCase):
    def test_ranking(self):
        r = analysis.rank_platforms(PRODUCT['platforms'])
        self.assertEqual([p['name'] for p in r], ['Taobao', 'Shopee', 'momo'])
        self.assertEqual([p['rank'] for p in r], [1, 2, 3])
        self.assertEqual(r[1]['diff_from_lowest'], 45.0)
        self.assertEqual(r[1]['pct_over_lowest'], 5.88)

    def test_no_mutation(self):
        before = copy.deepcopy(PRODUCT)
        analysis.analyze_all(PRODUCT, [], 800)
        self.assertEqual(before, PRODUCT)

    def test_ties_share_rank(self):
        r = analysis.rank_platforms([{'name': 'A', 'total': 100}, {'name': 'B', 'total': 100}, {'name': 'C', 'total': 120}])
        self.assertEqual([p['rank'] for p in r], [1, 1, 3])
        self.assertEqual(analysis.analyze_product({'productName': 'x', 'platforms': [
            {'name': 'A', 'total': 100}, {'name': 'B', 'total': 100}]})['tied_lowest'], ['A', 'B'])

    def test_summary(self):
        a = analysis.analyze_product(PRODUCT)
        self.assertEqual(a['lowest']['name'], 'Taobao')
        self.assertEqual(a['highest']['name'], 'momo')
        self.assertEqual(a['price_gap'], 85.0)
        self.assertEqual(a['price_gap_pct'], 10.0)
        self.assertEqual(a['average'], 808.33)
        self.assertNotIn('budget', a)

    def test_budget(self):
        b = analysis.analyze_product(PRODUCT, 800)['budget']
        self.assertTrue(b['within'])
        self.assertEqual(b['gap'], 35.0)
        self.assertEqual(b['affordable_platforms'], ['Taobao'])
        b = analysis.analyze_product(PRODUCT, 700)['budget']
        self.assertFalse(b['within'])
        self.assertEqual(b['gap'], -65.0)
        self.assertEqual(b['affordable_platforms'], [])
        self.assertTrue(analysis.check_budget(765, 765)['within'])

    def test_bad_input(self):
        for bad in (None, [], {'productName': '', 'platforms': []}, {'productName': 'x', 'platforms': []},
                    {'productName': 'x', 'platforms': [{'name': 'A'}]},
                    {'productName': 'x', 'platforms': [{'name': 'A', 'total': -1}]},
                    {'productName': 'x', 'platforms': [{'name': 'A', 'total': 'abc'}]}):
            with self.assertRaises(ValueError):
                analysis.analyze_product(bad)
        for bad_target in (-1, 'a', True, float('nan')):
            with self.assertRaises(ValueError):
                analysis.analyze_product(PRODUCT, bad_target)

    def test_history(self):
        records = [rec('2026-11-03T10:00:00Z', '無線耳機', 900, 820),
                   rec('2026-11-01T10:00:00Z', '無線耳機', 800, 790),
                   rec('2026-11-02T10:00:00Z', '其他商品', 1),
                   rec('2026-11-05T10:00:00Z', ' 無線耳機 ', 790, 900)]
        h = analysis.analyze_history(records, '無線耳機')
        self.assertEqual([s['lowest_total'] for s in h['series']], [790, 820, 790])
        self.assertEqual(h['historical_low']['time'], '2026-11-05T10:00:00Z')  # 同價取最新
        self.assertEqual(h['change_from_previous'], -30.0)
        self.assertEqual(h['average'], 800.0)
        self.assertEqual(analysis.analyze_history(records, '不存在'), {'has_history': False})
        self.assertEqual(analysis.analyze_history([], 'x'), {'has_history': False})

    def test_compare_with_history(self):
        h = analysis.analyze_history([rec('2026-11-01T00:00:00Z', 'a', 800, 900)], 'a')
        self.assertEqual(analysis.compare_with_history(780, h)['status'], 'new_low')
        self.assertEqual(analysis.compare_with_history(800, h)['status'], 'equal_low')
        c = analysis.compare_with_history(840, h)
        self.assertEqual((c['status'], c['diff_from_low'], c['pct_above_low']), ('above_low', 40.0, 5.0))
        self.assertEqual(analysis.compare_with_history(800, {'has_history': False})['status'], 'no_history')

    def test_analyze_all(self):
        r = analysis.analyze_all(PRODUCT, [rec('2026-11-01T00:00:00Z', '無線耳機', 800)], 780)
        self.assertEqual(r['vs_history']['status'], 'new_low')
        self.assertTrue(r['budget']['within'])
        self.assertEqual(analysis.analyze_all(PRODUCT)['vs_history']['status'], 'no_history')

    def test_malformed_history_is_skipped(self):
        records = [{'productName': 'a', 'updatedAt': '2026-11-01T00:00:00Z', 'platforms': []},
                   {'productName': 'a', 'updatedAt': '2026-11-02T00:00:00Z', 'platforms': [{'name': 'X', 'total': True}]},
                   'junk']
        self.assertEqual(analysis.analyze_history(records, 'a'), {'has_history': False})


if __name__ == '__main__':
    unittest.main(verbosity=2)
