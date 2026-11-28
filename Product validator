/**
 * 比價小幫手：輸入資料驗證模組（獨立、不操作畫面、不儲存資料）
 *
 * 輸入：
 *   {
 *     productName: '無線滑鼠',
 *     platforms: [{ name: 'A 平台', price: '500', fee: '60' }]
 *   }
 *
 * 輸出（通過）：{ valid: true,  data: {...}, errors: [] }
 * 輸出（失敗）：{ valid: false, data: null,  errors: [{ field, index, message }] }
 */
(function (root) {
  'use strict';

  // 只接受十進位數字（可含小數、科學記號），排除 "0x10"、"abc" 等
  const NUMBER_PATTERN = /^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/;

  // 文字欄位：非字串一律視為空白
  function cleanText(value) {
    return typeof value === 'string' ? value.trim() : '';
  }

  function isBlank(value) {
    return value === undefined || value === null ||
      (typeof value === 'string' && value.trim() === '');
  }

  // 解析金額，回傳 { value } 或 { error }
  function parseAmount(raw) {
    let number = NaN;

    if (typeof raw === 'number') {
      number = raw;
    } else if (typeof raw === 'string' && NUMBER_PATTERN.test(raw.trim())) {
      number = Number(raw.trim());
    }

    if (!Number.isFinite(number)) return { error: '必須是有效數字' };
    if (number < 0) return { error: '不可為負數' };

    return { value: number === 0 ? 0 : number }; // 將 -0 轉為 0
  }

  function validateProductInput(input) {
    const errors = [];

    function addError(field, message, index = null) {
      errors.push({ field, index, message });
    }

    const source = input || {};

    // 1. 商品名稱：必填
    const productName = cleanText(source.productName);

    if (!productName) {
      addError('productName', '請輸入商品名稱');
    }

    // 2. 至少要有一個平台
    const list = Array.isArray(source.platforms) ? source.platforms : [];

    if (list.length === 0) {
      addError('platforms', '請至少新增一個平台');
    }

    // 3. 逐一檢查平台
    const platforms = list.map((item, index) => {
      const platform = item || {};
      const name = cleanText(platform.name);
      const label = name || `第 ${index + 1} 個平台`;

      // 平台名稱：必填
      if (!name) {
        addError('name', `${label}：請輸入平台名稱`, index);
      }

      // 商品價格：必填，且為 0 以上的數字
      let price = null;

      if (isBlank(platform.price)) {
        addError('price', `${label}：請輸入商品價格`, index);
      } else {
        const result = parseAmount(platform.price);

        if (result.error) {
          addError('price', `${label}：商品價格${result.error}`, index);
        } else {
          price = result.value;
        }
      }

      // 平台費用：可空白（視為 0），有填就要是 0 以上的數字
      let fee = 0;

      if (!isBlank(platform.fee)) {
        const result = parseAmount(platform.fee);

        if (result.error) {
          addError('fee', `${label}：平台費用${result.error}`, index);
        } else {
          fee = result.value;
        }
      }

      return { name, price, fee, total: price + fee };
    });

    if (errors.length > 0) {
      return { valid: false, data: null, errors };
    }

    return { valid: true, data: { productName, platforms }, errors: [] };
  }

  const api = { validateProductInput };

  // 瀏覽器：window.ProductValidator；Node.js：require()
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  } else {
    root.ProductValidator = api;
  }
})(typeof window !== 'undefined' ? window : this);