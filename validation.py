
"""
validation.py

跨境網購總成本比較與購買決策助手
使用者輸入驗證模組

功能：
1. 檢查商品名稱
2. 檢查平台資料格式
3. 檢查價格、運費、手續費及折扣
4. 檢查幣別格式
5. 檢查匯率
6. 確保資料可以安全地傳給 Calculator
"""

import re
from decimal import Decimal, InvalidOperation


# 支援的幣別格式：三個英文字母，例如 TWD、USD、JPY
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


def validate_product_name(name):
    """
    檢查商品名稱是否有效。
    """
    if not isinstance(name, str):
        raise ValueError("商品名稱必須是文字。")

    name = name.strip()

    if not name:
        raise ValueError("商品名稱不可為空。")

    return name


def validate_number(value, field_name, allow_zero=True):
    """
    檢查數值是否為有效的非負數。
    回傳 Decimal，避免浮點數格式問題。
    """

    if isinstance(value, bool):
        raise ValueError(f"{field_name}不可為布林值。")

    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError, AttributeError):
        raise ValueError(f"{field_name}必須是有效數字。")

    if not number.is_finite():
        raise ValueError(f"{field_name}不可為無限大或非數字。")

    if number < 0:
        raise ValueError(f"{field_name}不可小於 0。")

    if not allow_zero and number == 0:
        raise ValueError(f"{field_name}必須大於 0。")

    return number


def validate_currency(currency):
    """
    檢查幣別格式。
    例如：TWD、USD、JPY、CNY。
    """

    if not isinstance(currency, str):
        raise ValueError("幣別必須是文字。")

    currency = currency.strip().upper()

    if not CURRENCY_PATTERN.fullmatch(currency):
        raise ValueError(
            "幣別格式錯誤，請輸入三個英文字母，例如 TWD、USD、CNY。"
        )

    return currency


def validate_platform(platform):
    """
    檢查單一平台的資料。
    """

    if not isinstance(platform, dict):
        raise ValueError("平台資料格式錯誤，必須是 dictionary。")

    required_fields = [
        "name",
        "price",
        "currency",
        "exchange_rate"
    ]

    for field in required_fields:
        if field not in platform:
            raise ValueError(f"平台資料缺少必要欄位：{field}")

    # 平台名稱
    name = platform["name"]

    if not isinstance(name, str) or not name.strip():
        raise ValueError("平台名稱不可為空。")

    name = name.strip()

    # 商品價格
    price = validate_number(
        platform["price"],
        "商品價格"
    )

    # 幣別
    currency = validate_currency(platform["currency"])

    # 匯率必須大於 0
    exchange_rate = validate_number(
        platform["exchange_rate"],
        "匯率",
        allow_zero=False
    )

    # 台幣匯率應為 1
    if currency == "TWD" and exchange_rate != Decimal("1"):
        raise ValueError("商品幣別為 TWD 時，匯率必須為 1。")

    # 以下欄位為選填，未輸入時預設為 0
    shipping = validate_number(
        platform.get("shipping", 0),
        "運費"
    )

    fee = validate_number(
        platform.get("fee", 0),
        "手續費"
    )

    discount = validate_number(
        platform.get("discount", 0),
        "折扣"
    )

    # 折扣不可超過折扣前的總金額
    subtotal = price * exchange_rate + shipping + fee

    if discount > subtotal:
        raise ValueError(
            f"折扣金額 ({discount}) 不可超過折扣前總金額 ({subtotal})。"
        )

    # 回傳整理後的資料
    return {
        "name": name,
        "price": float(price),
        "currency": currency,
        "exchange_rate": float(exchange_rate),
        "shipping": float(shipping),
        "fee": float(fee),
        "discount": float(discount)
    }


def validate_product_data(data):
    """
    檢查整筆商品比價資料。

    輸入格式：
    {
        "productName": "Wireless Headphones",
        "platforms": [
            {
                "name": "Shopee",
                "price": 800,
                "currency": "TWD",
                "exchange_rate": 1,
                "shipping": 60,
                "fee": 0,
                "discount": 50
            }
        ]
    }

    回傳通過驗證後的資料。
    """

    if not isinstance(data, dict):
        raise ValueError("商品資料格式錯誤，必須是 dictionary。")

    # 檢查商品名稱
    if "productName" not in data:
        raise ValueError("缺少商品名稱 productName。")

    product_name = validate_product_name(data["productName"])

    # 檢查平台清單
    if "platforms" not in data:
        raise ValueError("缺少平台資料 platforms。")

    platforms = data["platforms"]

    if not isinstance(platforms, list):
        raise ValueError("platforms 必須是 list。")

    if len(platforms) == 0:
        raise ValueError("至少需要輸入一個購物平台。")

    # 逐一檢查平台
    validated_platforms = []

    platform_names = set()

    for platform in platforms:
        validated = validate_platform(platform)

        # 不允許重複的平台名稱
        platform_name = validated["name"].casefold()

        if platform_name in platform_names:
            raise ValueError(
                f"平台名稱重複：{validated['name']}"
            )

        platform_names.add(platform_name)
        validated_platforms.append(validated)

    return {
        "productName": product_name,
        "platforms": validated_platforms
    }


def validate_target_price(target_price):
    """
    檢查使用者設定的預算。
    未設定預算時可傳入 None。
    """

    if target_price is None:
        return None

    return float(
        validate_number(target_price, "預算")
    )
