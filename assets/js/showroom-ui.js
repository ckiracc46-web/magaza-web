/* ==========================================================================
   İNCİ HOME — ORTAK SHOWROOM ARAYÜZÜ, LOGO YEDEĞİ VE SEÇİM LİSTESİ ÇEKMECESİ
   ========================================================================== */

(function (global) {
  'use strict';

  const STORAGE_KEY = 'inciHomeSelections';

  function formatTRY(amount) {
    const num = Number(amount) || 0;
    return new Intl.NumberFormat('tr-TR', {
      maximumFractionDigits: 0
    }).format(Math.round(num)) + ' ₺';
  }

  function calcInstallmentPlan(cashTotal, months) {
    const plans = (global.INCI_CATALOG && global.INCI_CATALOG.installmentPlans) || [
      { months: 3, multiplier: 1.04, label: '3 Taksit' },
      { months: 6, multiplier: 1.09, label: '6 Taksit' },
      { months: 9, multiplier: 1.14, label: '9 Taksit' },
      { months: 12, multiplier: 1.20, label: '12 Taksit' }
    ];
    const plan = plans.find(function (p) { return p.months === months; }) || plans[2] || plans[0];
    const total = Math.round((Number(cashTotal) || 0) * plan.multiplier);
    const monthly = Math.round(total / plan.months);
    return {
      months: plan.months,
      label: plan.label,
      total: total,
      monthly: monthly
    };
  }

  function getAllInstallmentSummaries(cashTotal) {
    const plans = (global.INCI_CATALOG && global.INCI_CATALOG.installmentPlans) || [];
    return plans.map(function (p) {
      const total = Math.round((Number(cashTotal) || 0) * p.multiplier);
      return {
        months: p.months,
        label: p.label,
        total: total,
        monthly: Math.round(total / p.months)
      };
    });
  }

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // Logo img hata verdiğinde (inci-home-logo.png henüz klasöre atılmadıysa)
  // src yoluna dokunmadan temiz kurumsal vektörel logo yedeğini gösterir
  function handleLogoError(imgEl) {
    if (!imgEl || imgEl.dataset.fallbackApplied) return;
    imgEl.dataset.fallbackApplied = '1';
    imgEl.style.display = 'none';
    const next = imgEl.nextElementSibling;
    if (next && next.classList.contains('brand-logo-fallback')) {
      next.style.display = 'inline-flex';
    }
  }

  function renderBrandLogoHTML() {
    const logoUrl = (global.INCI_CATALOG && global.INCI_CATALOG.brand && global.INCI_CATALOG.brand.logoUrl) || 'public/images/inci-home-logo.svg';
    return (
      '<img src="' + escapeHtml(logoUrl) + '" alt="İnci Home" class="brand-logo-img" onerror="window.InciUI && window.InciUI.handleLogoError(this)">' +
      '<span class="brand-logo-fallback" style="display:none;">' +
        '<svg class="brand-mark-svg" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
          '<rect width="40" height="40" rx="11" fill="#76A832"/>' +
          '<circle cx="20" cy="14" r="4.5" fill="#FFFFFF"/>' +
          '<path d="M11 28C11 23.0294 15.0294 19 20 19C24.9706 19 29 23.0294 29 28" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>' +
        '</svg>' +
        '<span class="brand-wordmark">' +
          '<span class="brand-wordmark-main">inci <span>home</span></span>' +
          '<span class="brand-wordmark-sub">showroom</span>' +
        '</span>' +
      '</span>'
    );
  }

  // Eksik ürün/galeri/kapak görselleri için temiz yer tutucu (dosya yolu korunur)
  function handleImageError(imgEl, label, fallbackSrc) {
    if (!imgEl) return;
    if (fallbackSrc && !imgEl.dataset.triedFallback && imgEl.getAttribute('src') !== fallbackSrc) {
      imgEl.dataset.triedFallback = '1';
      imgEl.src = fallbackSrc;
      return;
    }
    const wrap = imgEl.parentElement;
    if (!wrap || wrap.querySelector('.media-placeholder')) return;
    const expectedPath = imgEl.getAttribute('data-original-src') || imgEl.getAttribute('src') || '';
    imgEl.style.display = 'none';
    const box = document.createElement('div');
    box.className = 'media-placeholder';
    box.innerHTML =
      '<div class="media-placeholder-icon" aria-hidden="true">✦</div>' +
      '<div class="media-placeholder-title">' + escapeHtml(label || 'Görsel Hazırlanıyor') + '</div>' +
      '<div class="media-placeholder-hint">Görsel klasöre eklendiğinde otomatik görünür' +
      (expectedPath ? '<br><code>' + escapeHtml(expectedPath) + '</code>' : '') +
      '</div>';
    wrap.appendChild(box);
  }

  // Seçim Listesi (localStorage: inciHomeSelections)
  function getSelections() {
    try {
      const raw = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');
      if (!Array.isArray(raw)) return [];
      return raw.map(function (entry) {
        return {
          product: entry.product || 'İnci Home Ürünü',
          item: entry.item || entry.name || 'Parça',
          fabric: entry.fabric || 'MT11',
          fabricHex: entry.fabricHex || (global.INCI_CATALOG ? global.INCI_CATALOG.getFabric(entry.fabric).colorHex : '#C7C2B8'),
          qty: Math.max(1, parseInt(entry.qty, 10) || 1),
          unitPrice: Number(entry.unitPrice) || 0,
          image: entry.image || ''
        };
      });
    } catch (err) {
      return [];
    }
  }

  function saveSelections(list) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(list));
    } catch (err) {
      // ignore quota errors
    }
    updateSelectionBadges();
    renderSelectionDrawer();
  }

  function addSelections(newItems) {
    const existing = getSelections();
    newItems.forEach(function (ni) {
      const idx = existing.findIndex(function (ex) {
        return ex.product === ni.product && ex.item === ni.item && ex.fabric === ni.fabric;
      });
      if (idx >= 0) {
        existing[idx].qty += (ni.qty || 1);
        if (ni.unitPrice) existing[idx].unitPrice = ni.unitPrice;
        if (ni.image) existing[idx].image = ni.image;
      } else {
        existing.push({
          product: ni.product,
          item: ni.item,
          fabric: ni.fabric,
          fabricHex: ni.fabricHex || '#C7C2B8',
          qty: Math.max(1, ni.qty || 1),
          unitPrice: Number(ni.unitPrice) || 0,
          image: ni.image || ''
        });
      }
    });
    saveSelections(existing);
    return existing;
  }

  function updateSelectionBadges() {
    const list = getSelections();
    const totalCount = list.reduce(function (sum, x) { return sum + (x.qty || 0); }, 0);
    document.querySelectorAll('[data-selection-count]').forEach(function (el) {
      el.textContent = String(totalCount);
    });
  }

  // Toast
  let toastTimer = null;
  function showToast(msg) {
    let el = document.getElementById('inciToast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'inciToast';
      el.className = 'toast';
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add('show');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () {
      el.classList.remove('show');
    }, 2600);
  }

  // Drawer DOM kurulumu
  function ensureDrawer() {
    if (document.getElementById('selectionDrawer')) return;

    const backdrop = document.createElement('div');
    backdrop.id = 'drawerBackdrop';
    backdrop.className = 'drawer-backdrop';
    backdrop.addEventListener('click', closeDrawer);

    const drawer = document.createElement('aside');
    drawer.id = 'selectionDrawer';
    drawer.className = 'selection-drawer';
    drawer.setAttribute('aria-label', 'Seçim Listesi');
    drawer.innerHTML =
      '<div class="drawer-header">' +
        '<div>' +
          '<h3>Seçim Listesi</h3>' +
          '<div style="font-size:12px;color:var(--text-muted);" id="drawerSubtitle">0 parça seçili</div>' +
        '</div>' +
        '<button type="button" class="drawer-close" id="drawerCloseBtn" aria-label="Kapat">×</button>' +
      '</div>' +
      '<div class="drawer-body" id="drawerBody"></div>' +
      '<div class="drawer-footer" id="drawerFooter"></div>';

    document.body.appendChild(backdrop);
    document.body.appendChild(drawer);

    document.getElementById('drawerCloseBtn').addEventListener('click', closeDrawer);
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeDrawer();
    });
  }

  function openDrawer() {
    ensureDrawer();
    renderSelectionDrawer();
    document.body.classList.remove('menu-open');
    document.body.classList.add('drawer-open');
  }

  function closeDrawer() {
    document.body.classList.remove('drawer-open');
  }

  function renderSelectionDrawer() {
    const bodyEl = document.getElementById('drawerBody');
    const footerEl = document.getElementById('drawerFooter');
    const subEl = document.getElementById('drawerSubtitle');
    if (!bodyEl || !footerEl) return;

    const list = getSelections();
    const totalQty = list.reduce(function (s, x) { return s + x.qty; }, 0);
    const totalCash = list.reduce(function (s, x) { return s + (x.unitPrice * x.qty); }, 0);
    const inst9 = calcInstallmentPlan(totalCash, 9);

    if (subEl) {
      subEl.textContent = list.length + ' satır · ' + totalQty + ' parça';
    }

    if (list.length === 0) {
      bodyEl.innerHTML =
        '<div class="media-placeholder" style="border-radius:16px;min-height:240px;">' +
          '<div class="media-placeholder-icon">✦</div>' +
          '<div class="media-placeholder-title">Seçim listeniz henüz boş</div>' +
          '<div class="media-placeholder-hint">Oturma gruplarından parça ve kumaş seçip listenize eklediğinizde tek tıkla A4 satış PDF\'i alabilirsiniz.</div>' +
        '</div>';
      footerEl.innerHTML = '';
      return;
    }

    bodyEl.innerHTML = list.map(function (item, index) {
      const lineTotal = item.unitPrice * item.qty;
      return (
        '<div class="drawer-item" data-index="' + index + '">' +
          '<div class="drawer-item-thumb">' +
            (item.image
              ? '<img src="' + escapeHtml(item.image) + '" alt="' + escapeHtml(item.item) + '" onerror="this.style.display=\'none\'">'
              : '<span style="font-size:11px;color:var(--text-muted);">İnci</span>') +
          '</div>' +
          '<div class="drawer-item-info">' +
            '<div class="drawer-item-title">' + escapeHtml(item.product) + ' — ' + escapeHtml(item.item) + '</div>' +
            '<div class="drawer-item-sub">Kumaş: <strong>' + escapeHtml(item.fabric) + '</strong> · Birim: ' + formatTRY(item.unitPrice) + '</div>' +
            '<div class="drawer-item-price">' + formatTRY(lineTotal) + '</div>' +
          '</div>' +
          '<div class="drawer-item-controls">' +
            '<div class="drawer-qty-mini">' +
              '<button type="button" data-drawer-dec="' + index + '" aria-label="Azalt">−</button>' +
              '<span>' + item.qty + '</span>' +
              '<button type="button" data-drawer-inc="' + index + '" aria-label="Artır">+</button>' +
            '</div>' +
            '<button type="button" class="drawer-remove-btn" data-drawer-remove="' + index + '">Kaldır</button>' +
          '</div>' +
        '</div>'
      );
    }).join('');

    const waNumber = (global.INCI_CATALOG && global.INCI_CATALOG.brand.whatsappNumber) || '905065271946';
    const waLines = list.map(function (x) {
      return '- ' + x.product + ' / ' + x.item + ' (Kumaş: ' + x.fabric + ') x' + x.qty + ' = ' + formatTRY(x.unitPrice * x.qty);
    });
    const waText = 'Merhaba, İnci Home seçim listem için bilgi almak istiyorum:\n' + waLines.join('\n') + '\nPeşin Toplam: ' + formatTRY(totalCash);
    const waUrl = 'https://wa.me/' + waNumber + '?text=' + encodeURIComponent(waText);

    footerEl.innerHTML =
      '<div class="drawer-summary-row"><span>Peşin Toplam</span><strong>' + formatTRY(totalCash) + '</strong></div>' +
      '<div style="font-size:12px;color:var(--text-muted);margin-top:-6px;">9 Taksit: ' + formatTRY(inst9.monthly) + ' / ay (Toplam ' + formatTRY(inst9.total) + ')</div>' +
      '<input type="text" class="drawer-customer-input" id="drawerCustomerName" placeholder="Müşteri Adı Soyadı (Opsiyonel — PDF üzerinde görünür)">' +
      '<div class="drawer-actions">' +
        '<button type="button" class="btn btn-primary" id="drawerPdfBtn">A4 Müşteri Satış PDF\'i Oluştur</button>' +
        '<a class="btn btn-secondary" href="' + waUrl + '" target="_blank" rel="noopener">WhatsApp\'tan Paylaş</a>' +
        '<button type="button" class="btn btn-outline btn-sm" id="drawerClearBtn">Listeyi Temizle</button>' +
      '</div>';

    bodyEl.querySelectorAll('[data-drawer-inc]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const i = parseInt(btn.dataset.drawerInc, 10);
        const cur = getSelections();
        if (cur[i]) { cur[i].qty++; saveSelections(cur); }
      });
    });

    bodyEl.querySelectorAll('[data-drawer-dec]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const i = parseInt(btn.dataset.drawerDec, 10);
        const cur = getSelections();
        if (cur[i]) {
          if (cur[i].qty > 1) cur[i].qty--;
          else cur.splice(i, 1);
          saveSelections(cur);
        }
      });
    });

    bodyEl.querySelectorAll('[data-drawer-remove]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const i = parseInt(btn.dataset.drawerRemove, 10);
        const cur = getSelections();
        cur.splice(i, 1);
        saveSelections(cur);
      });
    });

    const clearBtn = document.getElementById('drawerClearBtn');
    if (clearBtn) {
      clearBtn.addEventListener('click', function () {
        saveSelections([]);
        showToast('Seçim listesi temizlendi');
      });
    }

    const pdfBtn = document.getElementById('drawerPdfBtn');
    if (pdfBtn) {
      pdfBtn.addEventListener('click', function () {
        if (!global.InciPDF) {
          showToast('PDF modülü yükleniyor, lütfen tekrar deneyin');
          return;
        }
        const customerName = (document.getElementById('drawerCustomerName') || {}).value || '';
        const items = getSelections().map(function (x) {
          return {
            name: x.product + ' — ' + x.item,
            image: x.image,
            fabricCode: x.fabric,
            fabricHex: x.fabricHex,
            qty: x.qty,
            unitPrice: x.unitPrice
          };
        });
        global.InciPDF.generateOfferPDF({
          title: 'Seçim Listesi Satış Teklifi',
          customerName: customerName.trim(),
          items: items,
          triggerButton: pdfBtn
        });
      });
    }
  }

  // Sayfa yüklendiğinde ortak event'leri bağla
  function initCommonUI() {
    ensureDrawer();
    updateSelectionBadges();

    // Logo slotlarını doldur
    document.querySelectorAll('[data-brand-logo]').forEach(function (slot) {
      slot.innerHTML = renderBrandLogoHTML();
      const logoImg = slot.querySelector('.brand-logo-img');
      if (logoImg) {
        logoImg.addEventListener('error', function () { handleLogoError(logoImg); });
        if (logoImg.complete && logoImg.naturalWidth === 0) {
          handleLogoError(logoImg);
        }
      }
    });

    // Seçim listesi butonlarını çekmeceye bağla
    document.querySelectorAll('[data-open-drawer]').forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        e.preventDefault();
        openDrawer();
      });
    });

    // Mobil menü
    const hamburgerBtn = document.getElementById('hamburgerBtn');
    const mobileMenu = document.getElementById('mobileMenu');
    if (hamburgerBtn && mobileMenu) {
      hamburgerBtn.addEventListener('click', function () {
        document.body.classList.toggle('menu-open');
      });
      mobileMenu.querySelectorAll('a').forEach(function (a) {
        a.addEventListener('click', function () {
          document.body.classList.remove('menu-open');
        });
      });
    }
  }

  document.addEventListener('DOMContentLoaded', initCommonUI);

  global.InciUI = {
    formatTRY: formatTRY,
    calcInstallmentPlan: calcInstallmentPlan,
    getAllInstallmentSummaries: getAllInstallmentSummaries,
    escapeHtml: escapeHtml,
    handleLogoError: handleLogoError,
    handleImageError: handleImageError,
    renderBrandLogoHTML: renderBrandLogoHTML,
    getSelections: getSelections,
    saveSelections: saveSelections,
    addSelections: addSelections,
    updateSelectionBadges: updateSelectionBadges,
    openDrawer: openDrawer,
    closeDrawer: closeDrawer,
    showToast: showToast
  };
})(window);
