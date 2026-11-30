'use strict';
// Modül asistanı: hesap adımlarını spotlight + baloncuk ile adım adım gösterir.
// Adımlar /api/web/docs/{tab}?module=... ucundaki "rehber" alanından gelir; uç
// yanıt vermezse form alanlarından ve "Çalışma adımları" metinlerinden türetilir.
(() => {
  const tab = Number(document.body.dataset.tab);
  const DEPO = 'harezmi-guide';
  const DEPO_KAPALI = DEPO + '-tumu-kapali';
  // Hesap formu olmayan (Alpine ile çalışan) U değeri ekranının sabit adımları.
  const OZEL_ADIMLAR = {
    1: [
      { baslik: 'U değeri ve Glaser hesabı',
        metin: 'Bu ekran TS 825 uyumlu ısıl performans hesabı yapar: katmanları girin; U değeri ve yoğuşma (Glaser) analizi anında güncellenir.',
        hedef: '[data-tour="baslik"]' },
      { baslik: 'Proje ve bileşen bilgisi',
        metin: 'Proje adını, şehri ve bileşen tipini (dış duvar, çatı, döşeme…) seçin. Şehir seçimi kış dış sıcaklığını belirler.',
        hedef: '[data-tour="proje"]' },
      { baslik: 'Kapı ve pencereler',
        metin: 'Saydam bileşenlerin kod ve U değerlerini girin; alan ağırlıklı ortalama U hesabına eklenir.',
        hedef: '[data-tour="saydamlar"]' },
      { baslik: 'Katmanlar',
        metin: 'Duvar kesitini dıştan içe doğru sıralayın. Malzeme seçimi λ değerini getirir, kalınlık cm cinsindendir. Sürükleyerek sırayı değiştirebilirsiniz.',
        hedef: '[data-tour="katmanlar"]' },
      { baslik: 'İç ve dış ortam',
        metin: 'İç sıcaklık (Ti) ve bağıl nem değerleri Glaser yoğuşma kontrolünde kullanılır.',
        hedef: '[data-tour="sicaklik"]' },
      { baslik: 'Hesapla',
        metin: 'Hesapla düğmesi U değerini, ısı kaybını ve katman sıcaklık/buhar basıncı grafiğini yeniler.',
        hedef: '[data-tour="hesapla"]' },
      { baslik: 'Sonuç ve Glaser grafiği',
        metin: 'U değeri sınır değerin altında mı, kesitte yoğuşma var mı? Grafikte gerçek buhar basıncı doygunluk basıncını aşmamalıdır.',
        hedef: '[data-tour="analiz"]' },
      { baslik: 'Yöntem ve standartlar',
        metin: '"ℹ" düğmesi TS 825, ISO 13788 ve Glaser yönteminin formüllerini, standartlarını ve kaynak makalelerini açar.',
        hedef: '#docs-open' },
    ],
  };

  let adimlar = [];
  let sira = 0;
  let acik = false;
  let modul = '';
  let odak = null;
  let katman = null, leke = null, balon = null, adimEtiketi = null;
  let baslikEl = null, metinEl = null, ileriBtn = null, geriBtn = null, aslaKutu = null;
  let konumZamanlayici = null;
  const belgeOnbellek = new Map();

  const depoAnahtari = () => `${DEPO}-${tab}-${modul || 'sekme'}`;
  const kapaliMi = () => {
    try { return localStorage.getItem(depoAnahtari()) === '1' || localStorage.getItem(DEPO_KAPALI) === '1'; }
    catch { return false; }
  };
  const kapatKaydet = () => { try { localStorage.setItem(depoAnahtari(), '1'); } catch {} };

  function seciliModul() {
    const select = document.getElementById('module-select');
    if (select && select.value) return select.value;
    return new URLSearchParams(location.search).get('module') || '';
  }

  function hedefBul(hedef) {
    if (!hedef) return null;
    if (hedef instanceof Element) return hedef;
    try { return document.querySelector(hedef); } catch { return null; }
  }

  function gorunurMu(el) {
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }

  function belgeGetir(module) {
    const anahtar = tab + '|' + (module || '');
    if (!belgeOnbellek.has(anahtar)) {
      const istek = fetch('/api/web/docs/' + tab + (module ? '?module=' + encodeURIComponent(module) : ''))
        .then(r => (r.ok ? r.json() : null)).catch(() => null);
      belgeOnbellek.set(anahtar, istek);
    }
    return belgeOnbellek.get(anahtar);
  }

  // Eşzamansız çizilen çalışma alanı yerleşene kadar kısa süre bekler.
  function bekle(secici, limit = 5000) {
    return new Promise(cozum => {
      const baslangic = Date.now();
      const kontrol = () => {
        if (document.querySelector(secici)) return cozum(true);
        if (Date.now() - baslangic > limit) return cozum(false);
        setTimeout(kontrol, 150);
      };
      kontrol();
    });
  }

  function kur() {
    if (katman) return;
    katman = document.createElement('div');
    katman.className = 'guide-layer';
    katman.id = 'guide-layer';
    katman.hidden = true;
    leke = document.createElement('div');
    leke.className = 'guide-spot';
    leke.hidden = true;
    balon = document.createElement('div');
    balon.className = 'guide-bubble';
    balon.id = 'guide-bubble';
    balon.tabIndex = -1;
    balon.setAttribute('role', 'dialog');
    balon.setAttribute('aria-labelledby', 'guide-title');
    balon.setAttribute('aria-describedby', 'guide-text');
    adimEtiketi = document.createElement('p');
    adimEtiketi.className = 'guide-step';
    baslikEl = document.createElement('h3');
    baslikEl.id = 'guide-title';
    metinEl = document.createElement('p');
    metinEl.id = 'guide-text';
    const alt = document.createElement('div');
    alt.className = 'guide-actions';
    aslaKutu = document.createElement('input');
    aslaKutu.type = 'checkbox';
    aslaKutu.id = 'guide-never';
    const aslaEtiket = document.createElement('label');
    aslaEtiket.className = 'guide-never';
    aslaEtiket.htmlFor = 'guide-never';
    aslaEtiket.append(aslaKutu, document.createTextNode(' Bu modülde bir daha gösterme'));
    geriBtn = document.createElement('button');
    geriBtn.type = 'button';
    geriBtn.className = 'btn secondary small';
    geriBtn.textContent = '← Geri';
    geriBtn.onclick = geri;
    ileriBtn = document.createElement('button');
    ileriBtn.type = 'button';
    ileriBtn.className = 'btn small';
    ileriBtn.onclick = ileri;
    const atlaBtn = document.createElement('button');
    atlaBtn.type = 'button';
    atlaBtn.className = 'btn secondary small';
    atlaBtn.textContent = 'Atla';
    atlaBtn.onclick = () => kapat(aslaKutu.checked);
    const dugmeler = document.createElement('div');
    dugmeler.className = 'guide-buttons';
    dugmeler.append(geriBtn, ileriBtn, atlaBtn);
    alt.append(aslaEtiket, dugmeler);
    balon.append(adimEtiketi, baslikEl, metinEl, alt);
    katman.append(leke, balon);
    document.body.append(katman);
  }


  function yerlestir() {
    if (!acik || !balon) return;
    const adim = adimlar[sira];
    if (!adim) return;
    const hedef = gorunurMu(adim._hedef) ? adim._hedef : null;
    const bw = balon.offsetWidth;
    const bh = balon.offsetHeight;
    if (!hedef) {
      leke.hidden = true;
      balon.style.left = Math.max(12, (window.innerWidth - bw) / 2) + 'px';
      balon.style.top = Math.max(12, (window.innerHeight - bh) / 2) + 'px';
      return;
    }
    const r = hedef.getBoundingClientRect();
    const pad = 6;
    leke.hidden = false;
    leke.style.left = (r.left - pad) + 'px';
    leke.style.top = (r.top - pad) + 'px';
    leke.style.width = (r.width + pad * 2) + 'px';
    leke.style.height = (r.height + pad * 2) + 'px';
    const alta = r.bottom + bh + 24 < window.innerHeight;
    const top = alta ? r.bottom + 14 : Math.max(12, r.top - bh - 14);
    let left = r.left + r.width / 2 - bw / 2;
    left = Math.min(Math.max(12, left), window.innerWidth - bw - 12);
    balon.style.left = left + 'px';
    balon.style.top = top + 'px';
  }

  function adimiGoster() {
    const adim = adimlar[sira];
    if (!adim) return;
    adim._hedef = hedefBul(adim.hedef);
    if (!gorunurMu(adim._hedef)) adim._hedef = null;
    adimEtiketi.textContent = `Adım ${sira + 1} / ${adimlar.length}`;
    baslikEl.textContent = adim.baslik || 'Rehber';
    metinEl.textContent = adim.metin || '';
    geriBtn.disabled = sira === 0;
    ileriBtn.textContent = sira === adimlar.length - 1 ? 'Bitir ✓' : 'İleri →';
    if (adim._hedef) {
      const r = adim._hedef.getBoundingClientRect();
      if (r.top < 90 || r.bottom > window.innerHeight - 130) {
        adim._hedef.scrollIntoView({ block: 'center', behavior: 'smooth' });
      }
    }
    requestAnimationFrame(yerlestir);
    clearTimeout(konumZamanlayici);
    konumZamanlayici = setTimeout(yerlestir, 340);
    const odakHedefi = adim._hedef && /^(INPUT|SELECT|TEXTAREA)$/.test(adim._hedef.tagName)
      ? adim._hedef : balon;
    try { odakHedefi.focus({ preventScroll: true }); } catch {}
  }

  function ileri() {
    if (sira >= adimlar.length - 1) { kapat(aslaKutu.checked); return; }
    sira += 1;
    adimiGoster();
  }

  function geri() {
    if (sira > 0) { sira -= 1; adimiGoster(); }
  }

  function tuslar(e) {
    if (!acik) return;
    if (e.key === 'Escape') { e.stopPropagation(); kapat(false); return; }
    if (!balon.contains(e.target)) return;
    if (e.key === 'ArrowRight') { e.preventDefault(); ileri(); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); geri(); }
  }

  function kapat(kaydet) {
    if (!acik) return;
    if (kaydet) kapatKaydet();
    acik = false;
    if (katman) katman.hidden = true;
    document.body.classList.remove('guide-acik');
    const dugme = document.getElementById('guide-open');
    if (dugme) dugme.removeAttribute('hidden');
    document.removeEventListener('keydown', tuslar);
    window.removeEventListener('resize', yerlestir);
    window.removeEventListener('scroll', yerlestir, true);
    if (odak && document.contains(odak)) { try { odak.focus({ preventScroll: true }); } catch {} }
  }

  // Hesap formu olmayan sekmelerde belge metinlerinden okunur adımlar üretir.
  function yedekAdimlar(belge) {
    const liste = [];
    const basliklar = document.querySelector('.page-heading h1');
    const aciklama = document.getElementById('page-description');
    const yontem = (belge && belge.yontem ? belge.yontem : (aciklama ? aciklama.textContent : '')).trim();
    liste.push({
      baslik: (belge && belge.baslik) || (basliklar ? basliklar.textContent.trim() : 'Bu ekran'),
      metin: yontem || 'Ekranı adım adım kullanmak için aşağıdaki adımları izleyin.',
      hedef: '.page-heading',
    });
    const paneller = [...document.querySelectorAll('#workspace .panel')];
    const kullanim = (belge && belge.kullanim) || [];
    kullanim.slice(0, 4).forEach((metin, i) => {
      const panel = paneller[Math.min(i, Math.max(paneller.length - 1, 0))];
      liste.push({ baslik: `Adım ${i + 1}`, metin, hedef: panel || null });
    });
    if (!kullanim.length && paneller.length) {
      liste.push({ baslik: 'Çalışma alanı', metin: 'Formu doldurup işlemi tamamlayın; sonuçlar aynı ekranda listelenir.', hedef: paneller[0] });
    }
    liste.push({
      baslik: 'Yöntem, formül ve standartlar',
      metin: '"ℹ" düğmesi bu ekranın yöntemini, formüllerini, standartlarını ve kaynaklarını açar.',
      hedef: '#docs-open',
    });
    return liste.filter(adim => !adim.hedef || gorunurMu(hedefBul(adim.hedef)));
  }

  async function baslat(secenekler = {}) {
    if (acik) return;
    const zorla = !!secenekler.zorla;
    modul = secenekler.module || seciliModul();
    if (!zorla && kapaliMi()) return;
    if (!modul && tab !== 1) await bekle('#workspace .panel, #module-select');
    const belge = await belgeGetir(modul);
    if (acik) return;
    const ozel = OZEL_ADIMLAR[tab];
    let liste = ozel
      ? ozel.slice()
      : (belge && Array.isArray(belge.rehber) && belge.rehber.length ? belge.rehber.slice() : yedekAdimlar(belge));
    // Formda o an görünmeyen alanlara işaret eden adımları ele.
    liste = liste.filter(adim => zorla || gorunurMu(hedefBul(adim.hedef)));
    if (liste.length < 2) liste = yedekAdimlar(belge);
    if (!liste.length) return;
    adimlar = liste.map(adim => ({ ...adim, _hedef: null }));
    sira = 0;
    kur();
    acik = true;
    odak = document.activeElement;
    katman.hidden = false;
    aslaKutu.checked = false;
    document.body.classList.add('guide-acik');
    const dugme = document.getElementById('guide-open');
    if (dugme) dugme.setAttribute('hidden', '');
    document.addEventListener('keydown', tuslar);
    window.addEventListener('resize', yerlestir);
    window.addEventListener('scroll', yerlestir, true);
    adimiGoster();
  }

  function dugmeKur() {
    if (document.getElementById('guide-open')) return;
    const dugme = document.createElement('button');
    dugme.type = 'button';
    dugme.id = 'guide-open';
    dugme.className = 'guide-open';
    dugme.textContent = '?';
    dugme.title = 'Adım adım rehber';
    dugme.setAttribute('aria-label', 'Adım adım rehberi başlat');
    dugme.onclick = () => baslat({ zorla: true });
    document.body.append(dugme);
  }

  window.HarezmiGuide = {
    start: baslat,
    stop: () => kapat(false),
    restart: () => baslat({ zorla: true }),
    get aktif() { return acik; },
  };

  const otomatikGorulen = new Set();
  function otomatikBaslat() {
    // "Hakkında" çekmecesi açıkken veya başka bir katman varsa rehberi açma.
    if (document.body.classList.contains('docs-open')) return;
    const anahtar = tab + '|' + (modul || '');
    if (otomatikGorulen.has(anahtar)) return;
    otomatikGorulen.add(anahtar);
    baslat({});
  }

  document.addEventListener('mek:form-hazir', e => {
    const yeni = (e.detail && e.detail.module) || '';
    if (yeni === modul) return;
    modul = yeni;
    setTimeout(otomatikBaslat, 900);
  });

  const hazir = () => {
    dugmeKur();
    // Hesap formu olan sekmelerde rehberi form hazır olduğunda "mek:form-hazir"
    // olayı açar; diğer sekmelerde sayfa yerleştikten sonra bir kez açılır.
    if (tab === 1) { setTimeout(otomatikBaslat, 1600); return; }
    setTimeout(() => {
      if (modul || document.getElementById('module-select')) return;
      otomatikBaslat();
    }, 1200);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hazir);
  else hazir();
})();
