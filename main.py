
"""
main.py
跨境網購總成本比較與購買決策助手

Terminal 主程式
"""
import validation
import calculator
import analysis
import data_management
import unicodedata

from validation import (
    validate_product_data,
    validate_target_price
)

from calculator import calculate_product

from analysis import analyze_all

from data_management import (
    save_comparison,
    load_history,
    load_analysis_history,
    search_history,
    get_recent_history
)

def display_width(text):
    """計算中文字與英文字在 Terminal 的顯示寬度。"""
    return sum(
        2 if unicodedata.east_asian_width(char) in "FWA" else 1
        for char in str(text)
    )


def pad_text(text, width):
    """依照實際顯示寬度補足空格。"""
    text = str(text)
    return text + " " * max(0, width - display_width(text))


def print_table(headers, rows):
    """印出整齊的 Terminal 表格。"""

    if not rows:
        print("目前沒有資料。")
        return

    widths = []

    for i, header in enumerate(headers):
        width = display_width(header)

        for row in rows:
            width = max(width, display_width(row[i]))

        widths.append(width)

    line = "+-" + "-+-".join("-" * w for w in widths) + "-+"

    print(line)

    print(
        "| " + " | ".join(
            pad_text(headers[i], widths[i])
            for i in range(len(headers))
        ) + " |"
    )

    print(line)

    for row in rows:
        print(
            "| " + " | ".join(
                pad_text(row[i], widths[i])
                for i in range(len(headers))
            ) + " |"
        )

    print(line)


def display_comparison(calculated):
    """呈現各平台商品成本比較表。"""

    platforms = calculated.get("platforms", [])

    if not platforms:
        print("沒有可顯示的平台資料。")
        return

    product_name = calculated.get(
        "productName",
        calculated.get("product_name", "未命名商品")
    )

    print("\n" + "=" * 65)
    print("                  商品成本比較結果")
    print("=" * 65)
    print(f"商品名稱：{product_name}\n")

    headers = [
        "比較項目",
        *[p["name"] for p in platforms]
    ]

    fields = [
        ("商品價格", "price"),
        ("幣別", "currency"),
        ("匯率", "exchange_rate"),
        ("商品台幣價格", "price_twd"),
        ("運費", "shipping"),
        ("手續費", "fee"),
        ("折扣", "discount"),
        ("最終總成本", "total")
    ]

    rows = []

    for label, key in fields:
        values = []

        for p in platforms:
            value = p.get(key, 0)

            if key in ("price", "price_twd", "shipping",
                       "fee", "discount", "total"):
                value = f"{float(value):,.2f}"

                if key in ("price_twd", "shipping",
                           "fee", "discount", "total"):
                    value = "NT$" + value

            values.append(str(value))

        rows.append([label] + values)

    print_table(headers, rows)

    # 找出最低成本平台
    cheapest = min(platforms, key=lambda p: float(p["total"]))

    print("\n【比價結論】")
    print(f"最低成本平台：{cheapest['name']}")
    print(f"最低總成本：NT${float(cheapest['total']):,.2f}")

    if len(platforms) > 1:
        highest = max(
            platforms,
            key=lambda p: float(p["total"])
        )

        difference = float(highest["total"]) - float(cheapest["total"])

        print(f"最高成本平台：{highest['name']}")
        print(f"最高與最低價差：NT${difference:,.2f}")

        if float(highest["total"]) > 0:
            percentage = difference / float(highest["total"]) * 100
            print(f"價格差異：{percentage:.1f}%")

    print("=" * 65)



def display_analysis(result):
    """以中文呈現比價分析結果。"""

    labels = {
        "productname": "商品名稱",
        "platform count": "比較平台數量",
        "ranking": "平台價格排名",
        "name": "平台名稱",
        "currency": "商品幣別",
        "price": "商品價格",
        "exchange rate": "匯率",
        "price twd": "換算台幣價格",
        "shipping": "運費",
        "fee": "手續費",
        "discount": "折扣",
        "subtotal": "折扣前金額",
        "total": "最終總成本",
        "rank": "排名",
        "diff from lowest": "比最低價格多",
        "pct over lowest": "比最低價格高出",
        "lowest": "最低價格平台",
        "highest": "最高價格平台",
        "tied lowest": "並列最低價格平台",
        "price gap": "最高與最低價差",
        "price gap pct": "最高與最低價差比例",
        "average": "平均總成本",
        "history": "歷史紀錄分析",
        "has history": "是否有歷史紀錄",
        "vs history": "與歷史價格比較",
        "status": "比較狀態",
    }

    def translate(key):
        """將英文欄位名稱轉換成中文。"""
        normalized = str(key).replace("_", " ").lower()
        return labels.get(normalized, str(key))

    def format_value(key, value):
        """依照欄位內容調整數值顯示。"""

        normalized = str(key).replace("_", " ").lower()

        if isinstance(value, bool):
            return "有" if value else "無"

        if normalized in (
            "price", "price twd", "shipping", "fee",
            "discount", "subtotal", "total",
            "diff from lowest", "price gap", "average"
        ):
            try:
                return f"NT${float(value):,.2f}" if normalized != "price" else f"{float(value):,.2f}"
            except (ValueError, TypeError):
                pass

        if normalized in ("pct over lowest", "price gap pct"):
            return f"{value}%"

        if normalized == "status":
            status_labels = {
                "no_history": "尚無歷史紀錄",
                "has_history": "已有歷史紀錄",
            }
            return status_labels.get(str(value), str(value))

        return str(value)

    def print_details(data, indent=2):
        """遞迴呈現平台詳細資料。"""

        if isinstance(data, dict):
            for key, value in data.items():
                label = translate(key)

                if isinstance(value, (dict, list)):
                    print(" " * indent + f"【{label}】")
                    print_details(value, indent + 2)
                else:
                    print(
                        " " * indent
                        + f"{label}：{format_value(key, value)}"
                    )

        elif isinstance(data, list):
            for index, item in enumerate(data, 1):
                if isinstance(item, dict):
                    print(" " * indent + f"第 {index} 名")
                    print_details(item, indent + 2)
                else:
                    print(" " * indent + str(item))

    print("\n" + "=" * 55)
    print("                  比價分析報告")
    print("=" * 55)

    print_details(result)

    print("=" * 55)



def display_history(records):
    """將歷史比價紀錄轉換成表格。"""

    if not records:
        print("目前沒有歷史紀錄。")
        return

    headers = [
        "日期",
        "商品名稱",
        "平台",
        "幣別",
        "商品價格",
        "匯率",
        "運費",
        "其他費用",
        "折扣",
        "總成本"
    ]

    rows = []

    for record in records:
        rows.append([
            str(record.get("created_at", ""))[:10],
            str(record.get("product_name", "")),
            str(record.get("platform", "")),
            str(record.get("currency", "")),
            str(record.get("product_price", "0")),
            str(record.get("exchange_rate", "1")),
            str(record.get("shipping_fee") or "0"),
            str(record.get("other_fee") or "0"),
            str(record.get("discount") or "0"),
            "NT$" + f"{float(record.get('total_cost', 0)):,.2f}"
        ])

    print_table(headers, rows)

def get_platform_input():
    """取得使用者輸入的平台資料。"""

    platforms = []

    try:
        count = int(input("請輸入要比較的平台數量："))

        if count <= 0:
            raise ValueError("平台數量必須大於 0。")

        for i in range(count):
            print(f"\n--- 第 {i + 1} 個平台 ---")

            name = input("平台名稱：").strip()
            currency = input("商品幣別（例如 TWD、USD、CNY）：").strip()

            if currency.upper() == "TWD":
                exchange_rate = "1"
                print("台幣匯率自動設定為 1。")
            else:
                exchange_rate = input("匯率（換算成台幣）：")

            price = input("商品價格：")
            shipping = input("運費（未輸入則為 0）：") or "0"
            fee = input("手續費（未輸入則為 0）：") or "0"
            discount = input("折扣（未輸入則為 0）：") or "0"

            platforms.append({
                "name": name,
                "price": price,
                "currency": currency,
                "exchange_rate": exchange_rate,
                "shipping": shipping,
                "fee": fee,
                "discount": discount
            })

        return platforms

    except ValueError as error:
        raise ValueError(f"平台輸入錯誤：{error}")


def add_comparison():
    """新增一筆商品比價紀錄。"""

    print("\n========== 新增商品比價 ==========")

    product_name = input("請輸入商品名稱：")

    platforms = get_platform_input()

    target_price_input = input(
        "\n請輸入預算（台幣，直接 Enter 表示不設定）："
    ).strip()

    if target_price_input == "":
        target_price = None
    else:
        target_price = validate_target_price(target_price_input)

    # Step 1：Validation
    input_data = {
        "productName": product_name,
        "platforms": platforms
    }

    validated_data = validate_product_data(input_data)

    print("\n[Validation] 輸入資料驗證成功！")

    # Step 2：Calculator
    calculated = calculate_product(validated_data)
    display_comparison(calculated)

    # Step 3：Analysis
    history = load_analysis_history()

    analysis_result = analyze_all(
        calculated,
        records=history,
        target_price=target_price
    )

    print("\n========== 比價分析結果 ==========")
    display_analysis(analysis_result)

    # Step 4：Data Management
    save_comparison(calculated)

    print("\n[Data Management] 比價紀錄已成功儲存！")


def show_all_history():
    """顯示所有歷史紀錄。"""

    print("\n========== 所有歷史比價紀錄 ==========")

    records = load_history()

    if not records:
        print("目前沒有歷史紀錄。")
        return

    display_history(records)


def search_product_history():
    """搜尋指定商品的歷史紀錄。"""

    print("\n========== 搜尋商品歷史紀錄 ==========")

    keyword = input("請輸入商品名稱或關鍵字：").strip()

    if not keyword:
        print("搜尋關鍵字不可為空。")
        return

    results = search_history(keyword)

    if not results:
        print("找不到符合的紀錄。")
        return

    display_history(results)


def show_recent_history():
    """顯示最近五筆比價紀錄。"""

    print("\n========== 最近五筆比價紀錄 ==========")

    results = get_recent_history(5)

    if not results:
        print("目前沒有歷史紀錄。")
        return

    display_history(results)


def main():
    """Terminal 主選單。"""

    while True:
        print("\n")
        print("=" * 40)
        print("       跨境網購總成本比較助手")
        print("=" * 40)
        print("1. 新增商品比價")
        print("2. 查看所有歷史紀錄")
        print("3. 搜尋商品歷史紀錄")
        print("4. 查看最近五筆比價紀錄")
        print("5. 離開系統")
        print("=" * 40)

        choice = input("請選擇功能（1-5）：").strip()

        try:
            if choice == "1":
                add_comparison()

            elif choice == "2":
                show_all_history()

            elif choice == "3":
                search_product_history()

            elif choice == "4":
                show_recent_history()

            elif choice == "5":
                print("\n感謝使用跨境網購總成本比較助手！")
                break

            else:
                print("輸入錯誤，請輸入 1 到 5。")

        except (ValueError, TypeError, KeyError) as error:
            print(f"\n操作失敗：{error}")
            print("請檢查輸入資料或模組間的欄位設定。")

        except Exception as error:
            print(f"\n發生未預期的錯誤：{error}")


if __name__ == "__main__":
    main()
