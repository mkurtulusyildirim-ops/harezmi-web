"""Keşif, dönem hakedişi, gerçekleşme ve fiyat farkı hesabı.

Masaüstü ``core.hakedis`` iş akışının web'e uyarlanmış, veritabanı
gerektirmeyen hesap çekirdeğidir. Girdi ve çıktı JSON'a serileştirilebilir;
böylece mevcut web sonuç arşivi ve PDF köprüsüyle doğrudan çalışır.
"""
from decimal import Decimal, ROUND_HALF_UP

from pydantic import BaseModel


class KesifKalemi(BaseModel):
    poz: str = "01"
    aciklama: str = "Mekanik imalat"
    birim: str = "adet"
    miktar: float = 1
    birim_fiyat_tl: float = 1000
    onceki_miktar: float = 0
    bu_donem_miktar: float = 1


class EndeksKalemi(BaseModel):
    """TÜİK fiyat farkı endeks bileşeni."""
    ad: str = "İşçilik"
    baz: float = 100
    guncel: float = 120
    planlanan: float = 100
    katsayi: float = 0.15


def money(x) -> float:
    return float(Decimal(str(x)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))


_ENDERS_ALIASES = {}
for _canonical, _names in {
    "labor": ["işçilik", "iscilik", "labor", "işçi", "isci"],
    "cement": ["çimento", "cimento", "cement"],
    "steel": ["demir", "çelik", "celik", "steel"],
    "fuel": ["akaryakıt", "akaryakit", "yakıt", "yakit", "fuel"],
    "timber": ["kereste", "ahşap", "ahsap", "timber"],
    "other": ["diğer", "diger", "other"],
    "equipment": ["ekipman", "makine", "equipment"],
}.items():
    for _name in _names:
        _ENDERS_ALIASES[_name] = _canonical


def _endeks_key(name) -> str:
    key = str(name).strip().casefold().replace("ı", "i").replace("İ", "i")
    return _ENDERS_ALIASES.get(key, key)


_BIRLER = ["", "Bir", "İki", "Üç", "Dört", "Beş", "Altı", "Yedi", "Sekiz", "Dokuz"]
_ONLAR = ["", "On", "Yirmi", "Otuz", "Kırk", "Elli", "Altmış", "Yetmiş", "Seksen", "Doksan"]
_BASAMAKLAR = ["", "Bin", "Milyon", "Milyar", "Trilyon"]


def _uc_basamak(grup: int) -> str:
    yuz, on, bir = grup // 100, (grup // 10) % 10, grup % 10
    parcalar = []
    if yuz:
        parcalar.append("Yüz" if yuz == 1 else f"{_BIRLER[yuz]} Yüz")
    if on:
        parcalar.append(_ONLAR[on])
    if bir:
        parcalar.append(_BIRLER[bir])
    return " ".join(parcalar)


def _para_yaziyla(value):
    """Tutarı okunabilir Türkçe yazıya çevirir (kuruş dahil)."""
    try:
        d = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tam = int(d)
        kurus = int((d - tam) * 100)
        if tam == 0:
            yazi = "Sıfır"
        else:
            gruplar = []
            while tam:
                gruplar.append(tam % 1000)
                tam //= 1000
            parcalar = []
            for i in range(len(gruplar) - 1, -1, -1):
                if not gruplar[i]:
                    continue
                if gruplar[i] == 1 and i == 1:
                    parcalar.append("Bin")
                else:
                    metin = _uc_basamak(gruplar[i])
                    if i:
                        metin = f"{metin} {_BASAMAKLAR[i]}".strip()
                    parcalar.append(metin)
            yazi = " ".join(parcalar)
        return f"{yazi} Türk Lirası" + (f" {kurus} Kuruş" if kurus else "")
    except Exception:
        return ""


def _fiyat_farki(endeksler, work_done, b_katsayisi):
    """Masaüstü core/hakedis/calculations.py formülünün web karşılığı."""
    if not endeksler:
        return Decimal("0"), {
            "uygulandi": False, "kaynak": "yok", "pn_guncel": 0,
            "pn_planlanan": 0, "pn_efektif": 0, "uyarilar": [],
        }
    if b_katsayisi <= 0:
        raise ValueError("Fiyat farkı B katsayısı sıfırdan büyük olmalıdır.")
    baz, guncel, planlanan, katsayilar = {}, {}, {}, {}
    uyarilar = []
    for e in endeksler:
        key = _endeks_key(e.ad)
        if key in baz:
            raise ValueError(f"Endeks bileşeni tekrar ediyor: {e.ad}")
        if min(e.baz, e.guncel, e.planlanan) <= 0:
            raise ValueError(f"{e.ad}: endeks değerleri sıfırdan büyük olmalıdır.")
        if e.katsayi < 0:
            raise ValueError(f"{e.ad}: katsayı negatif olamaz.")
        baz[key] = Decimal(str(e.baz))
        guncel[key] = Decimal(str(e.guncel))
        planlanan[key] = Decimal(str(e.planlanan))
        katsayilar[key] = Decimal(str(e.katsayi))
    toplam_katsayi = sum(katsayilar.values(), Decimal("0"))
    if abs(toplam_katsayi - Decimal("1")) > Decimal("0.001"):
        uyarilar.append(f"Katsayı toplamı {float(toplam_katsayi):.4f}; sözleşmede toplam 1.00 olmalıdır.")

    def pn(idx):
        return sum((katsayilar[k] * idx[k] / baz[k] for k in baz), Decimal("0"))

    pn_guncel = pn(guncel)
    pn_planlanan = pn(planlanan)
    pn_efektif = min(pn_guncel, pn_planlanan)
    ff = Decimal(str(work_done)) * Decimal(str(b_katsayisi)) * max(pn_efektif - Decimal("1"), Decimal("0"))
    return ff, {
        "uygulandi": True, "kaynak": "endeks",
        "pn_guncel": float(pn_guncel), "pn_planlanan": float(pn_planlanan),
        "pn_efektif": float(pn_efektif), "katsayi_toplami": float(toplam_katsayi),
        "uyarilar": uyarilar,
    }



def kesif(kalemler: list[KesifKalemi] = [KesifKalemi()], kdv_yuzde: float = 20,
          tevkifat_yuzde: float = 0, stopaj_yuzde: float = 0, teminat_yuzde: float = 0,
          avans_kesinti_yuzde: float = 0, ceza_tl: float = 0, fiyat_farki_tl: float = 0,
          endeksler: list[EndeksKalemi] = [], fiyat_farki_uygula: bool = False,
          b_katsayisi: float = 1.0, hakedis_no: int = 1, donem_tarihi: str = "",
          sozlesme_bedeli_tl: float = 0):
    """Keşif, dönem imalatı, gerçekleşme ve fiyat farkını birlikte hesaplar."""
    if not kalemler:
        raise ValueError("En az bir keşif kalemi ekleyin.")
    if min(kdv_yuzde, tevkifat_yuzde, stopaj_yuzde, teminat_yuzde, avans_kesinti_yuzde) < 0:
        raise ValueError("Oranlar negatif olamaz.")
    if hakedis_no < 1:
        raise ValueError("Hakediş numarası en az 1 olmalıdır.")
    rows = []
    for k in kalemler:
        if min(k.miktar, k.birim_fiyat_tl, k.onceki_miktar, k.bu_donem_miktar) < 0:
            raise ValueError("Miktar ve fiyatlar negatif olamaz.")
        if k.onceki_miktar + k.bu_donem_miktar > k.miktar:
            raise ValueError(f"{k.poz}: toplam gerçekleşme sözleşme miktarını aşıyor.")
        kesif_tl = money(Decimal(str(k.miktar)) * Decimal(str(k.birim_fiyat_tl)))
        bu_donem_tl = money(Decimal(str(k.bu_donem_miktar)) * Decimal(str(k.birim_fiyat_tl)))
        onceki_tl = money(Decimal(str(k.onceki_miktar)) * Decimal(str(k.birim_fiyat_tl)))
        kumulatif_miktar = k.onceki_miktar + k.bu_donem_miktar
        kalan_miktar = max(k.miktar - kumulatif_miktar, 0)
        rows.append(dict(
            **k.model_dump(), kesif_tl=kesif_tl, bu_donem_tl=bu_donem_tl,
            onceki_tl=onceki_tl, kumulatif_miktar=kumulatif_miktar,
            kumulatif_tl=money(onceki_tl + bu_donem_tl), kalan_miktar=kalan_miktar,
            kalan_tl=money(Decimal(str(kalan_miktar)) * Decimal(str(k.birim_fiyat_tl))),
            gerceklesme_yuzde=(kumulatif_miktar / k.miktar * 100 if k.miktar > 0 else 0),
            durum=("Tamamlandı" if kalan_miktar <= 1e-9 else ("Devam ediyor" if kumulatif_miktar > 0 else "Başlamadı")),
        ))
    is_tutari = money(sum(Decimal(str(r["bu_donem_tl"])) for r in rows))
    hesaplanan_ff, ff_detay = _fiyat_farki(endeksler, is_tutari, b_katsayisi)
    manuel_ff = money(fiyat_farki_tl)
    if fiyat_farki_uygula and endeksler:
        ff = money(hesaplanan_ff)
    elif manuel_ff:
        ff = manuel_ff
        ff_detay = {"uygulandi": True, "kaynak": "manuel", "pn_guncel": 0,
                    "pn_planlanan": 0, "pn_efektif": 0, "uyarilar": []}
    else:
        ff = money(0)
    brut = money(is_tutari + ff)
    kdv = money(brut * kdv_yuzde / 100)
    tevkifat = money(kdv * tevkifat_yuzde / 100)
    stopaj = money(brut * stopaj_yuzde / 100)
    teminat = money(brut * teminat_yuzde / 100)
    avans = money(brut * avans_kesinti_yuzde / 100)
    kesinti = money(tevkifat + stopaj + teminat + avans + ceza_tl)
    net = money(brut + kdv - kesinti)
    kesif_toplam = money(sum(r["kesif_tl"] for r in rows))
    onceki_toplam = money(sum(r["onceki_tl"] for r in rows))
    kumulatif = money(sum(r["kumulatif_tl"] for r in rows))
    sozlesme = money(sozlesme_bedeli_tl or kesif_toplam)
    return dict(
        kalemler=rows, kesif_toplam_tl=kesif_toplam, sozlesme_bedeli_tl=sozlesme,
        onceki_is_tutari_tl=onceki_toplam, kumulatif_is_tutari_tl=kumulatif,
        bu_donem_is_tutari_tl=is_tutari,
        kalan_is_tutari_tl=money(max(sozlesme - kumulatif, 0)),
        kumulatif_gerceklesme_yuzde=((kumulatif / sozlesme * 100) if sozlesme > 0 else 0),
        brut_tl=brut, kdv_tl=kdv, tevkifat_tl=tevkifat, stopaj_tl=stopaj,
        teminat_tl=teminat, avans_kesintisi_tl=avans, ceza_tl=money(ceza_tl),
        toplam_kesinti_tl=kesinti, net_odenecek_tl=net,
        net_odenecek_yaziyla=_para_yaziyla(net),
        fiyat_farki_tl=ff, fiyat_farki_detayi=ff_detay,
        hakedis_no=hakedis_no, donem_tarihi=donem_tarihi,
        ozet={"work_done": is_tutari, "price_diff": ff, "penalty": money(ceza_tl),
              "gross": brut, "vat": kdv, "vat_withholding": tevkifat,
              "stamp_tax": stopaj, "provisional_acceptance": teminat,
              "extra_collateral": 0, "advance_deduction": avans,
              "total_deductions": kesinti, "net_payable": net},
    )

