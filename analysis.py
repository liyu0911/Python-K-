"""跨境網購比價分析模組。僅使用 Python 標準函式庫。

分工說明：
- calculator.calculate_product() 負責「算」：算出每個平台的臺幣 total，不排序、不判斷預算。
- analysis（本模組）負責「看」：排序、找最低/最高、價差、預算或目標價判斷、歷史低價與趨勢。
本模組不修改傳入的資料。
"""
from datetime import datetime


# ---------- 輸入檢查 ----------

def _check_number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f'{field} 必須是有效數字')
    if value != value or value in (float('inf'), float('-inf')) or value < 0:
        raise ValueError(f'{field} 必須是不小於 0 的有限數字')
    return float(value)


def _check_platforms(platforms):
    """確認 platforms 是 calculator 算完的結果（每筆都要有 name 與 total）。"""
    if not isinstance(platforms, list) or not platforms:
        raise ValueError('至少需要一筆已計算的平台資料')
    for index, p in enumerate(platforms, 1):
        if not isinstance(p, dict):
            raise ValueError(f'第 {index} 個平台：資料必須是字典')
        if not isinstance(p.get('name'), str) or not p['name'].strip():
            raise ValueError(f'第 {index} 個平台：缺少名稱')
        if 'total' not in p:
            raise ValueError(f'第 {index} 個平台：缺少 total，請先用 calculator 計算')
        _check_number(p['total'], f'第 {index} 個平台的 total')


def _r2(x):
    return round(x + 0.0, 2)


# ---------- 1. 平台成本排序比較 ----------

def rank_platforms(platforms):
    """依 total 由低到高排序，回傳新的 list（不改動原資料）。

    每筆多加：
      rank              名次（同價同名次）
      diff_from_lowest  比最低價貴多少（NT$）
      pct_over_lowest   比最低價貴幾 %（最低價為 0 時為 None）
    """
    _check_platforms(platforms)
    ordered = sorted(platforms, key=lambda p: p['total'])  # sorted 為穩定排序：同價維持輸入順序
    lowest = ordered[0]['total']
    ranked, last_total, last_rank = [], None, 0
    for position, p in enumerate(ordered, 1):
        rank = last_rank if p['total'] == last_total else position
        last_total, last_rank = p['total'], rank
        diff = _r2(p['total'] - lowest)
        ranked.append({
            **p,
            'rank': rank,
            'diff_from_lowest': diff,
            'pct_over_lowest': _r2(diff / lowest * 100) if lowest > 0 else None,
        })
    return ranked


# ---------- 2. 預算／目標價判斷 ----------

def check_budget(total, target_price):
    """判斷某個總價是否在目標價（預算）內。

    回傳 {'target', 'total', 'within', 'gap'}
    gap = target - total：正數代表還有多少預算，負數代表超出多少。
    """
    total = _check_number(total, 'total')
    target = _check_number(target_price, 'target_price')
    gap = _r2(target - total)
    return {'target': _r2(target), 'total': _r2(total), 'within': gap >= 0, 'gap': gap}


# ---------- 3. 單次比價分析（main 主要呼叫這個） ----------

def analyze_product(product, target_price=None):
    """分析 calculator.calculate_product() 的輸出。

    product      {'productName': str, 'platforms': [calculator 算完的平台...]}
    target_price 選填，使用者設定的目標價／預算（NT$）

    回傳 dict：
      productName, platform_count
      ranking          排序後的平台清單（見 rank_platforms）
      lowest           最低總價的平台（同價時取輸入順序在前者）
      highest          最高總價的平台
      tied_lowest      與最低價同價的平台名稱 list
      price_gap        最高 − 最低（NT$）
      price_gap_pct    價差占最高價的 %（可說「最多省 x%」）
      average          平均總價
      budget           有給 target_price 才有：
                       {'target','within','gap','affordable_platforms'}
                       affordable_platforms = 總價 ≤ 目標價的平台名稱
                       另含 'cheapest_vs_target'（最低價平台的 check_budget 結果）
    """
    if not isinstance(product, dict):
        raise ValueError('商品資料必須是字典')
    name = product.get('productName')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('商品名稱不可空白')
    platforms = product.get('platforms')

    ranking = rank_platforms(platforms)
    lowest, highest = ranking[0], ranking[-1]
    gap = _r2(highest['total'] - lowest['total'])
    result = {
        'productName': name.strip(),
        'platform_count': len(ranking),
        'ranking': ranking,
        'lowest': lowest,
        'highest': highest,
        'tied_lowest': [p['name'] for p in ranking if p['total'] == lowest['total']],
        'price_gap': gap,
        'price_gap_pct': _r2(gap / highest['total'] * 100) if highest['total'] > 0 else 0.0,
        'average': _r2(sum(p['total'] for p in ranking) / len(ranking)),
    }
    if target_price is not None:
        check = check_budget(lowest['total'], target_price)
        result['budget'] = {
            'target': check['target'],
            'within': check['within'],
            'gap': check['gap'],
            'affordable_platforms': [p['name'] for p in ranking if p['total'] <= check['target']],
        }
    return result


# ---------- 4. 歷史紀錄分析 ----------

def _parse_time(value):
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        raise ValueError(f'無法辨識的時間格式：{value}')


def history_for_product(records, product_name):
    """從所有儲存紀錄中，取出同一商品（不分大小寫）的每次最低總價，依時間由舊到新。

    records 格式（與 index.html 儲存格式一致）：
      [{'productName', 'updatedAt'(ISO 時間), 'platforms': [{'name','total',...}]}, ...]
    回傳 list：[{'time', 'lowest_total', 'platform', 'platform_count'}, ...]，
    可直接餵給 matplotlib 畫價格趨勢圖。
    """
    if not isinstance(records, list):
        raise ValueError('歷史紀錄必須是 list')
    if not isinstance(product_name, str) or not product_name.strip():
        raise ValueError('商品名稱不可空白')
    key = product_name.strip().lower()
    series = []
    for record in records:
        if not isinstance(record, dict) or str(record.get('productName', '')).strip().lower() != key:
            continue
        valid = [p for p in record.get('platforms') or []
                 if isinstance(p, dict) and isinstance(p.get('total'), (int, float))
                 and not isinstance(p.get('total'), bool)]
        if not valid:
            continue
        best = min(valid, key=lambda p: p['total'])
        series.append({'time': record['updatedAt'], 'lowest_total': _r2(best['total']),
                       'platform': best.get('name', ''), 'platform_count': len(valid)})
    series.sort(key=lambda item: _parse_time(item['time']))
    return series


def analyze_history(records, product_name):
    """歷史低價分析。沒有紀錄時回傳 {'has_history': False}。

    回傳 has_history, count, series(舊→新), historical_low(最低；同價取最新一次),
         latest(最近一次), average(歷次最低價的平均), change_from_previous(最近一次比前一次 ±NT$，只有一筆時為 None)
    """
    series = history_for_product(records, product_name)
    if not series:
        return {'has_history': False}
    low_total = min(item['lowest_total'] for item in series)
    # series 已由舊到新，同價時取最後（最新）一筆
    historical_low = [item for item in series if item['lowest_total'] == low_total][-1]
    return {
        'has_history': True,
        'count': len(series),
        'series': series,
        'historical_low': historical_low,
        'latest': series[-1],
        'average': _r2(sum(item['lowest_total'] for item in series) / len(series)),
        'change_from_previous': _r2(series[-1]['lowest_total'] - series[-2]['lowest_total'])
                                if len(series) > 1 else None,
    }


def compare_with_history(current_lowest, history):
    """把這次最低總價與歷史比較，回答「現在值不值得買」。

    history 是 analyze_history() 的結果。status：
      'no_history'    沒有歷史可比
      'new_low'       低於歷史最低價（創新低）
      'equal_low'     等於歷史最低價
      'above_low'     高於歷史最低價（附上貴多少與 %）
    """
    current = _check_number(current_lowest, 'current_lowest')
    if not isinstance(history, dict) or not history.get('has_history'):
        return {'status': 'no_history'}
    low = history['historical_low']['lowest_total']
    diff = _r2(current - low)
    if diff < 0:
        status = 'new_low'
    elif diff == 0:
        status = 'equal_low'
    else:
        status = 'above_low'
    return {'status': status, 'historical_low': low, 'diff_from_low': diff,
            'pct_above_low': _r2(diff / low * 100) if low > 0 else None,
            'vs_average': _r2(current - history['average'])}


def analyze_all(product, records=None, target_price=None):
    """一次完成：本次比價 + 預算判斷 + 歷史比較。main 只要呼叫這個就夠。

    records 為過去的儲存紀錄（可省略）。建議在「儲存本次資料之前」分析，
    這樣歷史比較的對象才不會包含這次自己。
    """
    result = analyze_product(product, target_price)
    history = analyze_history(records or [], result['productName'])
    result['history'] = history
    result['vs_history'] = compare_with_history(result['lowest']['total'], history)
    return result


if __name__ == '__main__':
    import json
    from pathlib import Path
    from calculator import calculate_product

    sample = Path(__file__).with_name('calculator_example.json')
    calculated = calculate_product(json.loads(sample.read_text(encoding='utf-8')))
    print(json.dumps(analyze_all(calculated, target_price=800), ensure_ascii=False, indent=2))
