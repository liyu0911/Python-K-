
"""
data_management.py

跨境網購總成本比較與購買決策助手
CSV 資料管理模組

功能：
1. 儲存 Calculator 計算後的比價結果
2. 讀取所有歷史比價紀錄
3. 搜尋指定商品的歷史紀錄
4. 取得最近 N 次比價紀錄
5. 將 CSV 資料轉換成 Analysis 模組需要的格式
"""

import csv
import os
import uuid
from datetime import datetime


# ==============================
# 1. 基本設定
# ==============================

DATA_DIR = "data"
CSV_FILE = os.path.join(DATA_DIR, "comparison_history.csv")

FIELDNAMES = [
    "record_id",
    "created_at",
    "product_name",
    "platform",
    "currency",
    "product_price",
    "exchange_rate",
    "shipping_fee",
    "other_fee",
    "discount",
    "total_cost"
]


# ==============================
# 2. 建立資料檔案
# ==============================

def _ensure_data_file(file_path=CSV_FILE):
    """
    確保資料夾與 CSV 檔案存在。
    若不存在則建立新檔案。
    """

    folder = os.path.dirname(file_path)

    if folder:
        os.makedirs(folder, exist_ok=True)

    if not os.path.exists(file_path):
        with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=FIELDNAMES
            )
            writer.writeheader()

    return file_path


# ==============================
# 3. 資料格式整理
# ==============================

def _get_value(data, *keys, default=""):
    """
    依序尋找可能的欄位名稱。
    方便銜接不同模組使用的命名方式。
    """

    for key in keys:
        if key in data and data[key] is not None:
            return data[key]

    return default


def _prepare_record(platform_data, product_name,
                    record_id, created_at):
    """
    將單一平台的計算結果整理成 CSV 格式。
    """

    return {
        "record_id": record_id,
        "created_at": created_at,

        "product_name": product_name,

        "platform": _get_value(
            platform_data, "name", "platform"
        ),

        "currency": _get_value(
            platform_data, "currency"
        ),

        "product_price": _get_value(
            platform_data, "product_price", "price"
        ),

        "exchange_rate": _get_value(
            platform_data, "exchange_rate"
        ),

        "shipping_fee": _get_value(
            platform_data, "shipping_fee", "shipping"
        ),

        "other_fee": _get_value(
            platform_data, "other_fee", "fee"
        ),

        "discount": _get_value(
            platform_data, "discount"
        ),

        "total_cost": _get_value(
            platform_data, "total", "total_cost"
        )
    }


# ==============================
# 4. 儲存比價結果
# ==============================

def save_comparison(comparison, file_path=CSV_FILE):
    """
    儲存一次完整的商品比價結果。

    comparison 格式需符合 Calculator 輸出：

    {
        "productName": "耳機",
        "platforms": [
            {"name": "Shopee", "total": 1200},
            {"name": "Taobao", "total": 950}
        ]
    }

    回傳此次比價的 record_id。
    """

    if not isinstance(comparison, dict):
        raise TypeError("comparison 必須是 dictionary")

    product_name = comparison.get("productName")

    platforms = comparison.get("platforms")

    if not isinstance(product_name, str) or not product_name.strip():
        raise ValueError("商品名稱不可為空")

    if not isinstance(platforms, list) or not platforms:
        raise ValueError("platforms 必須是非空 list")

    record_id = str(uuid.uuid4())
    created_at = datetime.now().isoformat(timespec="seconds")

    records = []

    for platform in platforms:

        if not isinstance(platform, dict):
            raise ValueError("每個平台資料都必須是 dictionary")

        record = _prepare_record(
            platform,
            product_name.strip(),
            record_id,
            created_at
        )

        if not record["platform"]:
            raise ValueError("平台名稱不可為空")

        if record["total_cost"] == "":
            raise ValueError("平台總成本不可為空")

        records.append(record)

    _ensure_data_file(file_path)

    with open(file_path, "a", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=FIELDNAMES
        )

        writer.writerows(records)

    return record_id


# ==============================
# 5. 讀取所有歷史紀錄
# ==============================

def load_history(file_path=CSV_FILE):
    """
    讀取 CSV 中所有歷史紀錄。

    回傳：
    list[dict]
    """

    if not os.path.exists(file_path):
        return []

    with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)

        return list(reader)


# ==============================
# 6. 搜尋商品歷史紀錄
# ==============================

def search_history(keyword, file_path=CSV_FILE):
    """
    依商品名稱搜尋歷史紀錄。
    不區分英文大小寫。
    """

    if not isinstance(keyword, str):
        raise TypeError("keyword 必須是字串")

    keyword = keyword.strip().lower()

    if not keyword:
        return []

    records = load_history(file_path)

    return [
        record for record in records
        if keyword in record["product_name"].lower()
    ]


# ==============================
# 7. 取得最近 N 次比價紀錄
# ==============================

def get_recent_history(limit=5, file_path=CSV_FILE):
    """
    取得最近 N 次比價紀錄。

    注意：
    一次比價可能包含多個平台，
    因此會以 record_id 為單位計算。
    """

    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit 必須是大於 0 的整數")

    records = load_history(file_path)

    grouped = convert_history(records)

    grouped.sort(
        key=lambda item: item["updatedAt"],
        reverse=True
    )

    return grouped[:limit]


# ==============================
# 8. 轉換歷史紀錄格式
# ==============================

def convert_history(records):
    """
    將 CSV 的平面資料轉換成 Analysis 模組需要的格式。

    CSV：
    一個平台一列。

    Analysis：
    一次比價一個 dictionary，
    內含多個平台的比較結果。
    """

    grouped = {}

    for record in records:

        record_id = record.get("record_id")

        if not record_id:
            continue

        if record_id not in grouped:

            grouped[record_id] = {
                "productName": record.get("product_name", ""),
                "updatedAt": record.get("created_at", ""),
                "platforms": []
            }

        try:
            total = float(record["total_cost"])
        except (ValueError, TypeError, KeyError):
            continue

        grouped[record_id]["platforms"].append({
            "name": record.get("platform", ""),
            "total": total
        })

    return list(grouped.values())


# ==============================
# 9. 取得 Analysis 可直接使用的歷史資料
# ==============================

def load_analysis_history(file_path=CSV_FILE):
    """
    直接讀取並轉換歷史資料，
    可直接傳入 Analysis 的 analyze_all()。
    """

    records = load_history(file_path)

    return convert_history(records)


# ==============================
# 10. 測試程式
# ==============================

if __name__ == "__main__":

    # 假設這是 Calculator 的輸出結果
    example_comparison = {
        "productName": "Wireless Headphones",
        "platforms": [
            {
                "name": "Shopee",
                "currency": "TWD",
                "product_price": 1100,
                "exchange_rate": 1,
                "shipping_fee": 60,
                "other_fee": 0,
                "discount": 0,
                "total": 1160
            },
            {
                "name": "Taobao",
                "currency": "CNY",
                "product_price": 200,
                "exchange_rate": 4.5,
                "shipping_fee": 20,
                "other_fee": 10,
                "discount": 5,
                "total": 1012.5
            }
        ]
    }

    # 儲存比價結果
    record_id = save_comparison(example_comparison)

    print("儲存成功！")
    print("Record ID:", record_id)

    # 讀取歷史資料
    history = load_analysis_history()

    print("\n歷史比價紀錄：")
    print(history)

    # 搜尋商品
    results = search_history("Headphones")

    print("\n搜尋結果：")
    print(results)

    # 最近三次比價
    recent = get_recent_history(3)

    print("\n最近三次比價：")
    print(recent)
