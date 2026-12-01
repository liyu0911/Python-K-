# main.py

from modules.validation import *
from modules.calculator import calculate_product
from modules.analysis import analyze_all
from modules.data_management import (
    save_comparison,
    load_history,
    load_analysis_history,
    search_history,
    get_recent_history
)

if __name__ == "__main__":
    print("================================")
    print("跨境網購總成本比較與購買決策助手")
    print("================================")

    print("模組匯入成功！")
