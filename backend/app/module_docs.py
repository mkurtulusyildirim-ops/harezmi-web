"""Modül "Hakkında" belgelerini katmanlı veriden birleştiren servis.

Katmanlar (`module_docs_data.py`):
1. ``AILELER``  — sekme (aile) düzeyinde yöntem, formül, standart ve kaynak
2. ``MODUL_EK`` — tek hesap modülüne özel ek formüller ve notlar
3. ``ARACLAR``  — hesap modülü olmayan sekmeler (künye, rapor, denetim ...)

Belge üretimi saf veri birleştirmedir; hesap çalıştırmaz ve proje verisi okumaz.
"""
from . import registry as R
from .module_docs_data import AILELER, MODUL_EK, ARACLAR
from backend.core.standart_katalogu import (
    BELGE_TURU_UYARISI, DURUM_ETIKETLERI, MOTOR_SURUMU, durum_sayaci, standart_bilgi,
)

LISTE_ALANLARI = ('formuller', 'standartlar', 'kaynaklar', 'kullanim', 'ipuclari', 'notlar')
METIN_ALANLARI = ('baslik', 'yontem')
# Liste alanlarında tekrarları ayıklamak için kullanılan anahtar alanı.
TEKRAR_ANAHTARI = {'formuller': 'ad', 'standartlar': 'kod', 'kaynaklar': 'baslik'}
# Girdi tablosunda alan adındaki birim kısaltmalarını okunur biçime çevirir.
BIRIM_SOZLUGU = {
    'm3h': 'm³/h', 'm3s': 'm³/s', 'm2': 'm²', 'm3': 'm³', 'kw': 'kW', 'kwh': 'kWh',
    'w': 'W', 'pa': 'Pa', 'kpa': 'kPa', 'bar': 'bar', 'mm': 'mm', 'ms': 'm/s',
    'c': '°C', 'k': 'K', 'db': 'dB', 'kg': 'kg', 'kgh': 'kg/h', 'ls': 'L/s', 'lh': 'L/h',
    'saat': 'saat', 'yil': 'yıl', 'adet': 'adet', 'gun': 'gün', 'm2k_w': 'm²K/W',
    'w_m2k': 'W/m²K', 'w_mk': 'W/mK', 'kwh_m2yil': 'kWh/m²yıl', 'yuzde': '%',
}
TUR_ETIKETI = {'number': 'sayı', 'integer': 'tamsayı', 'string': 'metin', 'boolean': 'evet/hayır',
               'array': 'liste', 'object': 'nesne', 'null': 'boş'}
# Rehberde gösterilecek en fazla girdi adımı.
REHBER_GIRDI_SAYISI = 4


def _etiket(ad):
    """Alan adını okunur etikete çevirir (birim kısaltmaları dahil)."""
    return ' '.join(BIRIM_SOZLUGU.get(parca.casefold(), parca) for parca in R.title(ad).split())


def _birim(ad):
    """Alan adının son parçası birim kısaltmasıysa birim etiketi döndürür."""
    son = ad.split('_')[-1].casefold()
    return BIRIM_SOZLUGU.get(son, '') if son != ad.casefold() else ''


def _tip(ozellik):
    """JSON şema özelliğinden okunur veri tipi etiketi üretir."""
    if not isinstance(ozellik, dict):
        return 'metin'
    if ozellik.get('enum'):
        return 'seçim'
    if '$ref' in ozellik:
        return 'nesne'
    if 'anyOf' in ozellik:
        ic = next((x for x in ozellik['anyOf'] if x.get('type') != 'null'), {})
        return _tip(ic)
    tip = ozellik.get('type')
    if tip == 'array':
        ic = ozellik.get('items') or {}
        return 'liste · ' + _tip(ic) if ic else 'liste'
    return TUR_ETIKETI.get(tip, 'metin')


def _ornek(deger):
    """Örnek değeri tablo hücresine sığacak metne çevirir."""
    if deger is None or deger == '':
        return ''
    if isinstance(deger, bool):
        return 'Evet' if deger else 'Hayır'
    if isinstance(deger, float):
        return f'{deger:g}'.replace('.', ',')
    if isinstance(deger, int):
        return str(deger)
    if isinstance(deger, (list, dict)):
        return 'liste' if isinstance(deger, list) else 'nesne'
    return str(deger)[:60]


def _girdiler(module):
    """Modülün gerçek pydantic şemasından girdi sözlüğü üretir.

    Şema üretilemeyen modüllerde boş liste döner; belge üretimi kesintiye uğramaz.
    """
    if not module:
        return []
    try:
        sema = R.schema(module)
    except Exception:
        return []
    kok = sema.get('schema') or {}
    gerekli = set(kok.get('required') or [])
    ornek = sema.get('example') if isinstance(sema.get('example'), dict) else {}
    girdiler = []
    for ad, ozellik in (kok.get('properties') or {}).items():
        ozellik = ozellik if isinstance(ozellik, dict) else {}
        girdiler.append(dict(
            ad=ad,
            etiket=_etiket(ad),
            tip=_tip(ozellik),
            birim=_birim(ad),
            zorunlu=ad in gerekli,
            aciklama=str(ozellik.get('description') or ozellik.get('title') or ''),
            secenekler=[str(x) for x in (ozellik.get('enum') or [])][:12],
            ornek=_ornek(ornek.get(ad)),
        ))
    return girdiler


def _girdi_metni(girdi):
    """Rehber baloncuğu için tek satırlık girdi açıklaması yazar."""
    parcalar = [f'Tür: {girdi["tip"]}']
    if girdi['birim']:
        parcalar.append('Birim: ' + girdi['birim'])
    if girdi['ornek']:
        parcalar.append('Örnek: ' + girdi['ornek'])
    if girdi['secenekler']:
        parcalar.append('Seçenekler: ' + ', '.join(girdi['secenekler'][:4]))
    metin = ' · '.join(parcalar)
    if girdi['aciklama'] and girdi['aciklama'] != girdi['etiket']:
        metin += ' — ' + girdi['aciklama']
    return metin


def _rehber(belge):
    """Belgeden adım adım rehber (asistan baloncukları) adımlarını üretir.

    Hedefler ön yüzdeki sabit çapalardır: modül seçici, alan sarmalayıcıları,
    hesapla düğmesi, sonuç paneli ve "Hakkında" düğmesi.
    """
    adimlar = []
    if belge.get('modul'):
        etiket = belge.get('modul_etiketi') or belge['modul']
        adimlar.append(dict(
            baslik='Doğru hesabı seçin',
            metin=(f'Bu sekmede {len(belge.get("moduller") or [])} hesap var. '
                   f'"{etiket}" açık; başka bir hesap için üstteki listeden seçin.'),
            hedef='[data-tour="selector"]'))
        for girdi in [g for g in (belge.get('girdiler') or [])
                      if g['tip'] in ('sayı', 'tamsayı', 'metin', 'seçim', 'evet/hayır')][:REHBER_GIRDI_SAYISI]:
            adimlar.append(dict(baslik=girdi['etiket'], metin=_girdi_metni(girdi),
                                hedef=f'[data-field="{girdi["ad"]}"]'))
        adimlar.append(dict(
            baslik='Hesapla ve kaydet',
            metin=('Girdiler tamamlandığında formun altındaki "Hesapla ve Kaydet" düğmesine basın. '
                   'Başarılı hesap aktif projeye otomatik kaydedilir.'),
            hedef='[data-tour="hesapla"]'))
        ilk = (belge.get('formuller') or [{}])[0]
        ozet = 'Sonuçlar sağ panelde özet, tablo ve grafik olarak görünür.'
        if ilk.get('ad'):
            ozet = f'Ana hesap: {ilk["ad"]} — {ilk.get("ifade", "")}. ' + ozet
        adimlar.append(dict(baslik='Sonucu yorumlayın', metin=ozet, hedef='[data-tour="sonuc"]'))
        adimlar.append(dict(
            baslik='Yöntem, formül ve standartlar',
            metin=('"ℹ" düğmesi bu modülün yöntemini, formüllerini, ulusal ve uluslararası '
                   'standartlarını, kaynak makalelerini açar.'),
            hedef='#docs-open'))
    return [adim for adim in adimlar if adim['hedef']]


def _bos_belge():
    belge = {alan: [] for alan in LISTE_ALANLARI}
    belge.update({alan: '' for alan in METIN_ALANLARI})
    belge['katmanlar'] = []
    return belge


def _tekrarsiz_ekle(belge, alan, deger, anahtar=None):
    """Liste alanına tekrarsız ekleme yapar; sözlük kalemlerinde anahtar alanı kullanılır."""
    if not deger:
        return
    if not anahtar:
        for kalem in deger:
            if kalem not in belge[alan]:
                belge[alan].append(kalem)
        return
    mevcut = {str(k.get(anahtar, '')).casefold() for k in belge[alan] if isinstance(k, dict)}
    for kalem in deger:
        if not isinstance(kalem, dict):
            continue
        anahtar_degeri = str(kalem.get(anahtar, '')).casefold()
        if anahtar_degeri and anahtar_degeri in mevcut:
            continue
        if anahtar_degeri:
            mevcut.add(anahtar_degeri)
        belge[alan].append(kalem)


def _birlestir(katmanlar):
    """(ad, veri) çiftlerini tek belgede birleştirir; ilk dolu metin alanı korunur."""
    belge = _bos_belge()
    for ad, katman in katmanlar:
        if not isinstance(katman, dict) or not katman:
            continue
        belge['katmanlar'].append(ad)
        for alan in METIN_ALANLARI:
            if not belge[alan] and katman.get(alan):
                belge[alan] = katman[alan]
        for alan in LISTE_ALANLARI:
            _tekrarsiz_ekle(belge, alan, katman.get(alan), TEKRAR_ANAHTARI.get(alan))
    return belge


def _standartlari_siniflandir(kalemler):
    """Her standart satırına motorun gerçek uygulama durumunu ekler.

    Belge metnindeki ``kapsam`` alanı korunur (sekme bağlamı), katalogdaki
    kapsam ``kapsam_katalog`` olarak ayrıca verilir. Böylece "standart şurada
    anılıyor" ile "standart kodda uygulanıyor" ayrımı arayüzde görünür olur.
    """
    sonuc = []
    for kalem in kalemler or []:
        if not isinstance(kalem, dict):
            sonuc.append(kalem)
            continue
        bilgi = standart_bilgi(kalem.get('kod', ''))
        yeni = dict(kalem)
        yeni['durum'] = bilgi['durum']
        yeni['durum_etiket'] = bilgi['durum_etiket']
        yeni['baski'] = bilgi['baski']
        yeni['kapsam_katalog'] = bilgi['kapsam']
        sonuc.append(yeni)
    return sonuc


def belge(tab, module=None):
    """Sekme ve isteğe bağlı modül için birleşik belge döndürür.

    Bilinmeyen sekme ya da modülde ``KeyError`` yükseltir; modül sekmenin
    dışındaysa bu da hata kabul edilir.
    """
    R.load()
    try:
        tab = int(tab)
    except (TypeError, ValueError):
        raise KeyError(f'Geçersiz sekme: {tab!r}')
    if tab not in R.TABS:
        raise KeyError(f'Sekme bulunamadı: {tab}')
    module = (module or '').strip()
    if module:
        if module not in R.ITEMS:
            raise KeyError(f'Hesap bulunamadı: {module}')
        if R.ITEMS[module]['tab'] != tab:
            raise KeyError(f'{module} modülü {tab} sekmesinde tanımlı değil.')

    katmanlar = [('aile', AILELER.get(tab)), ('arac', ARACLAR.get(tab))]
    if module:
        katmanlar.append(('modul', MODUL_EK.get(module)))
    sonuc = _birlestir(katmanlar)
    # Modül katmanı metin alanlarında aile metnini geçersiz kılar: bir modülün
    # yöntemi sekmenin genel yönteminden farklı olabilir (örn. PMV/PPD konforu).
    if module:
        ek = MODUL_EK.get(module) or {}
        for alan in METIN_ALANLARI:
            if str(ek.get(alan, '') or '').strip():
                sonuc[alan] = ek[alan]
    if not sonuc['baslik']:
        sonuc['baslik'] = R.TABS[tab]
    if not sonuc['yontem']:
        sonuc['yontem'] = 'Bu sekme için yöntem metni henüz tanımlı değil.'
    sonuc.update(
        tab=tab,
        sekme=R.TABS[tab],
        modul=module,
        modul_etiketi=R.ITEMS[module]['label'] if module else '',
        aile=tab in AILELER,
        arac=tab in ARACLAR,
        moduller=[dict(key=key, label=deger['label'])
                  for key, deger in R.ITEMS.items() if deger['tab'] == tab],
    )
    sonuc['girdiler'] = _girdiler(module)
    sonuc['standartlar'] = _standartlari_siniflandir(sonuc['standartlar'])
    sonuc['standart_ozeti'] = durum_sayaci(
        [s.get('kod', '') for s in sonuc['standartlar'] if isinstance(s, dict)])
    sonuc['motor'] = dict(surum=MOTOR_SURUMU, belge_turu=BELGE_TURU_UYARISI,
                          durum_etiketleri=dict(DURUM_ETIKETLERI))
    sonuc['rehber'] = _rehber(sonuc)
    return sonuc


def ozet():
    """Sekme listesi ve her sekmedeki modül anahtarlarını döndürür (dizin ucu için)."""
    R.load()
    return [
        dict(tab=tab, ad=R.TABS[tab], aile=tab in AILELER, arac=tab in ARACLAR,
             moduller=[key for key, deger in R.ITEMS.items() if deger['tab'] == tab])
        for tab in sorted(R.TABS)
    ]


def dogrula():
    """Veri katmanlarını tutarlılık açısından denetler ve hata listesi döndürür."""
    R.load()
    hatalar = []
    katmanlar = (('AILELER', AILELER, R.TABS), ('ARACLAR', ARACLAR, R.TABS),
                 ('MODUL_EK', MODUL_EK, R.ITEMS))
    for ad, katman, gecerli in katmanlar:
        for anahtar, icerik in katman.items():
            if anahtar not in gecerli:
                hatalar.append(f'{ad}: geçersiz anahtar {anahtar!r}')
                continue
            if not isinstance(icerik, dict):
                hatalar.append(f'{ad}[{anahtar!r}]: sözlük bekleniyordu')
                continue
            if not str(icerik.get('baslik', '')).strip():
                hatalar.append(f'{ad}[{anahtar!r}]: başlık boş')
            if not any(icerik.get(alan) for alan in ('yontem',) + LISTE_ALANLARI):
                hatalar.append(f'{ad}[{anahtar!r}]: içerik boş')
            for alan in LISTE_ALANLARI:
                deger = icerik.get(alan, [])
                if not isinstance(deger, list):
                    hatalar.append(f'{ad}[{anahtar!r}].{alan}: liste bekleniyordu')
                    continue
                for sira, kalem in enumerate(deger):
                    if alan not in TEKRAR_ANAHTARI:
                        if not str(kalem).strip():
                            hatalar.append(f'{ad}[{anahtar!r}].{alan}[{sira}]: metin boş')
                        continue
                    beklenen = TEKRAR_ANAHTARI[alan]
                    if not isinstance(kalem, dict):
                        hatalar.append(f'{ad}[{anahtar!r}].{alan}[{sira}]: sözlük bekleniyordu')
                        continue
                    if not str(kalem.get(beklenen, '')).strip():
                        hatalar.append(f'{ad}[{anahtar!r}].{alan}[{sira}]: {beklenen} boş')
                    if alan == 'formuller' and not str(kalem.get('ifade', '')).strip():
                        hatalar.append(f'{ad}[{anahtar!r}].{alan}[{sira}]: ifade boş')
    for tab in R.TABS:
        if tab in AILELER and tab in ARACLAR:
            hatalar.append(f'Sekme {tab}: hem AILELER hem ARACLAR tanımlı')
        if tab not in AILELER and tab not in ARACLAR:
            hatalar.append(f'Sekme {tab}: belge katmanı yok')
    # Standart iddiaları sınıflandırılmadan yayına çıkmamalı.
    kontrol = set()
    for katman in (AILELER, ARACLAR, MODUL_EK):
        for icerik in katman.values():
            for kalem in (icerik.get('standartlar') or []):
                if isinstance(kalem, dict) and kalem.get('kod'):
                    kontrol.add(str(kalem['kod']))
    for kod in sorted(kontrol):
        bilgi = standart_bilgi(kod)
        if bilgi['durum'] == 'belirsiz':
            hatalar.append(f'Standart kataloğunda sınıflandırılmamış kod: {kod!r}')
        elif not str(bilgi['baski']).strip():
            hatalar.append(f'Standart baskı yılı eksik: {kod!r}')
    return hatalar
