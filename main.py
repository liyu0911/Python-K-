
"""
main.py
跨境網購總成本比較與購買決策助手

Terminal 主程式
"""
import validation
import calculator
import analysis
import data_management

from pprint import pprint

from modules.validation import (
    validate_product_data,
    validate_target_price
)

from modules.calculator import calculate_product

from modules.analysis import analyze_all

from modules.data_management import (
    save_comparison,
    load_history,
    load_analysis_history,
    search_history,
    get_recent_history
)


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

    print("\n========== 各平台總成本 ==========")

    for platform in calculated["platforms"]:
        print(f"\n平台：{platform['name']}")
        print(f"商品價格：{platform['price']:.2f} {platform['currency']}")
        print(f"換算匯率：{platform['exchange_rate']}")
        print(f"商品台幣價格：NT${platform['price_twd']:.2f}")
        print(f"運費：NT${platform['shipping']:.2f}")
        print(f"手續費：NT${platform['fee']:.2f}")
        print(f"折扣：NT${platform['discount']:.2f}")
        print(f"總成本：NT${platform['total']:.2f}")

    # Step 3：Analysis
    history = load_analysis_history()

    analysis_result = analyze_all(
        calculated,
        records=history,
        target_price=target_price
    )

    print("\n========== 比價分析結果 ==========")
    pprint(analysis_result, sort_dicts=False, width=80)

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

    pprint(records, sort_dicts=False, width=80)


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

    pprint(results, sort_dicts=False, width=80)


def show_recent_history():
    """顯示最近五筆比價紀錄。"""

    print("\n========== 最近五筆比價紀錄 ==========")

    results = get_recent_history(5)

    if not results:
        print("目前沒有歷史紀錄。")
        return

    pprint(results, sort_dicts=False, width=80)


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
