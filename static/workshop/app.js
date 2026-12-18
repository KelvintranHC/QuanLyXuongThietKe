const orderDialog = document.querySelector('[data-order-dialog]');

if (orderDialog && typeof orderDialog.showModal === 'function') {
  const body = orderDialog.querySelector('.order-preview-body');
  const status = orderDialog.querySelector('[data-order-preview-status]');
  const fallback = orderDialog.querySelector('[data-order-preview-fallback]');
  const content = orderDialog.querySelector('[data-order-preview-content]');
  let opener;
  let request;

  document.addEventListener('click', async (event) => {
    const link = event.target.closest('a[data-order-preview]');
    if (!link || orderDialog.open || event.defaultPrevented || event.button !== 0 ||
        event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

    const url = new URL(link.href);
    if (url.origin !== window.location.origin) return;
    event.preventDefault();

    opener = link;
    request = new AbortController();
    const { signal } = request;
    content.replaceChildren();
    status.hidden = false;
    status.textContent = 'Đang tải đơn hàng…';
    fallback.hidden = true;
    fallback.href = link.href;
    orderDialog.showModal();
    body.scrollTop = 0;

    url.searchParams.set('preview', '1');
    try {
      const response = await fetch(url, { signal, cache: 'no-store' });
      if (!response.ok || response.redirected) throw new Error('Order preview unavailable');
      const page = new DOMParser().parseFromString(await response.text(), 'text/html');
      const detail = page.querySelector('article.order-detail');
      if (!detail) throw new Error('Order details missing');
      if (signal.aborted) return;

      content.replaceChildren(detail);
      status.hidden = true;
    } catch {
      if (signal.aborted) return;
      status.textContent = 'Chưa tải được đơn hàng.';
      fallback.hidden = false;
    }
  });

  orderDialog.addEventListener('close', () => {
    if (orderDialog.open) return;
    request?.abort();
    content.replaceChildren();
    opener?.focus();
  });
}

document.querySelectorAll('[data-confirm]').forEach((form) => {
  form.addEventListener('submit', (event) => {
    if (!window.confirm(form.dataset.confirm)) {
      event.preventDefault();
    }
  });
});

const accessForm = document.querySelector('[data-customer-access]');
if (accessForm) {
  const token = accessForm.elements.namedItem('token');
  const fragment = window.location.hash.slice(1);
  if (fragment) {
    history.replaceState(null, '', window.location.pathname);
  }
  if (/^[A-Za-z0-9_-]{43}$/.test(fragment)) {
    token.value = fragment;
  }
  if (/^[A-Za-z0-9_-]{43}$/.test(token.value)) {
    accessForm.querySelector('[data-customer-token]').hidden = true;
    accessForm.elements.namedItem('phone').focus();
  }
}

document.querySelectorAll('[data-copy-input]').forEach((button) => {
  button.addEventListener('click', async () => {
    const input = document.getElementById(button.dataset.copyInput);
    const status = button.parentElement.querySelector('[data-copy-status]');
    try {
      await navigator.clipboard.writeText(input.value);
      status.textContent = 'Đã sao chép';
    } catch {
      input.focus();
      input.select();
      status.textContent = 'Bạn có thể sao chép phần đã chọn.';
    }
  });
});

const intake = document.querySelector('[data-intake]');
const productRow = '[data-primary-product], [data-extra-product]';

function updateCatalogPreview(row, filter = false) {
  const category = row.querySelector('[name$="product_type"]');
  const catalog = row.querySelector('[name$="catalog_image"]');
  const preview = row.querySelector('[data-product-preview]');

  for (const option of catalog.options) {
    const type = option.dataset.productType;
    const incompatible = Boolean(category.value && type && category.value !== type);
    if (filter && incompatible && option.selected) catalog.value = '';
    option.hidden = option.disabled = incompatible && !option.selected;
  }

  const selected = catalog.selectedOptions[0];
  const src = selected?.dataset.previewUrl;
  preview.hidden = !src;
  const image = preview.querySelector('img');
  if (src) {
    if (image.getAttribute('src') !== src) image.src = src;
  } else {
    image.removeAttribute('src');
  }
  preview.querySelector('figcaption').textContent = src ? selected.textContent : '';
}

if (intake) {
  intake.querySelectorAll(productRow).forEach((row) => updateCatalogPreview(row));
  intake.addEventListener('change', (event) => {
    const field = event.target;
    const row = field.closest(productRow);
    if (!row) return;
    if (field.name.endsWith('catalog_image') && field.value) {
      const category = row.querySelector('[name$="product_type"]');
      const type = field.selectedOptions[0].dataset.productType;
      if (!category.value && Array.from(category.options).some((option) => option.value === type)) {
        category.value = type;
      }
      row.querySelector('[name$="reference"]').value = '';
    }
    if (field.name.endsWith('reference') && field.files.length) {
      row.querySelector('[name$="catalog_image"]').value = '';
    }
    updateCatalogPreview(row, field.name.endsWith('product_type'));
  });
}

if (intake?.querySelector('[data-product-template]')) {
  const container = intake.querySelector('[data-products]');
  const blueprint = intake.querySelector('[data-product-template]');
  const count = intake.elements.namedItem('products-TOTAL_FORMS');
  const add = intake.querySelector('[data-add-product]');
  const currency = new Intl.NumberFormat('vi-VN');
  const total = intake.querySelector('[data-intake-total]');
  const balance = intake.querySelector('[data-intake-balance]');
  const digits = (value) => /^\d+$/.test(value);
  function updateIntakeTotal() {
    const items = [intake.querySelector('[data-primary-product]'), ...container.querySelectorAll('[data-extra-product]:not([hidden])')];
    let sum = 0n;
    for (const item of items) {
      const price = item.querySelector('[name$="unit_price"]').value;
      const qty = item.querySelector('[name$="quantity"]').value || '1';
      if (!digits(price) || !digits(qty)) {
        total.value = '—';
        balance.value = '—';
        return;
      }
      sum += BigInt(price) * BigInt(qty);
    }
    const paid = intake.elements.namedItem('initial_payment').value;
    const remaining = sum - BigInt(digits(paid) ? paid : '0');
    total.value = currency.format(sum) + ' ₫';
    balance.value = remaining >= 0n ? currency.format(remaining) + ' ₫' : 'Đã nhận vượt tổng';
  }
  function updateAddButton() {
    add.disabled = container.querySelectorAll('[data-extra-product]:not([hidden])').length >= 10;
  }
  add.addEventListener('click', () => {
    const removed = container.querySelector('[data-extra-product][hidden]');
    const index = removed ? removed.querySelector('[name$="-DELETE"]').name.split('-')[1] : count.value;
    const markup = blueprint.innerHTML.replaceAll('__prefix__', index);
    if (removed) {
      removed.outerHTML = markup;
    } else {
      if (Number(index) >= 10) return;
      container.insertAdjacentHTML('beforeend', markup);
      count.value = String(Number(index) + 1);
    }
    const title = container.querySelector('[name="products-' + index + '-title"]');
    updateCatalogPreview(title.closest(productRow));
    title.focus();
    updateAddButton();
    updateIntakeTotal();
  });
  container.addEventListener('click', (event) => {
    const remove = event.target.closest('[data-remove-product]');
    if (!remove) return;
    const item = remove.closest('[data-extra-product]');
    item.querySelector('[name$="-DELETE"]').checked = true;
    item.hidden = true;
    add.focus();
    updateAddButton();
    updateIntakeTotal();
  });
  intake.addEventListener('input', updateIntakeTotal);
  updateAddButton();
  updateIntakeTotal();
}
