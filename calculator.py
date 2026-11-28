"""跨境網購成本計算模組。僅使用 Python 標準函式庫。"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import re


def _number(value, field):
    """防禦性檢查：避免不合法的數值進入計算。"""
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f'{field} 必須是有效數字')
    if isinstance(value, str) and not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', value.strip(), re.ASCII):
        raise ValueError(f'{field} 必須是有效數字')
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation as exc:
        raise ValueError(f'{field} 必須是有效數字') from exc
    if not number.is_finite() or number < 0 or number > Decimal('1e15'):
        raise ValueError(f'{field} 必須是 0 至 10^15 的有限數字')
    return number


def _money(value):
    """金額四捨五入至小數第二位。"""
    return value.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _optional(platform, key):
    value = platform.get(key, 0)
    return 0 if value is None or (isinstance(value, str) and not value.strip()) else value


def convert_currency(price, exchange_rate=1):
    """將商品原幣金額換算為臺幣，回傳兩位小數。"""
    p = _number(price, 'price')
    r = _number(exchange_rate, 'exchange_rate')
    if r <= 0:
        raise ValueError('匯率必須大於 0')
    with localcontext() as ctx:
        ctx.prec = 50
        return float(_money(p * r))


def calculate_total(price, exchange_rate=1, shipping=0, fee=0, discount=0):
    """計算單一平台臺幣成本。運費、費用、折扣皆以臺幣輸入。"""
    return _breakdown(price, exchange_rate, shipping, fee, discount)['total']


def _breakdown(price, exchange_rate, shipping, fee, discount):
    p = _number(price, 'price')
    r = _number(exchange_rate, 'exchange_rate')
    s = _number(shipping, 'shipping')
    f = _number(fee, 'fee')
    d = _number(discount, 'discount')
    if r <= 0:
        raise ValueError('匯率必須大於 0')
    with localcontext() as ctx:
        ctx.prec = 50
        converted = _money(p * r)
        s, f, d = map(_money, (s, f, d))
        subtotal = converted + s + f
        if d > subtotal:
            raise ValueError('折扣不可大於折扣前總成本')
        total = subtotal - d
        if subtotal > Decimal('1e12'):
            raise ValueError('折扣前總成本超出系統支援上限（NT$10^12）')
        return {'price_twd': float(converted), 'shipping': float(s),
                'fee': float(f), 'discount': float(d),
                'subtotal': float(subtotal), 'total': float(total)}


def calculate_platform(platform):
    """接收一筆已驗證的平台字典；保留名稱及原幣價格，不修改原資料。"""
    if not isinstance(platform, dict):
        raise ValueError('平台資料必須是字典')
    name = platform.get('name')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('平台名稱不可空白')
    currency = platform.get('currency', 'TWD')
    if not isinstance(currency, str) or not re.fullmatch(r'[A-Za-z]{3}', currency.strip()):
        raise ValueError('幣別須為三碼代號，例如 TWD、CNY、USD')
    currency = currency.strip().upper()
    rate = platform.get('exchange_rate', 1 if currency == 'TWD' else None)
    rate = _number(rate, 'exchange_rate')
    if currency == 'TWD' and rate != 1:
        raise ValueError('TWD 的匯率必須為 1；外幣請指定幣別')
    price = _number(platform.get('price'), 'price')
    detail = _breakdown(price, rate, *(_optional(platform, k) for k in ('shipping', 'fee', 'discount')))
    # total 是唯一的總成本欄位，覆蓋 Validation 的舊 total。
    return {'name': name.strip(), 'currency': currency, 'price': float(price),
            'exchange_rate': float(rate), **detail}


def calculate_all(platforms):
    """依輸入順序計算所有平台，不排序、不判斷預算。"""
    if not isinstance(platforms, list) or not platforms:
        raise ValueError('至少需要一筆平台資料')
    results = []
    for index, platform in enumerate(platforms, 1):
        try:
            results.append(calculate_platform(platform))
        except ValueError as exc:
            raise ValueError(f'第 {index} 個平台：{exc}') from exc
    return results


def calculate_product(data):
    """接收 Validation 成功後的 data，回傳完整商品成本資料。"""
    if not isinstance(data, dict):
        raise ValueError('商品資料必須是字典')
    name = data.get('productName')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('商品名稱不可空白')
    return {'productName': name.strip(), 'platforms': calculate_all(data.get('platforms'))}


if __name__ == '__main__':
    import json
    from pathlib import Path
    sample = Path(__file__).with_name('calculator_example.json')
    data = json.loads(sample.read_text(encoding='utf-8'))
    print(json.dumps(calculate_product(data), ensure_ascii=False, indent=2))
