# Calculator — 跨境網購成本計算模組

## 執行方式
Python 3.8+，不需額外安裝套件。將本資料夾的檔案放在一起，在終端機執行：

```bash
python calculator.py
python -m unittest -v test_calculator
```
Windows 若沒有 `python` 指令，可改用 `py`。

## 分工與資料介面
Calculator 負責匯率及金額計算，不負責 UI、排序、預算判斷或儲存。Validation 成功後，Python 主程式可呼叫：

```python
from calculator import calculate_product
result = calculate_product(validated_data)
# validated_data 是驗證後的 data，而非含 valid/errors 的外層物件
# 將 result['platforms'] 交給 Analyzer
```

`calculator_example.json` 為完整輸入範例。沿用原 JS 驗證模組的 productName、platforms、name、price、fee、total 命名。舊資料若未指定幣別，視為 TWD。新增 currency（TWD/CNY/USD 等三碼）、exchange_rate、shipping、discount。外幣必須提供匯率（每單位原幣折合多少臺幣），TWD 匯率為 1。shipping、fee、discount 可省略或留空，視為 0，皆使用臺幣；fee 為不含運費的其他費用。price 必填，使用原幣。

## 計算規則
1. price_twd = price × exchange_rate。
2. subtotal = price_twd + shipping + fee。
3. total = subtotal − discount。
各臺幣金額先以 Decimal 四捨五入到小數第二位，再加減，確保明細一致；輸出轉為一般數字，方便 JSON、Pandas、CSV。折扣不得超過折扣前總額。輸入數值上限 10^15，折扣前總額上限 NT$10^12，為實作防護限制。只處理固定折扣及固定費用，不含即時匯率、比例手續費、稅金規則或自動爬取。輸入順序不變，既有 total 會重新計算。

## 測試結果
18 個 unittest 測試全部通過；結果見 calculator_test_results.txt。範例為虛構測試資料，並非即時價格或匯率。

## 整合注意事項
原 product-validator.js 只回傳 name、price、fee、total，validator-ui.js 只讀取這三個平台輸入欄位。要實現完整跨境功能，組員需將驗證與介面改為 Python（依課程規定），保留新增欄位並在驗證成功後呼叫本模組；Analyzer 應使用重新計算的 total，不應使用舊的 price + fee。MVP 至少兩平台由介面/驗證負責限制，本模組可計算一或多平台。資料格式、金額規則仍需團隊確認。本模組已獨立測試，尚未測試完整團隊系統。
