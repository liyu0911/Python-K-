/**
 * 顯示驗證錯誤，讓使用者修改後重新儲存。
 * 載入順序：原網頁的程式 → product-validator.js → validator-ui.js
 */
(function () {
  'use strict';

  const productInput = document.getElementById('productName');
  const platformList = document.getElementById('platformList');
  const saveButton = document.getElementById('saveButton');

  if (!productInput || !platformList || !saveButton || !window.ProductValidator) {
    console.error('validator-ui.js：找不到需要的欄位，或尚未載入 product-validator.js');
    return;
  }

  // 錯誤訊息區塊，放在儲存按鈕所在區域的上方
  const errorBox = document.createElement('div');
  errorBox.setAttribute('role', 'alert');
  errorBox.style.cssText =
    'display:none;margin-top:18px;padding:14px 18px;border-radius:12px;' +
    'background:#fdecec;color:#b42323;line-height:1.7;';

  const actions = saveButton.parentElement;
  actions.parentElement.insertBefore(errorBox, actions);

  // 讀取欄位原始值；數字欄位輸入 "1e" 等內容時 value 是空字串，需另外判斷
  function readValue(input) {
    if (!input) return '';
    return input.validity.badInput ? 'invalid' : input.value;
  }

  function getCards() {
    return platformList.querySelectorAll('.platform-card');
  }

  function validate() {
    const platforms = Array.from(getCards(), card => ({
      name: readValue(card.querySelector('[data-field="name"]')),
      price: readValue(card.querySelector('[data-field="price"]')),
      fee: readValue(card.querySelector('[data-field="fee"]'))
    }));

    return window.ProductValidator.validateProductInput({
      productName: productInput.value,
      platforms
    });
  }

  function findField(error) {
    if (error.field === 'productName') return productInput;
    if (error.field === 'platforms') return document.getElementById('addPlatform');

    const card = getCards()[error.index];
    return card ? card.querySelector(`[data-field="${error.field}"]`) : null;
  }

  function clearErrors() {
    errorBox.style.display = 'none';
    errorBox.textContent = '';

    document.querySelectorAll('[data-invalid]').forEach(element => {
      element.removeAttribute('data-invalid');
      element.removeAttribute('aria-invalid');
      element.style.outline = '';
    });
  }

  function showErrors(errors) {
    clearErrors();

    const title = document.createElement('strong');
    title.textContent = '資料有誤，請修改後再儲存：';
    errorBox.appendChild(title);

    errors.forEach(error => {
      const line = document.createElement('div');
      line.textContent = '・' + error.message;
      errorBox.appendChild(line);

      const field = findField(error);

      if (field) {
        field.setAttribute('data-invalid', '');
        field.setAttribute('aria-invalid', 'true');
        field.style.outline = '2px solid #d04444';
      }
    });

    errorBox.style.display = 'block';
  }

  // 捕獲階段先執行：驗證失敗就攔下事件，原本的儲存程式不會執行
  document.addEventListener('click', event => {
    if (!event.target.closest('#saveButton')) return;

    const result = validate();

    if (result.valid) {
      clearErrors();
      return;
    }

    event.preventDefault();
    event.stopImmediatePropagation();
    showErrors(result.errors);

    const first = findField(result.errors[0]);
    if (first) first.focus();
  }, true);

  // 錯誤顯示中，使用者修改資料後即時更新訊息
  function refresh() {
    if (errorBox.style.display === 'none') return;

    const result = validate();

    if (result.valid) clearErrors();
    else showErrors(result.errors);
  }

  document.addEventListener('input', refresh);

  document.addEventListener('click', event => {
    // 按鈕被刪除後已不在畫面上，但 event.target 仍可判斷
    if (event.target.closest('#clearButton')) {
      if (!productInput.value && getCards().length === 0) clearErrors();
    } else if (event.target.closest('#addPlatform, [data-remove]')) {
      refresh();
    }
  });
})();