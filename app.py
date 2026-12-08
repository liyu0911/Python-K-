"""比價小幫手（Streamlit 網頁版）。執行：streamlit run app.py"""
import pandas as pd
import streamlit as st

from analysis import analyze_all
from calculator import calculate_product
from data_management import load_analysis_history, load_history, save_comparison
from validation import validate_product_data, validate_target_price

st.set_page_config(page_title="比價小幫手", page_icon="🛒", layout="wide")

CURRENCIES = {"新台幣 (TWD)": "TWD", "美金 (USD)": "USD", "人民幣 (CNY)": "CNY", "新增…": None}

COLUMNS = {
    "created_at": "時間", "product_name": "商品名稱", "platform": "平台",
    "currency": "幣別", "product_price": "商品價格", "exchange_rate": "匯率",
    "shipping_fee": "運費(NT$)", "other_fee": "手續費(NT$)",
    "discount": "折扣(NT$)", "total_cost": "總成本(NT$)",
}


def money(value):
    return f"NT${value:,.2f}"


def init_state():
    if "ids" not in st.session_state:
        st.session_state.ids = [1]
        st.session_state.next_id = 2


def add_platform():
    st.session_state.ids.append(st.session_state.next_id)
    st.session_state.next_id += 1


def remove_platform(pid):
    st.session_state.ids.remove(pid)


def clear_inputs():
    """清空目前輸入（不刪除歷史紀錄）。換新編號即可讓平台欄位重置。"""
    st.session_state.product_name = ""
    st.session_state.budget = ""
    st.session_state.ids = []
    add_platform()


def platform_card(number, pid):
    """畫出一張平台卡片，回傳輸入值；尚未填價格時回傳 None。"""
    with st.container(border=True):
        left, right = st.columns([5, 1])
        name = left.text_input("平台名稱", key=f"name_{pid}", placeholder=f"例如：平台 {number}")
        right.button("刪除", key=f"remove_{pid}", on_click=remove_platform, args=(pid,))

        c1, c2, c3 = st.columns(3)
        choice = c1.selectbox("幣別", list(CURRENCIES), key=f"currency_{pid}")
        if CURRENCIES[choice]:
            currency = CURRENCIES[choice]
        else:
            currency = c1.text_input(
                "輸入幣別代號", key=f"custom_currency_{pid}", max_chars=3,
                placeholder="例如：JPY、KRW",
            ).strip().upper()
        price = c2.text_input("商品價格（原幣）", key=f"price_{pid}")
        if currency == "TWD":
            c3.text_input("匯率", "1", key=f"twd_rate_{pid}", disabled=True)
            rate = "1"
        else:
            rate = c3.text_input("匯率（換算成台幣）", key=f"rate_{pid}")

        c4, c5, c6 = st.columns(3)
        shipping = c4.text_input("運費（NT$）", key=f"shipping_{pid}", placeholder="0")
        fee = c5.text_input("手續費（NT$）", key=f"fee_{pid}", placeholder="0")
        discount = c6.text_input("折扣（NT$）", key=f"discount_{pid}", placeholder="0")

    if not price.strip():
        if any(v.strip() for v in (name, shipping, fee, discount)):
            st.warning(f"第 {number} 個平台尚未填商品價格，暫不列入比較。")
        return None
    return {
        "name": name.strip() or f"平台 {number}", "currency": currency,
        "price": price, "exchange_rate": rate,
        "shipping": shipping.strip() or "0", "fee": fee.strip() or "0",
        "discount": discount.strip() or "0",
    }


def show_result(calculated, result):
    lowest, highest = result["lowest"], result["highest"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("最低總成本", money(lowest["total"]))
    c2.metric("最高總成本", money(highest["total"]))
    c3.metric("價差", money(result["price_gap"]))
    c4.metric("平均總成本", money(result["average"]))
    st.success(
        f"最划算：{'、'.join(result['tied_lowest'])}"
        f"（比最高價最多省 {result['price_gap_pct']}%）"
    )

    budget = result.get("budget")
    if budget:
        if budget["within"]:
            st.info(
                f"在預算內，還剩 {money(budget['gap'])}。"
                f"可負擔平台：{'、'.join(budget['affordable_platforms'])}"
            )
        else:
            st.warning(f"最低價仍超出預算 {money(-budget['gap'])}。")

    versus = result["vs_history"]
    if versus["status"] == "no_history":
        st.caption("尚無歷史紀錄可比較。")
    elif versus["status"] == "new_low":
        st.success(f"創歷史新低！比先前最低價便宜 {money(-versus['diff_from_low'])}。")
    elif versus["status"] == "equal_low":
        st.info("與歷史最低價相同。")
    else:
        st.warning(
            f"比歷史最低價 {money(versus['historical_low'])} 貴 {money(versus['diff_from_low'])}。"
        )

    st.subheader("平台價格排名")
    st.dataframe(
        pd.DataFrame([{
            "名次": p["rank"], "平台": p["name"], "幣別": p["currency"],
            "商品價格（原幣）": p["price"], "匯率": p["exchange_rate"],
            "換算台幣": p["price_twd"], "運費": p["shipping"], "手續費": p["fee"],
            "折扣": p["discount"], "總成本": p["total"],
            "比最低價多": p["diff_from_lowest"], "高出 %": p["pct_over_lowest"],
        } for p in result["ranking"]]),
        hide_index=True,
    )
    st.bar_chart(
        pd.DataFrame(calculated["platforms"]), x="name", y="total",
        x_label="平台", y_label="總成本 (NT$)",
    )


def show_product_history(product_name):
    st.subheader("歷史低價")
    if not product_name.strip():
        st.caption("請輸入商品名稱，查看歷史低價。")
        return
    key = product_name.strip().lower()
    rows = [r for r in load_history() if r["product_name"].strip().lower() == key]
    if not rows:
        st.caption("尚無此商品的歷史紀錄，儲存後就會開始累積。")
        return

    # 同價時取最新一次
    best = max(rows, key=lambda r: (-float(r["total_cost"]), r["created_at"]))
    c1, c2, c3 = st.columns(3)
    c1.metric("歷史最低總價", money(float(best["total_cost"])))
    c2.metric("平台", best["platform"])
    c3.metric("紀錄日期", best["created_at"][:10])

    trend = pd.DataFrame(rows)
    trend["total_cost"] = trend["total_cost"].astype(float)
    lows = trend.groupby("created_at", as_index=False)["total_cost"].min()
    if len(lows) > 1:
        st.line_chart(lows, x="created_at", y="total_cost",
                      x_label="時間", y_label="當次最低總價 (NT$)")
    show_table(rows[::-1])


def show_table(rows):
    table = pd.DataFrame(rows)[list(COLUMNS)].rename(columns=COLUMNS)
    st.dataframe(table, hide_index=True)


def compare_page():
    product_name = st.text_input("商品名稱", key="product_name", placeholder="例如：無線滑鼠")
    budget_text = st.text_input("預算（NT$，可留空）", key="budget")

    st.subheader("平台價格")
    entries = [platform_card(n, pid) for n, pid in enumerate(st.session_state.ids, 1)]
    platforms = [e for e in entries if e]
    left, right = st.columns(2)
    left.button("＋ 新增平台", on_click=add_platform)
    right.button("清空目前輸入", on_click=clear_inputs)

    st.subheader("比價結果")
    if not platforms:
        st.caption("輸入至少一個平台的商品價格後，這裡會即時顯示結果。")
    else:
        try:
            # 商品名稱未填時先用暫名計算，儲存前仍會要求填寫
            data = validate_product_data(
                {"productName": product_name.strip() or "未命名商品", "platforms": platforms}
            )
            calculated = calculate_product(data)
            budget = validate_target_price(budget_text.strip() or None)
            result = analyze_all(calculated, load_analysis_history(), budget)
        except ValueError as error:
            st.error(f"請檢查輸入：{error}")
        else:
            show_result(calculated, result)
            if st.button("儲存本次比價", type="primary"):
                if not product_name.strip():
                    st.error("請先輸入商品名稱。")
                else:
                    save_comparison(calculated)
                    st.session_state.saved_message = True
                    st.rerun()
            if st.session_state.pop("saved_message", False):
                st.success("比價紀錄已儲存。")

    show_product_history(product_name)


def history_page():
    records = load_history()
    if not records:
        st.caption("目前沒有歷史紀錄。")
        return
    keyword = st.text_input("搜尋商品名稱或關鍵字").strip().lower()
    recent_only = st.checkbox("只看最近五次比價")
    rows = [r for r in records if keyword in r["product_name"].lower()]
    if recent_only:
        # CSV 依儲存順序附加，取最後五個不同的 record_id
        recent = list(dict.fromkeys(r["record_id"] for r in reversed(rows)))[:5]
        rows = [r for r in rows if r["record_id"] in recent]
    if not rows:
        st.caption("找不到符合的紀錄。")
        return
    show_table(rows[::-1])
    st.download_button(
        "下載 CSV", pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"),
        "comparison_history.csv", "text/csv",
    )


init_state()
st.title("🛒 比價小幫手")
tab_compare, tab_history = st.tabs(["商品比價", "歷史紀錄"])
with tab_compare:
    compare_page()
with tab_history:
    history_page()
