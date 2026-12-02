'use strict';
// Sekme/modül "Hakkında" çekmecesi: /api/web/docs/{tab}?module=... ucuyla beslenir.
(() => {
  const drawer = document.getElementById('docs-drawer');
  const backdrop = document.getElementById('docs-backdrop');
  const openBtn = document.getElementById('docs-open');
  const closeBtn = document.getElementById('docs-close');
  const body = document.getElementById('docs-body');
  if (!drawer || !backdrop || !openBtn || !closeBtn || !body) return;

  const tab = Number(document.body.dataset.tab);
  let moduleKey = '';
  let lastFocus = null;
  let istek = 0;

  const node = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const maddeListesi = (items, ordered) => {
    const n = node(ordered ? 'ol' : 'ul');
    (items || []).forEach(x => n.append(node('li', '', String(x))));
    return n;
  };
  const bolum = (baslik, icerik) => { if (icerik) body.append(node('h3', '', baslik), icerik); };

  function seciliModul() {
    if (moduleKey) return moduleKey;
    const select = document.getElementById('module-select');
    if (select && select.value) return select.value;
    return new URLSearchParams(location.search).get('module') || '';
  }

  function formulKarti(f) {
    const card = node('div', 'formula-card');
    card.append(node('strong', '', f.ad || 'Formül'));
    if (f.ifade) card.append(node('code', '', f.ifade));
    if (f.aciklama) card.append(node('p', '', f.aciklama));
    if (f.ornek) card.append(node('small', '', 'Örnek: ' + f.ornek));
    return card;
  }

  function durumChip(s) {
    const durum = s.durum || 'belirsiz';
    const chip = node('span', 'std-durum ' + durum, s.durum_etiket || durum);
    if (s.kapsam_katalog) chip.title = s.kapsam_katalog;
    return chip;
  }

  function standartTablosu(items) {
    const table = node('table', 'data-table');
    const head = node('tr');
    ['Kod', 'Standart', 'Kapsam', 'Durum'].forEach(h => head.append(node('th', '', h)));
    const thead = node('thead'); thead.append(head);
    const tbody = node('tbody');
    (items || []).forEach(s => {
      const tr = node('tr');
      const kod = node('td', '', s.kod || '');
      if (s.baski) kod.append(node('small', '', ' · ' + s.baski));
      tr.append(kod, node('td', '', s.ad || ''), node('td', '', s.kapsam || ''), durumChip(s));
      tbody.append(tr);
    });
    table.append(thead, tbody);
    return table;
  }

  function standartOzeti(data) {
    const ozet = data.standart_ozeti || {};
    const etiketler = data.motor?.durum_etiketleri || {};
    const parcalar = ['uygulanir', 'kismi', 'referans', 'kapsam_disi', 'belirsiz']
      .filter(k => ozet[k]).map(k => ozet[k] + ' ' + (etiketler[k] || k).toLocaleLowerCase('tr'));
    return parcalar.length ? node('p', 'docs-meta', parcalar.join(' · ')) : null;
  }

  function kaynakListesi(items) {
    const ol = node('ol');
    (items || []).forEach(k => {
      const parcalar = [];
      if (k.yazar) parcalar.push(k.yazar);
      if (k.baslik) parcalar.push(k.baslik);
      if (k.yayin) parcalar.push(k.yayin);
      if (k.yil) parcalar.push(k.yil);
      ol.append(node('li', '', parcalar.join(' · ')));
    });
    return ol;
  }

  function modulSecici(moduller, secili) {
    if (!moduller || moduller.length < 2) return null;
    const select = node('select', 'docs-module');
    select.setAttribute('aria-label', 'Modül belgesi seç');
    moduller.forEach(m => { const o = node('option', '', m.label); o.value = m.key; select.append(o); });
    select.value = secili || '';
    select.onchange = () => open(select.value);
    return select;
  }

  function girdiTablosu(items) {
    const table = node('table', 'data-table');
    const head = node('tr');
    ['Alan', 'Tür', 'Birim', 'Örnek'].forEach(h => head.append(node('th', '', h)));
    const thead = node('thead'); thead.append(head);
    const tbody = node('tbody');
    (items || []).forEach(g => {
      const tr = node('tr');
      const alan = node('td', '', (g.zorunlu ? '* ' : '') + (g.etiket || g.ad || ''));
      if (g.secenekler?.length) alan.append(node('small', '', ' · ' + g.secenekler.slice(0, 3).join(', ')));
      tr.append(alan, node('td', '', g.tip || ''), node('td', '', g.birim || '—'), node('td', '', g.ornek || '—'));
      tbody.append(tr);
    });
    table.append(thead, tbody);
    return table;
  }

  function rehberDugmesi(data) {
    if (!window.HarezmiGuide) return null;
    const cta = node('div', 'docs-cta');
    const dugme = node('button', 'btn secondary small', '▶ Adım adım rehber');
    dugme.type = 'button';
    dugme.title = 'Hesap adımlarını ekran üzerinde baloncuklarla göster';
    dugme.onclick = () => {
      kapat();
      window.HarezmiGuide.start({ zorla: true });
    };
    cta.append(dugme);
    if (data.rehber?.length) cta.append(node('small', 'docs-meta', data.rehber.length + ' adım'));
    return cta;
  }

  function render(data) {
    body.replaceChildren();
    const basliklar = document.getElementById('docs-title');
    if (basliklar) basliklar.textContent = data.modul_etiketi || data.sekme || 'Modül hakkında';
    const meta = [data.sekme, data.modul_etiketi].filter(Boolean).join(' · ');
    const secici = modulSecici(data.moduller, data.modul);
    if (secici) body.append(secici);
    const rehber = rehberDugmesi(data);
    if (rehber) body.append(rehber);
    body.append(node('h3', '', data.baslik || 'Hakkında'), node('p', 'docs-meta', meta));
    if (data.yontem) body.append(node('p', '', data.yontem));
    if (data.formuller?.length) {
      body.append(node('h3', '', 'Formüller'));
      data.formuller.forEach(f => body.append(formulKarti(f)));
    }
    if (data.notlar?.length) bolum('Hesap notları', maddeListesi(data.notlar));
    if (data.kullanim?.length) bolum('Çalışma adımları', maddeListesi(data.kullanim, true));
    if (data.girdiler?.length) bolum('Girdiler (* zorunlu)', girdiTablosu(data.girdiler));
    if (data.standartlar?.length) {
      body.append(node('h3', '', 'Standartlar'));
      const ozet = standartOzeti(data);
      if (ozet) body.append(ozet);
      body.append(standartTablosu(data.standartlar));
    }
    if (data.kaynaklar?.length) bolum('Kaynaklar', kaynakListesi(data.kaynaklar));
    if (data.ipuclari?.length) bolum('İpuçları', maddeListesi(data.ipuclari));
    body.append(node('p', 'docs-foot',
      'Metinler eğitim amaçlıdır; proje tesliminde güncel standart basımı ve yetkili mühendis onayı esastır.'
      + (data.motor?.surum ? ' · Motor v' + data.motor.surum : '')));
  }

  function goster() {
    drawer.hidden = false;
    backdrop.hidden = false;
    openBtn.setAttribute('aria-expanded', 'true');
    document.body.classList.add('docs-open');
    closeBtn.focus();
  }

  function kapat() {
    drawer.hidden = true;
    backdrop.hidden = true;
    openBtn.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('docs-open');
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus();
  }

  async function open(module) {
    moduleKey = module === undefined ? seciliModul() : (module || '');
    lastFocus = document.activeElement;
    window.HarezmiGuide?.stop();
    goster();
    body.replaceChildren(node('p', 'docs-empty', 'Belge yükleniyor…'));
    const ticket = ++istek;
    const query = moduleKey ? '?module=' + encodeURIComponent(moduleKey) : '';
    try {
      const res = await fetch('/api/web/docs/' + tab + query);
      const data = await res.json();
      if (ticket !== istek) return;
      if (!res.ok) throw Error(data.detail || 'Belge getirilemedi.');
      render(data);
    } catch (e) {
      if (ticket === istek) body.replaceChildren(node('p', 'message error', e.message || 'Belge getirilemedi.'));
    }
  }

  openBtn.addEventListener('click', () => open(undefined));
  closeBtn.addEventListener('click', kapat);
  backdrop.addEventListener('click', kapat);
  document.addEventListener('keydown', e => {
    if (drawer.hidden) return;
    if (e.key === 'Escape') { e.stopPropagation(); kapat(); return; }
    if (e.key !== 'Tab') return;
    const odaklar = drawer.querySelectorAll('button, select, a[href], [tabindex]:not([tabindex="-1"])');
    if (!odaklar.length) return;
    const ilk = odaklar[0], son = odaklar[odaklar.length - 1];
    if (e.shiftKey && document.activeElement === ilk) { e.preventDefault(); son.focus(); }
    else if (!e.shiftKey && document.activeElement === son) { e.preventDefault(); ilk.focus(); }
  });
  document.addEventListener('mek:module', e => { moduleKey = e.detail?.module || ''; });

  // Doğrudan "Hakkında" çekmecesine bağlantı: /sekmeX#hakkinda veya ?hakkinda=1
  function baglantiAc() {
    if (location.hash === '#hakkinda' || new URLSearchParams(location.search).get('hakkinda') === '1') {
      setTimeout(() => open(undefined), 500);
    }
  }
  window.addEventListener('hashchange', () => { if (location.hash === '#hakkinda') open(undefined); });

  window.HarezmiDocs = { open, close: kapat, module: seciliModul };
  baglantiAc();
})();
