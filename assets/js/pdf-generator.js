/* ==========================================================================
   İNCİ HOME — DİNAMİK ÇOK SAYFALI A4 MÜŞTERİ SATIŞ PDF MODÜLÜ
   Kurallar:
   - Üst bölümde İnci Home logosu (inci-home-logo.png + kurumsal SVG yedek)
   - Ölçü bilgisi KESİNLİKLE yer almaz
   - Sütunlar yalnızca: Ürün Adı / Görseli, Kumaş Kodu, Adet, Birim Fiyat, Ara Toplam
   - 1 üründen 15+ ürüne kadar otomatik sayfa bölme (page-break) ile tabloyu bozmadan
     alt toplam ve peşin/taksit hesabını eksiksiz çıkarır
   ========================================================================== */

(function (global) {
  'use strict';

  const JSPDF_CDN = 'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js';
  const H2C_CDN = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js';

  const imageCache = {};

  function loadScriptOnce(src, checkFn) {
    return new Promise(function (resolve, reject) {
      if (checkFn()) {
        resolve();
        return;
      }
      const existing = document.querySelector('script[src="' + src + '"]');
      if (existing) {
        existing.addEventListener('load', function () { resolve(); });
        existing.addEventListener('error', function () { reject(new Error('Script load failed: ' + src)); });
        return;
      }
      const s = document.createElement('script');
      s.src = src;
      s.async = true;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error('Script load failed: ' + src)); };
      document.head.appendChild(s);
    });
  }

  function ensureLibraries() {
    return Promise.all([
      loadScriptOnce(JSPDF_CDN, function () { return !!(global.jspdf && global.jspdf.jsPDF); }),
      loadScriptOnce(H2C_CDN, function () { return typeof global.html2canvas === 'function'; })
    ]);
  }

  // Büyük (7-11 MB) showroom görsellerini PDF için hafif ve keskin data URL'ye dönüştürür
  function toOptimizedDataUrl(url, maxW, maxH, asPng) {
    if (!url) return Promise.resolve(null);
    const cacheKey = url + '|' + maxW + 'x' + maxH + '|' + (asPng ? 'png' : 'jpg');
    if (Object.prototype.hasOwnProperty.call(imageCache, cacheKey)) {
      return Promise.resolve(imageCache[cacheKey]);
    }
    return new Promise(function (resolve) {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = function () {
        try {
          const nw = img.naturalWidth || img.width || 1;
          const nh = img.naturalHeight || img.height || 1;
          const ratio = Math.min(maxW / nw, maxH / nh, 1);
          const w = Math.max(1, Math.round(nw * ratio));
          const h = Math.max(1, Math.round(nh * ratio));
          const canvas = document.createElement('canvas');
          canvas.width = w;
          canvas.height = h;
          const ctx = canvas.getContext('2d');
          if (!asPng) {
            ctx.fillStyle = '#F4F2EC';
            ctx.fillRect(0, 0, w, h);
          }
          ctx.drawImage(img, 0, 0, w, h);
          const dataUrl = asPng ? canvas.toDataURL('image/png') : canvas.toDataURL('image/jpeg', 0.86);
          imageCache[cacheKey] = dataUrl;
          resolve(dataUrl);
        } catch (err) {
          imageCache[cacheKey] = null;
          resolve(null);
        }
      };
      img.onerror = function () {
        imageCache[cacheKey] = null;
        resolve(null);
      };
      img.src = url;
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

  function formatTRY(amount) {
    if (global.InciUI && global.InciUI.formatTRY) {
      return global.InciUI.formatTRY(amount);
    }
    return new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 0 }).format(Math.round(Number(amount) || 0)) + ' ₺';
  }

  function buildQuoteNumber() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, '0');
    const d = String(now.getDate()).padStart(2, '0');
    const rnd = String(Math.floor(1000 + Math.random() * 9000));
    return 'IH-' + y + m + d + '-' + rnd;
  }

  function formatDateTR(dateObj) {
    const d = dateObj || new Date();
    return String(d.getDate()).padStart(2, '0') + '.' +
      String(d.getMonth() + 1).padStart(2, '0') + '.' +
      d.getFullYear();
  }

  // Kurumsal logo bloğu (inci-home-logo.png yüklüyse onu, yoksa kurumsal vektörel yedeği basar)
  function buildLogoMarkup(logoDataUrl, compact) {
    if (logoDataUrl) {
      return '<img src="' + logoDataUrl + '" alt="İnci Home" style="height:' + (compact ? '30px' : '44px') + ';width:auto;max-width:190px;object-fit:contain;display:block;">';
    }
    const sz = compact ? 28 : 38;
    const titleSize = compact ? 16 : 21;
    return (
      '<div style="display:flex;align-items:center;gap:10px;">' +
        '<svg width="' + sz + '" height="' + sz + '" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">' +
          '<rect width="40" height="40" rx="10" fill="#76A832"/>' +
          '<circle cx="20" cy="14" r="4.5" fill="#FFFFFF"/>' +
          '<path d="M11 28C11 23.0294 15.0294 19 20 19C24.9706 19 29 23.0294 29 28" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>' +
        '</svg>' +
        '<div style="line-height:1.05;">' +
          '<div style="font-size:' + titleSize + 'px;font-weight:700;color:#111111;letter-spacing:-0.02em;">inci <span style="color:#76A832;">home</span></div>' +
          (compact ? '' : '<div style="font-size:9px;font-weight:600;letter-spacing:0.22em;text-transform:uppercase;color:#767676;margin-top:3px;">EVİNİZİN İNCİSİ</div>') +
        '</div>' +
      '</div>'
    );
  }

  // Satırları A4 sayfa yüksekliklerine göre dinamik olarak sayfalara böler (1 veya 15+ ürün için)
  function paginateRows(rows, hasCustomerMeta) {
    const firstPageMaxWithSummary = hasCustomerMeta ? 7 : 8;
    const firstPageMaxNoSummary = hasCustomerMeta ? 10 : 11;
    const contPageMaxWithSummary = 9;
    const contPageMaxNoSummary = 13;

    if (rows.length <= firstPageMaxWithSummary) {
      return [{ rows: rows, includeSummary: true, isFirst: true }];
    }

    const pages = [];
    let cursor = 0;

    // 1. sayfa (özet sonraki sayfalara kalacak)
    pages.push({
      rows: rows.slice(cursor, cursor + firstPageMaxNoSummary),
      includeSummary: false,
      isFirst: true
    });
    cursor += firstPageMaxNoSummary;

    // Devam sayfaları
    while (cursor < rows.length) {
      const remaining = rows.length - cursor;
      if (remaining <= contPageMaxWithSummary) {
        pages.push({
          rows: rows.slice(cursor),
          includeSummary: true,
          isFirst: false
        });
        cursor = rows.length;
      } else if (remaining <= contPageMaxNoSummary) {
        // Kalan satırlar bu sayfaya sığar ama özet + alt bilgi için yeni sayfa gerekir
        pages.push({
          rows: rows.slice(cursor),
          includeSummary: false,
          isFirst: false
        });
        cursor = rows.length;
        pages.push({
          rows: [],
          includeSummary: true,
          isFirst: false
        });
      } else {
        pages.push({
          rows: rows.slice(cursor, cursor + contPageMaxNoSummary),
          includeSummary: false,
          isFirst: false
        });
        cursor += contPageMaxNoSummary;
      }
    }

    return pages;
  }

  function buildTableMarkup(pageRows, startIndex) {
    const bodyRows = pageRows.map(function (row, idx) {
      const lineTotal = (Number(row.unitPrice) || 0) * (Number(row.qty) || 1);
      const rowBg = idx % 2 === 1 ? '#FAF9F6' : '#FFFFFF';
      const thumbMarkup = row.thumbDataUrl
        ? '<img src="' + row.thumbDataUrl + '" alt="" style="width:62px;height:42px;object-fit:contain;background:#F4F2EC;border-radius:6px;border:1px solid #E8E5DE;flex-shrink:0;">'
        : '<div style="width:62px;height:42px;background:#F4F2EC;border-radius:6px;border:1px solid #E8E5DE;display:flex;align-items:center;justify-content:center;font-size:9px;font-weight:600;color:#76A832;flex-shrink:0;">İNCİ</div>';

      return (
        '<tr style="background:' + rowBg + ';page-break-inside:avoid;break-inside:avoid;">' +
          '<td style="padding:9px 10px;border-bottom:1px solid #ECE9E2;vertical-align:middle;">' +
            '<div style="display:flex;align-items:center;gap:10px;">' +
              thumbMarkup +
              '<div style="min-width:0;">' +
                '<div style="font-size:11.5px;font-weight:600;color:#111111;line-height:1.3;">' + escapeHtml(row.name) + '</div>' +
                '<div style="font-size:9.5px;color:#767676;margin-top:2px;">#' + (startIndex + idx + 1) + '</div>' +
              '</div>' +
            '</div>' +
          '</td>' +
          '<td style="padding:9px 10px;border-bottom:1px solid #ECE9E2;vertical-align:middle;white-space:nowrap;">' +
            '<span style="display:inline-flex;align-items:center;gap:6px;background:#F5F4F0;border:1px solid #E4E1D9;border-radius:999px;padding:3px 9px;font-size:10.5px;font-weight:600;color:#111111;">' +
              '<span style="width:10px;height:10px;border-radius:50%;background:' + escapeHtml(row.fabricHex || '#C7C2B8') + ';border:1px solid rgba(0,0,0,0.18);display:inline-block;"></span>' +
              escapeHtml(row.fabricCode || '—') +
            '</span>' +
          '</td>' +
          '<td style="padding:9px 10px;border-bottom:1px solid #ECE9E2;vertical-align:middle;text-align:center;font-size:11.5px;font-weight:600;color:#111111;">' +
            escapeHtml(row.qty) +
          '</td>' +
          '<td style="padding:9px 10px;border-bottom:1px solid #ECE9E2;vertical-align:middle;text-align:right;font-size:11.5px;color:#333333;white-space:nowrap;font-variant-numeric:tabular-nums;">' +
            formatTRY(row.unitPrice) +
          '</td>' +
          '<td style="padding:9px 10px;border-bottom:1px solid #ECE9E2;vertical-align:middle;text-align:right;font-size:12px;font-weight:700;color:#111111;white-space:nowrap;font-variant-numeric:tabular-nums;">' +
            formatTRY(lineTotal) +
          '</td>' +
        '</tr>'
      );
    }).join('');

    return (
      '<table style="width:100%;border-collapse:collapse;border:1px solid #E8E5DE;border-radius:10px;overflow:hidden;">' +
        '<thead style="display:table-header-group;">' +
          '<tr style="background:#111111;color:#FFFFFF;">' +
            '<th style="padding:10px 10px;text-align:left;font-size:10px;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;width:44%;">Ürün Adı / Görseli</th>' +
            '<th style="padding:10px 10px;text-align:left;font-size:10px;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;width:16%;">Kumaş Kodu</th>' +
            '<th style="padding:10px 10px;text-align:center;font-size:10px;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;width:10%;">Adet</th>' +
            '<th style="padding:10px 10px;text-align:right;font-size:10px;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;width:15%;">Birim Fiyat</th>' +
            '<th style="padding:10px 10px;text-align:right;font-size:10px;font-weight:600;letter-spacing:0.06em;text-transform:uppercase;width:15%;">Ara Toplam</th>' +
          '</tr>' +
        '</thead>' +
        '<tbody>' + bodyRows + '</tbody>' +
      '</table>'
    );
  }

  function buildSummaryMarkup(totalQty, totalCash, installments) {
    const instCards = installments.map(function (plan) {
      return (
        '<div style="background:#FFFFFF;border:1px solid #E8E5DE;border-radius:8px;padding:9px 11px;">' +
          '<div style="font-size:9.5px;font-weight:600;color:#767676;text-transform:uppercase;letter-spacing:0.05em;">' + escapeHtml(plan.label) + '</div>' +
          '<div style="font-size:12.5px;font-weight:700;color:#111111;margin-top:2px;font-variant-numeric:tabular-nums;">' + formatTRY(plan.monthly) + ' <span style="font-size:9.5px;font-weight:500;color:#555555;">/ ay</span></div>' +
          '<div style="font-size:9.5px;color:#767676;margin-top:1px;">Toplam: ' + formatTRY(plan.total) + '</div>' +
        '</div>'
      );
    }).join('');

    return (
      '<div class="pdf-totals-wrap" style="margin-top:18px;background:#FAF9F6;border:1.5px solid #E8E5DE;border-radius:12px;padding:16px 18px;page-break-inside:avoid;break-inside:avoid;">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:16px;padding-bottom:14px;border-bottom:1px solid #E8E5DE;">' +
          '<div>' +
            '<div style="font-size:10px;font-weight:600;letter-spacing:0.08em;text-transform:uppercase;color:#767676;">Toplam Parça Adedi</div>' +
            '<div style="font-size:15px;font-weight:700;color:#111111;margin-top:2px;">' + totalQty + ' Adet</div>' +
          '</div>' +
          '<div style="text-align:right;background:#F1F7E8;border:1px solid rgba(118,168,50,0.35);border-radius:10px;padding:10px 18px;">' +
            '<div style="font-size:10px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#5C8524;">Peşin Satış Toplamı</div>' +
            '<div style="font-size:23px;font-weight:700;color:#76A832;line-height:1.15;margin-top:2px;font-variant-numeric:tabular-nums;">' + formatTRY(totalCash) + '</div>' +
          '</div>' +
        '</div>' +
        '<div style="margin-top:12px;">' +
          '<div style="font-size:10px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#555555;margin-bottom:8px;">Taksitli Ödeme Seçenekleri</div>' +
          '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;">' + instCards + '</div>' +
        '</div>' +
      '</div>'
    );
  }

  function buildFooterMarkup(brand, pageNum, totalPages, isLastPage) {
    return (
      '<div style="margin-top:auto;padding-top:14px;border-top:1px solid #E8E5DE;display:flex;justify-content:space-between;align-items:flex-end;gap:12px;font-size:9.5px;color:#666666;">' +
        '<div>' +
          '<div style="font-weight:600;color:#111111;">' + escapeHtml(brand.name) + ' Showroom · ' + escapeHtml(brand.address) + '</div>' +
          '<div style="margin-top:2px;">WhatsApp: ' + escapeHtml(brand.phoneDisplay) + ' · Instagram: ' + escapeHtml(brand.instagramHandle) + '</div>' +
          (isLastPage ? '<div style="margin-top:3px;color:#888888;font-size:9px;">* İşbu teklif formu düzenlendiği tarihten itibaren 7 gün süreyle geçerlidir. Fiyatlara KDV dahildir.</div>' : '') +
        '</div>' +
        '<div style="font-weight:600;color:#111111;white-space:nowrap;">Sayfa ' + pageNum + ' / ' + totalPages + '</div>' +
      '</div>'
    );
  }

  function buildPaginatedHTML(opts, preparedRows, logoDataUrl) {
    const brand = (global.INCI_CATALOG && global.INCI_CATALOG.brand) || {
      name: 'İnci Home',
      tagline: 'Evinizin İncisi',
      address: 'Turgut Özal Bulvarı, Onikişubat / Kahramanmaraş',
      phoneDisplay: '0506 527 19 46',
      instagramHandle: '@incihomemaras'
    };

    const quoteNo = buildQuoteNumber();
    const dateStr = formatDateTR(new Date());
    const customerName = (opts.customerName || '').trim();
    const customerNote = (opts.customerNote || '').trim();
    const hasCustomerMeta = !!(customerName || customerNote);

    const totalQty = preparedRows.reduce(function (s, r) { return s + (Number(r.qty) || 1); }, 0);
    const totalCash = preparedRows.reduce(function (s, r) { return s + ((Number(r.unitPrice) || 0) * (Number(r.qty) || 1)); }, 0);
    const installments = global.InciUI
      ? global.InciUI.getAllInstallmentSummaries(totalCash)
      : [
          { label: '3 Taksit', monthly: Math.round(totalCash * 1.04 / 3), total: Math.round(totalCash * 1.04) },
          { label: '6 Taksit', monthly: Math.round(totalCash * 1.09 / 6), total: Math.round(totalCash * 1.09) },
          { label: '9 Taksit', monthly: Math.round(totalCash * 1.14 / 9), total: Math.round(totalCash * 1.14) },
          { label: '12 Taksit', monthly: Math.round(totalCash * 1.20 / 12), total: Math.round(totalCash * 1.20) }
        ];

    const pages = paginateRows(preparedRows, hasCustomerMeta);
    const totalPages = pages.length;
    let runningIndex = 0;

    return pages.map(function (page, pIdx) {
      const pageNum = pIdx + 1;
      const isLast = pageNum === totalPages;

      const headerMarkup = page.isFirst
        ? (
          '<div style="display:flex;justify-content:space-between;align-items:center;gap:16px;padding-bottom:14px;border-bottom:3px solid #76A832;">' +
            '<div>' + buildLogoMarkup(logoDataUrl, false) + '</div>' +
            '<div style="text-align:right;">' +
              '<div style="font-size:15px;font-weight:700;color:#111111;letter-spacing:0.03em;">MÜŞTERİ SATIŞ TEKLİFİ</div>' +
              '<div style="font-size:10.5px;color:#555555;margin-top:3px;">Tarih: <strong>' + dateStr + '</strong> · Teklif No: <strong>' + quoteNo + '</strong></div>' +
            '</div>' +
          '</div>' +
          '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin:14px 0 12px;">' +
            '<div style="font-size:15px;font-weight:700;color:#111111;">' + escapeHtml(opts.title || 'İnci Home Satış Teklifi') + '</div>' +
            '<div style="font-size:10.5px;font-weight:600;color:#76A832;background:#F1F7E8;border:1px solid rgba(118,168,50,0.3);padding:4px 10px;border-radius:999px;">' + preparedRows.length + ' Kalem · ' + totalQty + ' Parça</div>' +
          '</div>' +
          (hasCustomerMeta
            ? '<div style="background:#FAF9F6;border:1px solid #E8E5DE;border-radius:8px;padding:9px 12px;margin-bottom:12px;display:flex;justify-content:space-between;gap:14px;font-size:10.5px;color:#333333;">' +
                (customerName ? '<div><span style="color:#767676;">Müşteri:</span> <strong>' + escapeHtml(customerName) + '</strong></div>' : '') +
                (customerNote ? '<div><span style="color:#767676;">Not:</span> ' + escapeHtml(customerNote) + '</div>' : '') +
              '</div>'
            : '')
        )
        : (
          '<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;padding-bottom:10px;margin-bottom:14px;border-bottom:2px solid #76A832;">' +
            '<div>' + buildLogoMarkup(logoDataUrl, true) + '</div>' +
            '<div style="text-align:right;font-size:10px;color:#555555;">' +
              '<strong>' + escapeHtml(opts.title || 'Müşteri Satış Teklifi') + '</strong> · Teklif No: ' + quoteNo + ' (Devam)' +
            '</div>' +
          '</div>'
        );

      const tableMarkup = page.rows.length > 0 ? buildTableMarkup(page.rows, runningIndex) : '';
      runningIndex += page.rows.length;

      const summaryMarkup = page.includeSummary ? buildSummaryMarkup(totalQty, totalCash, installments) : '';
      const footerMarkup = buildFooterMarkup(brand, pageNum, totalPages, isLast);

      return (
        '<section class="inci-pdf-page" style="width:794px;height:1123px;background:#FFFFFF;color:#111111;font-family:\'Poppins\',Arial,sans-serif;padding:34px 36px 28px;box-sizing:border-box;display:flex;flex-direction:column;position:relative;overflow:hidden;">' +
          headerMarkup +
          tableMarkup +
          summaryMarkup +
          footerMarkup +
        '</section>'
      );
    }).join('');
  }

  function openPrintFallback(pagesHTML, title) {
    const win = global.open('', '_blank', 'width=900,height=1100');
    if (!win) {
      if (global.InciUI) global.InciUI.showToast('Açılır pencere engellendi — lütfen izin verip tekrar deneyin');
      return;
    }
    win.document.open();
    win.document.write(
      '<!DOCTYPE html><html lang="tr"><head><meta charset="UTF-8">' +
      '<title>' + escapeHtml(title || 'İnci Home Satış Teklifi') + '</title>' +
      '<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">' +
      '<style>' +
        '@page { size: A4 portrait; margin: 0; }' +
        'body { margin: 0; padding: 0; background: #EAE8E2; font-family: "Poppins", Arial, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }' +
        '.inci-pdf-page { margin: 16px auto; box-shadow: 0 8px 28px rgba(0,0,0,0.12); page-break-after: always; break-after: page; }' +
        '.inci-pdf-page:last-child { page-break-after: auto; break-after: auto; }' +
        '@media print { body { background: #FFFFFF; } .inci-pdf-page { margin: 0; box-shadow: none; } }' +
      '</style></head><body>' +
      pagesHTML +
      '<script>window.onload=function(){setTimeout(function(){window.print();},400);};<\/script>' +
      '</body></html>'
    );
    win.document.close();
  }

  function slugifyFilename(text) {
    return String(text || 'Satis-Teklifi')
      .replace(/ğ/g, 'g').replace(/Ğ/g, 'G')
      .replace(/ü/g, 'u').replace(/Ü/g, 'U')
      .replace(/ş/g, 's').replace(/Ş/g, 'S')
      .replace(/ı/g, 'i').replace(/İ/g, 'I')
      .replace(/ö/g, 'o').replace(/Ö/g, 'O')
      .replace(/ç/g, 'c').replace(/Ç/g, 'C')
      .replace(/[^a-zA-Z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '');
  }

  async function generateOfferPDF(options) {
    const opts = options || {};
    const items = Array.isArray(opts.items) ? opts.items.filter(function (x) { return (Number(x.qty) || 0) > 0; }) : [];
    if (items.length === 0) {
      if (global.InciUI) global.InciUI.showToast('PDF oluşturmak için en az 1 ürün seçilmelidir');
      return;
    }

    const triggerBtn = opts.triggerButton || null;
    const origBtnText = triggerBtn ? triggerBtn.textContent : '';
    if (triggerBtn) {
      triggerBtn.disabled = true;
      triggerBtn.textContent = 'A4 PDF Hazırlanıyor...';
    }

    let sandbox = null;
    try {
      const logoUrl = (global.INCI_CATALOG && global.INCI_CATALOG.brand.logoUrl) || 'public/images/inci-home-logo.svg';
      const logoPromise = toOptimizedDataUrl(logoUrl, 420, 140, true);
      const rowPromises = items.map(async function (item) {
        let thumbDataUrl = await toOptimizedDataUrl(item.image, 180, 120, false);
        if (!thumbDataUrl && item.fallbackImage) {
          thumbDataUrl = await toOptimizedDataUrl(item.fallbackImage, 180, 120, false);
        }
        return {
          name: item.name,
          fabricCode: item.fabricCode,
          fabricHex: item.fabricHex,
          qty: Number(item.qty) || 1,
          unitPrice: Number(item.unitPrice) || 0,
          thumbDataUrl: thumbDataUrl
        };
      });

      const results = await Promise.all([logoPromise, Promise.all(rowPromises)]);
      const logoDataUrl = results[0];
      const preparedRows = results[1];
      const pagesHTML = buildPaginatedHTML(opts, preparedRows, logoDataUrl);

      // Kütüphaneleri yükle ve her A4 sayfayı 1:1 kesin sayfa sınırıyla PDF'e bas
      await ensureLibraries();

      sandbox = document.createElement('div');
      sandbox.style.position = 'fixed';
      sandbox.style.left = '-10000px';
      sandbox.style.top = '0';
      sandbox.style.zIndex = '-1';
      sandbox.innerHTML = pagesHTML;
      document.body.appendChild(sandbox);

      if (document.fonts && document.fonts.ready) {
        await document.fonts.ready;
      }

      const pageEls = sandbox.querySelectorAll('.inci-pdf-page');
      const jsPDFCtor = global.jspdf.jsPDF;
      const doc = new jsPDFCtor({
        orientation: 'portrait',
        unit: 'mm',
        format: 'a4',
        compress: true
      });

      for (let i = 0; i < pageEls.length; i++) {
        const canvas = await global.html2canvas(pageEls[i], {
          scale: 2,
          useCORS: true,
          backgroundColor: '#FFFFFF',
          logging: false,
          width: 794,
          height: 1123
        });
        const imgData = canvas.toDataURL('image/jpeg', 0.92);
        if (i > 0) doc.addPage('a4', 'portrait');
        doc.addImage(imgData, 'JPEG', 0, 0, 210, 297, undefined, 'FAST');
      }

      const filename = 'Inci-Home-' + slugifyFilename(opts.title || 'Satis-Teklifi') + '.pdf';
      doc.save(filename);

      if (global.InciUI) {
        global.InciUI.showToast('A4 Müşteri Satış PDF\'i indirildi (' + pageEls.length + ' sayfa)');
      }
    } catch (err) {
      // file:// güvenlik kısıtı veya çevrimdışı durumda kurumsal A4 yazdırma yedeğine düşer
      try {
        const fallbackRows = items.map(function (item) {
          return {
            name: item.name,
            fabricCode: item.fabricCode,
            fabricHex: item.fabricHex,
            qty: Number(item.qty) || 1,
            unitPrice: Number(item.unitPrice) || 0,
            thumbDataUrl: item.image || null
          };
        });
        const pagesHTML = buildPaginatedHTML(opts, fallbackRows, null);
        openPrintFallback(pagesHTML, opts.title);
      } catch (innerErr) {
        if (global.InciUI) global.InciUI.showToast('PDF oluşturulurken bir sorun oluştu');
      }
    } finally {
      if (sandbox && sandbox.parentNode) {
        sandbox.parentNode.removeChild(sandbox);
      }
      if (triggerBtn) {
        triggerBtn.disabled = false;
        triggerBtn.textContent = origBtnText;
      }
    }
  }

  global.InciPDF = {
    generateOfferPDF: generateOfferPDF,
    _paginateRows: paginateRows
  };
})(window);
