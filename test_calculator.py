import unittest
from copy import deepcopy
from calculator import convert_currency, calculate_total, calculate_platform, calculate_all, calculate_product


class CalculatorTests(unittest.TestCase):
    def test_twd(self):
        self.assertEqual(calculate_total(800, 1, 60, 0, 50), 810)

    def test_cny(self):
        self.assertEqual(calculate_total(150, 4.5, 100, 20, 30), 765)

    def test_usd(self):
        self.assertEqual(calculate_total(20, 32, 100, 10, 0), 750)

    def test_rounding(self):
        self.assertEqual(convert_currency('1.005', 1), 1.01)
        self.assertEqual(calculate_total('0.1', 1, '0.2'), 0.3)

    def test_zero(self):
        self.assertEqual(calculate_total(0), 0)
        self.assertEqual(calculate_total(100, discount=100), 0)

    def test_legacy_format(self):
        self.assertEqual(calculate_platform({'name': 'A', 'price': 500, 'fee': 60})['total'], 560)

    def test_blank_optional(self):
        self.assertEqual(calculate_platform({'name': 'A', 'price': 500, 'fee': '', 'shipping': None})['total'], 500)

    def test_old_total_ignored(self):
        self.assertEqual(calculate_platform({'name': 'A', 'price': 100, 'total': 999})['total'], 100)

    def test_order_and_no_mutation(self):
        data = {'productName': '耳機', 'platforms': [{'name': 'A', 'price': 900}, {'name': 'B', 'price': 100}]}
        original = deepcopy(data)
        result = calculate_product(data)
        self.assertEqual([p['total'] for p in result['platforms']], [900, 100])
        self.assertEqual(data, original)

    def test_bad_numeric_values(self):
        for value in [-1, 'abc', float('nan'), float('inf'), True, None, '0x10']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                calculate_total(value)

    def test_zero_rate(self):
        with self.assertRaises(ValueError):
            calculate_total(100, 0)

    def test_missing_foreign_rate(self):
        with self.assertRaises(ValueError):
            calculate_platform({'name': 'A', 'price': 100, 'currency': 'CNY'})

    def test_wrong_twd_rate(self):
        with self.assertRaises(ValueError):
            calculate_platform({'name': 'A', 'price': 100, 'currency': 'TWD', 'exchange_rate': 4.5})

    def test_excessive_discount(self):
        with self.assertRaises(ValueError):
            calculate_total(100, discount=101)

    def test_empty_list(self):
        with self.assertRaises(ValueError):
            calculate_all([])

    def test_missing_name(self):
        with self.assertRaises(ValueError):
            calculate_platform({'price': 100})

    def test_error_index(self):
        with self.assertRaisesRegex(ValueError, '第 2 個平台'):
            calculate_all([{'name': 'A', 'price': 1}, {'name': 'B', 'price': -1}])

    def test_amount_limit(self):
        with self.assertRaises(ValueError):
            calculate_total(1e15, 2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
