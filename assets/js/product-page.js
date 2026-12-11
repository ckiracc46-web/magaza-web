/* ==========================================================================
   İNCİ HOME — OTURMA GRUBU DETAY & KONFİGÜRATÖR MOTORU
   - ekol-oturma-urun.html ve urun-detay.html sayfalarını tek merkezden yönetir
   - Ölçü bilgisi içermez
   - Gelecek 3D entegrasyonu için `model_3d_url` kontrolünü destekler
   - Mevcut görsel dosya yollarını korur, eksik görsellerde temiz yer tutucu gösterir
   ========================================================================== */

(function (global) {
  'use strict';

  function getQueryParam(name) {
    try {
      const params = new URLSearchParams(global.location.search);
      return params.get(name);
    } catch (err) {
      return null;
    }
  }

  function resolveProduct() {
    if (!global.INCI_CATALOG) return null;
    const bodyProductId = document.body.getAttribute('data-product-id');
    const queryProductId = getQueryParam('urun');
    const querySeries = getQueryParam('seri');

    if (bodyProductId) {
      return global.INCI_CATALOG.getProductById(bodyProductId);
    }
    if (queryProductId) {
      const exact = global.INCI_CATALOG.getProductById(queryProductId);
      if (exact) return exact;
    }
    if (querySeries) {
      const byCol = global.INCI_CATALOG.getProductByCollection(querySeries);
      if (byCol) return byCol;
    }
    return global.INCI_CATALOG.seatingGroups[0] || null;
  }

  function renderUnavailableRoomState(container) {
    const seri = getQueryParam('seri') || '';
    const oda = getQueryParam('oda') || 'Ürün';
    const waNum = (global.INCI_CATALOG && global.INCI_CATALOG.brand.whatsappNumber) || '905065271946';
    const waMsg = 'Merhaba, İnci Home ' + (seri ? seri + ' koleksiyonu ' : '') + oda + ' hakkında bilgi ve fiyat almak istiyorum.';
    container.innerHTML =
      '<div class="summary-card" style="max-width:720px;margin:40px auto;text-align:center;">' +
        '<span class="eyebrow">İnci Home Showroom</span>' +
        '<h1 style="margin:14px 0 12px;font-size:30px;">Katalog Detayı Hazırlanıyor</h1>' +
        '<p style="color:var(--text-secondary);margin-bottom:24px;">Bu ürün grubunun online konfigüratörü yakında eklenecektir. Güncel showroom fiyatı ve kumaş seçenekleri için WhatsApp üzerinden hemen bilgi alabilirsiniz.</p>' +
        '<div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap;">' +
          '<a class="btn btn-primary" href="https://wa.me/' + waNum + '?text=' + encodeURIComponent(waMsg) + '" target="_blank" rel="noopener">WhatsApp\'tan Bilgi Al</a>' +
          '<a class="btn btn-outline" href="anasayfa.html">Ana Sayfaya Dön</a>' +
        '</div>' +
      '</div>';
  }

  function initProductPage() {
    const mount = document.getElementById('productPageRoot');
    if (!mount || !global.INCI_CATALOG || !global.InciUI) return;

    const queryType = getQueryParam('oda');
    if (queryType && queryType !== 'oturma' && !document.body.getAttribute('data-product-id')) {
      renderUnavailableRoomState(mount);
      return;
    }

    const product = resolveProduct();
    if (!product) {
      renderUnavailableRoomState(mount);
      return;
    }

    document.title = 'inci home — ' + product.title;
    const footerLabel = document.getElementById('footerProductName');
    if (footerLabel) footerLabel.textContent = product.title;

    const backLink = document.getElementById('headerBackLink');
    if (backLink && product.collectionUrl) {
      backLink.href = product.collectionUrl;
    }

    const fabrics = product.fabricSlugs.map(function (slug) {
      return global.INCI_CATALOG.getFabric(slug);
    });

    // Parça durumu: başlangıçta standart takım adetleriyle başlar (tek tıkla PDF ve fiyat görünümü için)
    const state = {};
    product.modules.forEach(function (mod) {
      state[mod.id] = {
        fabricIndex: 0,
        qty: mod.defaultQty || 1
      };
    });

    const galleryImages = (product.galleryImages && product.galleryImages.length > 0)
      ? product.galleryImages
      : [product.coverImage];

    const installments = global.InciUI.getAllInstallmentSummaries(product.pricing.cashPrice);
    const installmentCardsHTML = installments.map(function (inst) {
      return (
        '<div class="installment-chip">' +
          '<strong>' + inst.label + ': ' + global.InciUI.formatTRY(inst.monthly) + ' / ay</strong>' +
          '<span>Toplam ' + global.InciUI.formatTRY(inst.total) + '</span>' +
        '</div>'
      );
    }).join('');

    const highlightsHTML = (product.highlights || []).map(function (h) {
      return '<span class="feature-chip">' + global.InciUI.escapeHtml(h) + '</span>';
    }).join('');

    // 3D modeli tanımlıysa (model_3d_url) otomatik 3D butonu göster
    const viewerHref = product.viewer3dUrl || 'ekol-3d.html?oda=oturma';
    const badge3DHTML = product.model_3d_url
      ? '<a href="' + global.InciUI.escapeHtml(viewerHref) + '" class="badge-3d-trigger" id="open3DViewerBtn">3D Odada İncele →</a>'
      : '';
    const action3DHTML = product.model_3d_url
      ? '<a href="' + global.InciUI.escapeHtml(viewerHref) + '" class="btn btn-dark">3D Oda Turu &amp; Renk Konfigüratörü</a>'
      : '';

    const thumbsHTML = galleryImages.map(function (src, idx) {
      return (
        '<button type="button" class="' + (idx === 0 ? 'active' : '') + '" data-gallery-idx="' + idx + '" data-src="' + global.InciUI.escapeHtml(src) + '" aria-label="Fotoğraf ' + (idx + 1) + '">' +
          '<img src="' + global.InciUI.escapeHtml(src) + '" data-original-src="' + global.InciUI.escapeHtml(src) + '" alt="" loading="lazy" onerror="window.InciUI.handleImageError(this, \'Görsel\', \'' + global.InciUI.escapeHtml(product.coverImage) + '\')">' +
        '</button>'
      );
    }).join('');

    mount.innerHTML =
      '<nav class="breadcrumb" aria-label="Konum">' +
        '<a href="anasayfa.html">Ana Sayfa</a>' +
        '<span>/</span>' +
        '<a href="' + global.InciUI.escapeHtml(product.collectionUrl) + '">' + global.InciUI.escapeHtml(product.collectionName) + '</a>' +
        '<span>/</span>' +
        '<strong style="color:var(--text-primary);">' + global.InciUI.escapeHtml(product.title) + '</strong>' +
      '</nav>' +

      '<section class="product-top-grid">' +
        '<div class="gallery-card">' +
          '<div class="gallery-main" id="galleryMainWrap">' +
            '<img id="mainImage" src="' + global.InciUI.escapeHtml(galleryImages[0]) + '" data-original-src="' + global.InciUI.escapeHtml(galleryImages[0]) + '" alt="' + global.InciUI.escapeHtml(product.title) + '" onerror="window.InciUI.handleImageError(this, \'' + global.InciUI.escapeHtml(product.title) + '\', \'' + global.InciUI.escapeHtml(product.coverImage) + '\')">' +
            '<div class="gallery-counter">Fotoğraf <span id="photoIndex">1</span> / ' + galleryImages.length + '</div>' +
            badge3DHTML +
          '</div>' +
          '<div class="gallery-thumbs" id="thumbs">' + thumbsHTML + '</div>' +
        '</div>' +

        '<div class="product-info-card">' +
          '<div>' +
            '<span class="eyebrow">' + global.InciUI.escapeHtml(product.collectionName) + ' — Oturma Odası</span>' +
            '<h1>' + global.InciUI.escapeHtml(product.title) + '</h1>' +
          '</div>' +
          '<p class="product-lead">' + global.InciUI.escapeHtml(product.shortDescription) + '</p>' +

          '<div class="price-showcase-box">' +
            '<div class="price-showcase-row">' +
              '<span class="price-showcase-label">Standart Takım (' + global.InciUI.escapeHtml(product.pricing.teamLabel) + ') Peşin</span>' +
              '<span class="price-showcase-cash" id="heroCashPrice">' + global.InciUI.formatTRY(product.pricing.cashPrice) + '</span>' +
            '</div>' +
            '<div class="price-installment-grid">' + installmentCardsHTML + '</div>' +
          '</div>' +

          '<div class="feature-chips">' + highlightsHTML + '</div>' +

          '<div class="info-actions">' +
            action3DHTML +
            '<button type="button" class="btn btn-primary btn-lg" id="quickPdfBtn">Tek Tıkla A4 Satış PDF\'i İndir</button>' +
            '<a class="btn btn-secondary" id="quickWhatsappBtn" href="#" target="_blank" rel="noopener">WhatsApp\'tan Bilgi &amp; Fiyat Al</a>' +
          '</div>' +
        '</div>' +
      '</section>' +

      '<section class="configurator-section">' +
        '<div class="section-header">' +
          '<div>' +
            '<span class="eyebrow">Parça &amp; Kumaş Seçimi</span>' +
            '<h2>Takımınızı Kişiselleştirin</h2>' +
            '<p>Her parça için kumaş kodunu ve adedi belirleyin. Seçiminize göre peşin/taksit tutarları ve A4 müşteri satış PDF\'i anlık güncellenir.</p>' +
          '</div>' +
        '</div>' +
        '<div class="items-grid" id="items"></div>' +
      '</section>' +

      '<section class="summary-section">' +
        '<div class="summary-card">' +
          '<div class="summary-header">' +
            '<div>' +
              '<span class="eyebrow">Seçim Özeti</span>' +
              '<h3 style="font-size:22px;margin-top:6px;">Seçilen Parçalar</h3>' +
            '</div>' +
            '<button type="button" class="btn btn-outline btn-sm" id="resetDefaultBtn">Standart Takıma Sıfırla</button>' +
          '</div>' +

          '<div class="summary-list" id="summaryList"></div>' +

          '<div class="summary-totals-bar" id="summaryTotalsBar"></div>' +

          '<details class="pdf-customer-note">' +
            '<summary>+ PDF için Müşteri Adı / Teklif Notu Ekle (Opsiyonel)</summary>' +
            '<div class="pdf-customer-fields">' +
              '<input type="text" id="pdfCustomerName" placeholder="Müşteri Adı Soyadı">' +
              '<input type="text" id="pdfCustomerNote" placeholder="Kısa teslimat veya kampanya notu">' +
            '</div>' +
          '</details>' +

          '<div class="summary-actions">' +
            '<button type="button" class="btn btn-primary btn-lg" id="addToListBtn">Seçim Listesine Ekle</button>' +
            '<button type="button" class="btn btn-secondary btn-lg" id="generatePdfBtn">A4 Satış PDF\'i Oluştur</button>' +
            '<a class="btn btn-outline btn-lg" id="whatsappBtn" href="#" target="_blank" rel="noopener">WhatsApp\'tan Fiyat Al</a>' +
          '</div>' +
        '</div>' +
      '</section>';

    // DOM Referansları
    const itemsEl = document.getElementById('items');
    const summaryListEl = document.getElementById('summaryList');
    const summaryTotalsEl = document.getElementById('summaryTotalsBar');
    const addToListBtn = document.getElementById('addToListBtn');
    const generatePdfBtn = document.getElementById('generatePdfBtn');
    const quickPdfBtn = document.getElementById('quickPdfBtn');
    const whatsappBtn = document.getElementById('whatsappBtn');
    const quickWhatsappBtn = document.getElementById('quickWhatsappBtn');
    const resetDefaultBtn = document.getElementById('resetDefaultBtn');
    const mainImageEl = document.getElementById('mainImage');
    const photoIndexEl = document.getElementById('photoIndex');
    const thumbsEl = document.getElementById('thumbs');

    function getPreviewSrc(mod, fabric) {
      return mod.photoBase + '-' + fabric.slug + '.jpg';
    }

    function getActiveOfferItems(useDefaultIfEmpty) {
      let chosen = product.modules.filter(function (m) { return state[m.id].qty > 0; });
      if (chosen.length === 0 && useDefaultIfEmpty) {
        chosen = product.modules.map(function (m) {
          return Object.assign({}, m, { _forcedQty: m.defaultQty || 1 });
        });
      }
      return chosen.map(function (m) {
        const s = state[m.id];
        const fab = fabrics[s.fabricIndex] || fabrics[0];
        const qty = m._forcedQty || s.qty;
        return {
          moduleId: m.id,
          product: product.title,
          item: m.name,
          name: product.title + ' — ' + m.name,
          fabricCode: fab.code,
          fabricHex: fab.colorHex,
          qty: qty,
          unitPrice: m.cashPrice,
          image: getPreviewSrc(m, fab),
          fallbackImage: m.fallbackImage || product.coverImage
        };
      });
    }

    function renderItems() {
      itemsEl.innerHTML = product.modules.map(function (mod) {
        const s = state[mod.id];
        const fabric = fabrics[s.fabricIndex] || fabrics[0];
        const previewSrc = getPreviewSrc(mod, fabric);
        const lineTotal = mod.cashPrice * s.qty;

        const swatchesHTML = fabrics.map(function (f, fi) {
          return (
            '<button type="button" class="swatch ' + (fi === s.fabricIndex ? 'selected' : '') + '"' +
              ' style="background-color:' + global.InciUI.escapeHtml(f.colorHex) + ';background-image:url(\'' + global.InciUI.escapeHtml(f.swatchUrl) + '\')"' +
              ' data-item="' + global.InciUI.escapeHtml(mod.id) + '" data-fabric="' + fi + '"' +
              ' aria-label="' + global.InciUI.escapeHtml(f.code) + '" title="' + global.InciUI.escapeHtml(f.code) + '"></button>'
          );
        }).join('');

        return (
          '<article class="piece-card ' + (s.qty > 0 ? 'is-selected' : '') + '">' +
            '<div class="piece-preview">' +
              '<img src="' + global.InciUI.escapeHtml(previewSrc) + '" data-original-src="' + global.InciUI.escapeHtml(previewSrc) + '" alt="' + global.InciUI.escapeHtml(mod.name + ' — ' + fabric.code) + '" loading="lazy" onerror="window.InciUI.handleImageError(this, \'' + global.InciUI.escapeHtml(mod.name + ' (' + fabric.code + ')') + '\', \'' + global.InciUI.escapeHtml(mod.fallbackImage || product.coverImage) + '\')">' +
            '</div>' +
            '<div class="piece-header">' +
              '<div class="piece-name">' + global.InciUI.escapeHtml(mod.name) + '</div>' +
              '<div class="piece-unit-price">' + global.InciUI.formatTRY(mod.cashPrice) + '</div>' +
            '</div>' +
            '<div>' +
              '<div class="piece-fabric-row">Kumaş Kodu: <strong>' + global.InciUI.escapeHtml(fabric.code) + '</strong></div>' +
              '<div class="swatches">' + swatchesHTML + '</div>' +
            '</div>' +
            '<div class="piece-footer">' +
              '<div class="piece-line-total">Ara Toplam: <strong>' + global.InciUI.formatTRY(lineTotal) + '</strong></div>' +
              '<div class="qty-control">' +
                '<button type="button" data-action="dec" data-item="' + global.InciUI.escapeHtml(mod.id) + '" ' + (s.qty === 0 ? 'disabled' : '') + ' aria-label="Azalt">−</button>' +
                '<span class="qty-val">' + s.qty + '</span>' +
                '<button type="button" data-action="inc" data-item="' + global.InciUI.escapeHtml(mod.id) + '" aria-label="Artır">+</button>' +
              '</div>' +
            '</div>' +
          '</article>'
        );
      }).join('');
    }

    function renderSummary() {
      const selected = getActiveOfferItems(false);
      const waNumber = global.INCI_CATALOG.brand.whatsappNumber;

      if (selected.length === 0) {
        summaryListEl.innerHTML = '<p class="summary-empty">Henüz bir parça seçmediniz — yukarıdan adet belirleyin veya standart takım için doğrudan A4 PDF oluşturun.</p>';
        summaryTotalsEl.innerHTML =
          '<div><div class="price-showcase-label">Seçili Peşin Toplam</div><div class="summary-total-cash">0 ₺</div></div>' +
          '<div class="summary-total-installment">Parça seçerek anlık taksit tutarını görebilirsiniz.</div>';
        addToListBtn.disabled = true;
        whatsappBtn.setAttribute('aria-disabled', 'true');
        whatsappBtn.href = '#';

        const defaultMsg = 'Merhaba, ' + product.title + ' hakkında fiyat ve kumaş bilgisi almak istiyorum.';
        quickWhatsappBtn.href = 'https://wa.me/' + waNumber + '?text=' + encodeURIComponent(defaultMsg);
        return;
      }

      const totalCash = selected.reduce(function (sum, x) { return sum + (x.unitPrice * x.qty); }, 0);
      const totalQty = selected.reduce(function (sum, x) { return sum + x.qty; }, 0);
      const inst9 = global.InciUI.calcInstallmentPlan(totalCash, 9);

      summaryListEl.innerHTML = selected.map(function (row) {
        return (
          '<div class="summary-row">' +
            '<div class="summary-row-meta"><strong>' + global.InciUI.escapeHtml(row.item) + '</strong> · Kumaş: ' + global.InciUI.escapeHtml(row.fabricCode) + ' · ' + row.qty + ' Adet</div>' +
            '<div class="summary-row-price">' + global.InciUI.formatTRY(row.unitPrice * row.qty) + '</div>' +
          '</div>'
        );
      }).join('');

      summaryTotalsEl.innerHTML =
        '<div>' +
          '<div class="price-showcase-label">Peşin Satış Toplamı (' + totalQty + ' Parça)</div>' +
          '<div class="summary-total-cash">' + global.InciUI.formatTRY(totalCash) + '</div>' +
        '</div>' +
        '<div class="summary-total-installment">' +
          '<strong>9 Taksit:</strong> ' + global.InciUI.formatTRY(inst9.monthly) + ' / ay<br>' +
          '<span>Taksitli Toplam: ' + global.InciUI.formatTRY(inst9.total) + '</span>' +
        '</div>';

      addToListBtn.disabled = false;
      whatsappBtn.removeAttribute('aria-disabled');

      const lines = selected.map(function (row) {
        return '- ' + row.item + ' (Kumaş: ' + row.fabricCode + ') x' + row.qty + ' = ' + global.InciUI.formatTRY(row.unitPrice * row.qty);
      });
      const message = 'Merhaba, ' + product.title + ' için bilgi almak istiyorum:\n' + lines.join('\n') + '\nPeşin Toplam: ' + global.InciUI.formatTRY(totalCash);
      const waHref = 'https://wa.me/' + waNumber + '?text=' + encodeURIComponent(message);
      whatsappBtn.href = waHref;
      quickWhatsappBtn.href = waHref;
    }

    function triggerProductPDF(btn) {
      if (!global.InciPDF) {
        global.InciUI.showToast('PDF modülü yükleniyor, lütfen tekrar deneyin');
        return;
      }
      const offerItems = getActiveOfferItems(true);
      const customerName = (document.getElementById('pdfCustomerName') || {}).value || '';
      const customerNote = (document.getElementById('pdfCustomerNote') || {}).value || '';
      global.InciPDF.generateOfferPDF({
        title: product.title,
        customerName: customerName,
        customerNote: customerNote,
        items: offerItems,
        triggerButton: btn
      });
    }

    // Event Listeners
    itemsEl.addEventListener('click', function (e) {
      const swatchBtn = e.target.closest('.swatch');
      if (swatchBtn) {
        const itemId = swatchBtn.dataset.item;
        state[itemId].fabricIndex = parseInt(swatchBtn.dataset.fabric, 10);
        renderItems();
        renderSummary();
        return;
      }
      const qtyBtn = e.target.closest('[data-action]');
      if (qtyBtn) {
        const itemId = qtyBtn.dataset.item;
        const action = qtyBtn.dataset.action;
        if (action === 'inc') state[itemId].qty++;
        if (action === 'dec' && state[itemId].qty > 0) state[itemId].qty--;
        renderItems();
        renderSummary();
      }
    });

    thumbsEl.addEventListener('click', function (e) {
      const btn = e.target.closest('button[data-src]');
      if (!btn) return;
      thumbsEl.querySelectorAll('button').forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');

      const wrap = document.getElementById('galleryMainWrap');
      const existingPlaceholder = wrap.querySelector('.media-placeholder');
      if (existingPlaceholder) existingPlaceholder.remove();
      mainImageEl.style.display = 'block';
      delete mainImageEl.dataset.triedFallback;
      mainImageEl.setAttribute('data-original-src', btn.dataset.src);
      mainImageEl.src = btn.dataset.src;

      const idx = parseInt(btn.dataset.galleryIdx, 10);
      if (photoIndexEl && !isNaN(idx)) {
        photoIndexEl.textContent = String(idx + 1);
      }
    });

    addToListBtn.addEventListener('click', function () {
      const selected = getActiveOfferItems(false);
      if (selected.length === 0) return;
      global.InciUI.addSelections(selected.map(function (row) {
        return {
          product: row.product,
          item: row.item,
          fabric: row.fabricCode,
          fabricHex: row.fabricHex,
          qty: row.qty,
          unitPrice: row.unitPrice,
          image: row.image
        };
      }));
      global.InciUI.showToast('Seçim listenize eklendi');
    });

    generatePdfBtn.addEventListener('click', function () { triggerProductPDF(generatePdfBtn); });
    quickPdfBtn.addEventListener('click', function () { triggerProductPDF(quickPdfBtn); });

    resetDefaultBtn.addEventListener('click', function () {
      product.modules.forEach(function (mod) {
        state[mod.id] = { fabricIndex: 0, qty: mod.defaultQty || 1 };
      });
      renderItems();
      renderSummary();
      global.InciUI.showToast('Standart takım seçimine sıfırlandı');
    });

    renderItems();
    renderSummary();
  }

  document.addEventListener('DOMContentLoaded', initProductPage);
})(window);
