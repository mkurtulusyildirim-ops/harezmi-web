"""Konfor, aydinlatma, paralel kanal dali ve saatlik enerji motorlarinin PDF raporlari.

Bu dort motor ``UYGUNLIK_KAYDI.md`` standart tablosunda "uygulanir" olarak
kayitlidir ve her biri icin bir dogrulama olcutu tanimlidir. Raporlar bu olcutu
ve onu olcen test sinifini kunyede tasir; boylece hesap ciktisi ile standart
iddiasi ayni belgede gorunur (web -> ``reporting_bridge.REPORT_KEYS``).

Metinler bilincli olarak ASCII tutulur: PDF motoru Windows disinda Helvetica ile
calisir ve Turkce glifler kaybolur (klasik raporlarda da ayni kural gecerlidir).
"""
from __future__ import annotations

from reportlab.lib.units import cm
from reportlab.platypus import PageBreak

from core.reporting.uzman_rapor_motoru import UzmanRaporMotoru


def _sayi(deger, basamak=1):
    """Rapor tablolarinda guvenli sayi bicimlendirme."""
    try:
        return format(float(deger), "." + str(int(basamak)) + "f")
    except (TypeError, ValueError):
        return "-"


def _metin(deger, varsayilan="-"):
    """Bos degerler icin tire donduren metin donusumu."""
    if deger is None or str(deger).strip() == "":
        return varsayilan
    return str(deger)


def konfor_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """PMV/PPD konfor hesabi icin uzman raporu (ISO 7730)."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("PMV/PPD KONFOR RAPORU", "ISO 7730 / ASHRAE 55 degerlendirmesi")

    sinirlar = sonuc_dict.get("sinirlar") or {}
    uygun = bool(sonuc_dict.get("uygun"))

    motor.bolum(1, "Yonetici Ozeti")
    motor.paragraf(
        "Bu rapor, hedef konfor kategorisi <b>" +
        _metin(sonuc_dict.get("kategori_hedef") or girdi_dict.get("kategori"), "B") +
        "</b> olan bir mahallin ISO 7730 PMV/PPD hesabini icerir. Hava sicakligi <b>" +
        _sayi(girdi_dict.get("hava_sicakligi_c"), 1) + " C</b>, bagil nem <b>" +
        _sayi(girdi_dict.get("bagil_nem_yuzde"), 0) + " %</b>, hava hizi <b>" +
        _sayi(girdi_dict.get("hava_hizi_ms"), 2) + " m/s</b>, giysi <b>" +
        _sayi(girdi_dict.get("giysi_clo"), 2) + " clo</b> ve aktivite <b>" +
        _sayi(girdi_dict.get("metabolizma_met"), 1) + " met</b> olarak alinmistir."
    )
    motor.sonuc_kutusu(
        "PMV / PPD",
        _sayi(sonuc_dict.get("pmv"), 2) + " / " + _sayi(sonuc_dict.get("ppd"), 1) + " %",
        "",
        uygun,
        "Kategori " + _metin(sonuc_dict.get("kategori_hedef"), "B") + " siniri: |PMV| <= " +
        _sayi(sinirlar.get("pmv"), 2) + " ve PPD <= " + _sayi(sinirlar.get("ppd"), 1) + " %",
    )
    motor.paragraf(
        "Saglanan konfor kategorisi <b>" + _metin(sonuc_dict.get("kategori_saglanan")) +
        "</b>, hava akimi rahatsizligi <b>" + _sayi(sonuc_dict.get("dr"), 1) + " %</b>. " +
        _metin(sonuc_dict.get("yorum"), "")
    )
    motor.icerik.append(PageBreak())

    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="TS EN ISO 7730 / ASHRAE 55",
        kaynak="ISO 7730:2005 Ek A (PMV-PPD), Ek B (hava akimi rahatsizligi), Ek D (referans ornek)",
        formuller=[
            "PMV = (0.303*exp(-0.036*M) + 0.028) * (M - W - H_lat - H_res - H_sens)",
            "PPD = 100 - 95*exp(-(0.03353*PMV^4 + 0.2179*PMV^2))",
            "DR = (34 - t_a)*(v - 0.05)^0.62*(0.37*v*Tu + 3.14)  [20-26 C araliginda]",
            "t_cl: giysi yuzey isi dengesi ikiye bolme yontemiyle cozulur",
        ],
    )
    motor.paragraf(
        "Kategori sinirlari ISO 7730 Tablo A.1'den alinir: A kategorisi |PMV| <= 0.20 ve PPD <= 6 %, "
        "B kategorisi |PMV| <= 0.50 ve PPD <= 10 %, C kategorisi |PMV| <= 0.70 ve PPD <= 15 %. "
        "Hava hizi 0.05 m/s altinda hava akimi rahatsizligi sifir kabul edilir; DR yalnizca "
        "20-26 C araliginda anlamlidir."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(3, "Hesap Girdileri")
    motor.tablo(
        "Girdi Parametreleri",
        ["Parametre", "Deger", "Birim / Aciklama"],
        [
            ["Hava sicakligi", _sayi(girdi_dict.get("hava_sicakligi_c"), 1), "C"],
            ["Ortalama isinim sicakligi", _sayi(girdi_dict.get("ortalama_isinim_sicakligi_c"), 1),
             "C (bos ise hava sicakligi)"],
            ["Hava hizi", _sayi(girdi_dict.get("hava_hizi_ms"), 2), "m/s"],
            ["Bagil nem", _sayi(girdi_dict.get("bagil_nem_yuzde"), 0), "%"],
            ["Metabolizma", _sayi(girdi_dict.get("metabolizma_met"), 1), "met"],
            ["Giysi yalitimi", _sayi(girdi_dict.get("giysi_clo"), 2), "clo"],
            ["Dis is uretimi", _sayi(girdi_dict.get("dis_isi_uretim_w_m2"), 1), "W/m2"],
            ["Turbulans yogunlugu", _sayi(girdi_dict.get("turbulans_yogunlugu_yuzde"), 0), "%"],
            ["Hedef kategori", _metin(girdi_dict.get("kategori") or sonuc_dict.get("kategori_hedef"), "B"), "-"],
        ],
        genislikler=[6.5*cm, 4.5*cm, 5*cm],
    )

    motor.bolum(4, "Hesap Sonuclari")
    motor.tablo(
        "Konfor Buyuklukleri",
        ["Buyukluk", "Deger", "Sinir", "Durum"],
        [
            ["PMV", _sayi(sonuc_dict.get("pmv"), 2), _sayi(sinirlar.get("pmv"), 2), "kontrol"],
            ["PPD", _sayi(sonuc_dict.get("ppd"), 1) + " %", _sayi(sinirlar.get("ppd"), 1) + " %", "kontrol"],
            ["DR (hava akimi)", _sayi(sonuc_dict.get("dr"), 1) + " %", _sayi(sinirlar.get("dr"), 1) + " %", "kontrol"],
            ["Giysi yuzey sicakligi", _sayi(sonuc_dict.get("cl_giysi_yuzey_sicakligi_c"), 2), "-", "C"],
            ["Saglanan kategori", _metin(sonuc_dict.get("kategori_saglanan")),
             _metin(sonuc_dict.get("kategori_hedef")), "GECTI" if uygun else "KONTROL"],
        ],
        genislikler=[6*cm, 4*cm, 3*cm, 3*cm],
    )
    motor.icerik.append(PageBreak())

    motor.bolum(5, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Dogrulama olcutu: <b>ISO 7730 Ek D</b> referans ornegi (22 C, 0.5 clo, 1.2 met, %60 RH) icin "
        "PMV = -0.75 +- 0.03 ve PPD = %17 +- 0.5 sonucu beklenir. Olcut "
        "<b>tests.web.test_calculation_engines.KonforTestleri</b> ile olculur."
    )
    motor.paragraf(
        "Rapor, kaydedilmis hesap girdisi ve sonucundan uretilmistir; nihai konfor kabulu ve yasal "
        "sorumluluk proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


def aydinlatma_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Lumen yontemi aydinlatma hesabi icin uzman raporu (EN 12464-1)."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("AYDINLATMA (LUMEN YONTEMI) RAPORU", "TS EN 12464-1 hedef aydinlik duzeyi")

    hedef = sonuc_dict.get("hedef_aydinlik_lx")
    saglanan = sonuc_dict.get("saglanan_aydinlik_lx")
    uygun = bool(sonuc_dict.get("uygun"))

    motor.bolum(1, "Yonetici Ozeti")
    motor.paragraf(
        "Bu rapor, <b>" + _metin(sonuc_dict.get("mahal_tipi") or girdi_dict.get("mahal_tipi"), "Mahal") +
        "</b> tipi bir mahallin lumen yontemiyle aydinlatma hesabini icerir. Mahal olculeri <b>" +
        _sayi(girdi_dict.get("uzunluk_m"), 2) + " x " + _sayi(girdi_dict.get("genislik_m"), 2) +
        " m</b>, tavan yuksekligi <b>" + _sayi(girdi_dict.get("tavan_yuksekligi_m"), 2) + " m</b>, " +
        "calisma duzlemi yuksekligi <b>" + _sayi(girdi_dict.get("calisma_duzlemi_m"), 2) + " m</b> alinmistir."
    )
    motor.sonuc_kutusu(
        "SAGLANAN AYDINLIK DUZEYI",
        _sayi(saglanan, 0),
        "lx",
        uygun,
        "EN 12464-1 hedefi: " + _sayi(hedef, 0) + " lx (Em) - sapma " + _sayi(sonuc_dict.get("sapma_yuzde"), 1) + " %",
    )
    motor.paragraf(
        "Hesap sonucu <b>" + _metin(sonuc_dict.get("armatura_adet")) + " adet</b> armatura gerekir; " +
        "kurulu guc <b>" + _sayi(sonuc_dict.get("kurulu_guc_w"), 1) + " W</b>, guc yogunlugu <b>" +
        _sayi(sonuc_dict.get("guc_yogunlugu_w_m2"), 2) + " W/m2</b>. Yerlesim <b>" +
        _metin(sonuc_dict.get("yerlesim_satir")) + " x " + _metin(sonuc_dict.get("yerlesim_kolon")) +
        "</b> izgara olarak onerilir (eksen araligi " + _sayi(sonuc_dict.get("aralik_uzunluk_m"), 2) +
        " m / " + _sayi(sonuc_dict.get("aralik_genislik_m"), 2) + " m)."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="TS EN 12464-1 / TS EN 15193-1",
        kaynak="EN 12464-1:2021 Tablo 5 (mahal tipi hedefleri), lumen yontemi (UF/MF)",
        formuller=[
            "E_hedef: mahal tipi tablosundan korunmus aydinlik duzeyi (Em, lx)",
            "k = (a*b) / (h_m*(a+b))   [oda endeksi]",
            "UF: tipik prizmatik armatura tablosundan oda endeksine gore interpolasyon + yansima duzeltmesi",
            "N_gerekli = E*A / (Fi_armatura*UF*MF)",
            "E_saglanan = N*Fi_armatura*UF*MF / A",
        ],
    )
    motor.paragraf(
        "Hedef degerler EN 12464-1 korunmus aydinlik duzeyi (Em) tablosundan alinir; UGR ve duvar "
        "aydinlik duzeyi hedefleri rapor edilir ancak bu hesapta cozulmez. Kullanma faktoru tipik "
        "tablodan gelir, bu yuzden armatura secimi uretici IES/LDT verisiyle dogrulanmalidir."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(3, "Hesap Girdileri")
    motor.tablo(
        "Mahal ve Armatura Girdileri",
        ["Parametre", "Deger", "Birim"],
        [
            ["Mahal tipi", _metin(girdi_dict.get("mahal_tipi")), "-"],
            ["Uzunluk x genislik", _sayi(girdi_dict.get("uzunluk_m"), 2) + " x " + _sayi(girdi_dict.get("genislik_m"), 2), "m"],
            ["Tavan yuksekligi", _sayi(girdi_dict.get("tavan_yuksekligi_m"), 2), "m"],
            ["Calisma duzlemi yuksekligi", _sayi(girdi_dict.get("calisma_duzlemi_m"), 2), "m"],
            ["Armatura isik akisi", _sayi(girdi_dict.get("armatura_isik_akisi_lm"), 0), "lm"],
            ["Armatura gucu", _sayi(girdi_dict.get("armatura_gucu_w"), 1), "W"],
            ["Bakim faktoru (MF)", _sayi(girdi_dict.get("bakim_faktoru"), 2), "-"],
            ["Tavan / duvar / zemin yansimasi",
             _sayi(girdi_dict.get("tavan_yansima"), 2) + " / " + _sayi(girdi_dict.get("duvar_yansima"), 2) +
             " / " + _sayi(girdi_dict.get("zemin_yansima"), 2), "-"],
            ["Sabit armatura sayisi", _metin(girdi_dict.get("armatura_sayisi"), "0 (otomatik)"), "adet"],
        ],
        genislikler=[6.5*cm, 5*cm, 4.5*cm],
    )

    motor.bolum(4, "Hesap Sonuclari")
    motor.tablo(
        "Aydinlatma Buyuklukleri",
        ["Buyukluk", "Deger", "Aciklama"],
        [
            ["Mahal alani", _sayi(sonuc_dict.get("alan_m2"), 2) + " m2", "-"],
            ["Oda endeksi (k)", _sayi(sonuc_dict.get("oda_endeksi"), 3), "-"],
            ["Kullanma faktoru (UF)", _sayi(sonuc_dict.get("kullanma_faktoru"), 3), "-"],
            ["Hedef aydinlik (Em)", _sayi(hedef, 0) + " lx", "UGR <= " + _metin(sonuc_dict.get("hedef_ugr")) +
             " / Ra >= " + _metin(sonuc_dict.get("hedef_ra"))],
            ["Saglanan aydinlik", _sayi(saglanan, 0) + " lx", "sapma " + _sayi(sonuc_dict.get("sapma_yuzde"), 1) + " %"],
            ["Armatura adedi", _metin(sonuc_dict.get("armatura_adet")), "adet"],
            ["Kurulu guc", _sayi(sonuc_dict.get("kurulu_guc_w"), 1) + " W", _sayi(sonuc_dict.get("guc_yogunlugu_w_m2"), 2) + " W/m2"],
            ["Yerlesim izgarasi", _metin(sonuc_dict.get("yerlesim_satir")) + " satir x " +
             _metin(sonuc_dict.get("yerlesim_kolon")) + " kolon",
             _sayi(sonuc_dict.get("aralik_uzunluk_m"), 2) + " m / " + _sayi(sonuc_dict.get("aralik_genislik_m"), 2) + " m"],
        ],
        genislikler=[5*cm, 6*cm, 5*cm],
    )
    motor.icerik.append(PageBreak())

    motor.bolum(5, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Dogrulama olcutu: Fi_toplam = E*A/(UF*MF) bagintisi, oda endeksi ve armatura sayisi analitik "
        "cozumle +- %3 icinde ortusmelidir. Olcut "
        "<b>tests.web.test_calculation_engines.AydinlatmaTestleri</b> ile olculur."
    )
    motor.paragraf(
        "Hesap, kaydedilmis web girdisi ve sonucundan uretilmistir. Armatura fotometrik verisi ve "
        "aydinlatma kontrol senaryosu (TS EN 15232-1) bu raporun kapsaminda degildir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


def kanal_dali_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Paralel kanal dali dengeleme hesabi icin uzman raporu (ISO 5801 / SMACNA)."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("PARALEL KANAL DALI DENGELEME RAPORU", "ISO 5801 / TS EN 12237 / SMACNA")

    dallar = sonuc_dict.get("dallar") or []
    uygun = bool(sonuc_dict.get("uygun"))
    dengeleme = bool(sonuc_dict.get("dengeleme_gerekli"))

    motor.bolum(1, "Yonetici Ozeti")
    motor.paragraf(
        "Bu rapor, toplam debisi <b>" +
        _sayi(sonuc_dict.get("toplam_debi_m3h") or girdi_dict.get("toplam_debi_m3h"), 0) +
        " m3/h</b> olan paralel kanal aginin akis dagilimini ve dengeleme damper ihtiyacini icerir. " +
        _metin(len(dallar)) + " adet dal icin ortak basinc kaybi <b>" +
        _sayi(sonuc_dict.get("ortak_basinc_kaybi_pa"), 1) + " Pa</b>, sistem katsayisi <b>K = " +
        _sayi(sonuc_dict.get("sistem_katsayisi"), 4) + "</b> olarak cozulmustur."
    )
    motor.sonuc_kutusu(
        "DENGELEME DURUMU",
        "DAMPER GEREKLI" if dengeleme else "DENGELI",
        "",
        not dengeleme,
        "En buyuk damper ihtiyaci: " + _sayi(sonuc_dict.get("en_buyuk_damper_pa"), 1) + " Pa",
    )
    motor.paragraf(
        "Fan calisma noktasi <b>" + _sayi(sonuc_dict.get("fan_calisma_debi_m3h"), 0) + " m3/h</b> / <b>" +
        _sayi(sonuc_dict.get("fan_calisma_basinc_pa"), 1) + " Pa</b>; tasarim debisinin <b>" +
        _sayi(sonuc_dict.get("fan_tasarim_debi_orani_yuzde"), 1) + " %</b> karsiligidir."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="ISO 5801 / TS EN 12237 / SMACNA",
        kaynak="ISO 5801 (fan egrisi), TS EN 12237 (kanal sizdirmazligi), SMACNA / DW/144 (kanal boyutlandirma)",
        formuller=[
            "lambda: Haaland bagintisi (Colebrook yaklasimi), Re = v*D/nu",
            "K_i = (lambda*L/D + Sigma zeta) * rho/(2*A^2)   [Pa/(m3/s)^2]",
            "Newton-Raphson: Sigma sqrt(dp/K_i) = Q_toplam",
            "Damper: dp_ek = dp_ortak - K_i*Q_tasarim^2 ; zeta_ek = dp_ek/(0.5*rho*v^2)",
            "Fan calisma noktasi: p = a - b*Q ile p = K_eff*Q^2 kesisimi",
        ],
    )
    motor.paragraf(
        "Direnc katsayilari anma debisindeki Reynolds sayisiyla hesaplanir; dirsek kaybi 0.25 zeta/adet "
        "kabuluyle eklenir. Sistem egrisi dengelenmis agin K*Q^2 egrisidir, fan egrisi iki noktadan "
        "(kapali basinc ve anma noktasi) dogrusal alinir."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(3, "Ag ve Fan Girdileri")
    girdi_dallar = girdi_dict.get("dallar") or []
    if girdi_dallar:
        satirlar = []
        for i, dal in enumerate(girdi_dallar, 1):
            dal = dal if isinstance(dal, dict) else {}
            satirlar.append([
                i, _metin(dal.get("ad"), "Dal " + str(i)),
                _sayi(dal.get("debi_m3h"), 0), _sayi(dal.get("cap_mm"), 0),
                _sayi(dal.get("uzunluk_m"), 1), _metin(dal.get("dirsek_adet"), "0"),
                _sayi(dal.get("zeta"), 2),
            ])
        motor.tablo(
            "Tasarim Dallari",
            ["No", "Dal", "Debi (m3/h)", "Cap (mm)", "Uzunluk (m)", "Dirsek", "Ek zeta"],
            satirlar,
            genislikler=[1*cm, 4*cm, 3*cm, 2.5*cm, 2.5*cm, 1.5*cm, 1.5*cm],
        )
    else:
        motor.paragraf("<i>Dal girdisi kaydedilmemis; sonuc tablosu hesap anindaki agi yansitir.</i>")
    motor.tablo(
        "Fan Girdileri",
        ["Parametre", "Deger", "Birim"],
        [
            ["Toplam debi", _sayi(girdi_dict.get("toplam_debi_m3h"), 0), "m3/h"],
            ["Fan anma debisi", _sayi(girdi_dict.get("fan_debi_m3h"), 0), "m3/h"],
            ["Fan anma basinci", _sayi(girdi_dict.get("fan_basinc_pa"), 1), "Pa"],
            ["Fan kapali basinci", _sayi(girdi_dict.get("fan_kapali_basinc_pa"), 1), "Pa"],
        ],
        genislikler=[6.5*cm, 5*cm, 4.5*cm],
    )

    motor.bolum(4, "Akis Dagilimi ve Dengeleme")
    if dallar:
        motor.tablo(
            "Dal Sonuclari",
            ["No", "Dal", "Cap (mm)", "Tasarim", "Hesap", "Sapma %", "Hiz (m/s)", "Damper (Pa)"],
            [[i, _metin(d.get("ad"), "-"), _sayi(d.get("cap_mm"), 0),
              _sayi(d.get("tasarim_debi_m3h"), 0), _sayi(d.get("hesaplanan_debi_m3h"), 0),
              _sayi(d.get("sapma_yuzde"), 1), _sayi(d.get("hiz_ms"), 2),
              _sayi(d.get("gerekli_damper_pa"), 1)] for i, d in enumerate(dallar, 1)],
            genislikler=[1*cm, 3*cm, 2*cm, 2.5*cm, 2.5*cm, 2*cm, 2*cm, 1.5*cm],
        )
        motor.tablo(
            "Damper ve Yerel Kayip Katsayilari",
            ["No", "Dal", "zeta ek", "Basinc kaybi (Pa)", "lambda"],
            [[i, _metin(d.get("ad"), "-"), _sayi(d.get("gerekli_zeta"), 2),
              _sayi(d.get("basinc_kaybi_pa"), 1), _sayi(d.get("lambda_"), 4)]
             for i, d in enumerate(dallar, 1)],
            genislikler=[1*cm, 6*cm, 3*cm, 4*cm, 2*cm],
        )
    motor.tablo(
        "Sistem ve Fan Ozeti",
        ["Buyukluk", "Deger", "Durum"],
        [
            ["Ortak basinc kaybi", _sayi(sonuc_dict.get("ortak_basinc_kaybi_pa"), 1) + " Pa", "-"],
            ["Sistem katsayisi K_eff", _sayi(sonuc_dict.get("sistem_katsayisi"), 4), "-"],
            ["En buyuk damper ihtiyaci", _sayi(sonuc_dict.get("en_buyuk_damper_pa"), 1) + " Pa",
             "GEREKLI" if dengeleme else "GEREKSIZ"],
            ["Fan calisma noktasi", _sayi(sonuc_dict.get("fan_calisma_debi_m3h"), 0) + " m3/h / " +
             _sayi(sonuc_dict.get("fan_calisma_basinc_pa"), 1) + " Pa",
             "GECTI" if uygun else "KONTROL"],
            ["Tasarim debisine oran", _sayi(sonuc_dict.get("fan_tasarim_debi_orani_yuzde"), 1) + " %",
             "+- %10 tolerans"],
        ],
        genislikler=[5.5*cm, 6*cm, 4.5*cm],
    )
    motor.icerik.append(PageBreak())

    motor.bolum(5, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Dogrulama olcutu: surtunme + yerel kayip toplami dp = (lambda*L/D + Sigma zeta)*rho*v^2/2 ile "
        "+- %1 icinde ortusmeli, fan calisma noktasi egri kesisimiyle saglanmalidir. Olcut "
        "<b>tests.web.test_calculation_engines.KanalAgiTestleri</b> ile olculur."
    )
    motor.paragraf(
        "Rapor, kaydedilmis web girdisi ve sonucundan uretilmistir. Kanal sizdirmazlik sinifi (TS EN 12237) "
        "ve akustik degerlendirme ayri hesaplanmalidir; nihai onay proje muellifi muhendise aittir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)


def saatlik_enerji_raporu(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu):
    """Saatlik 5R1C enerji simulasyonu icin uzman raporu (ISO 52016-1)."""
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak("SAATLIK ENERJI SIMULASYONU RAPORU", "ISO 52016-1 / 5R1C model")

    iklim = sonuc_dict.get("iklim") or {}
    isitma = sonuc_dict.get("isitma_kwh")
    sogutma = sonuc_dict.get("sogutma_kwh")

    motor.bolum(1, "Yonetici Ozeti")
    motor.paragraf(
        "Bu rapor, <b>" + _metin(sonuc_dict.get("sehir") or girdi_dict.get("sehir")) +
        "</b> iklimi icin " + _sayi(girdi_dict.get("alan_m2"), 0) + " m2 / " +
        _sayi(girdi_dict.get("hacim_m3"), 0) + " m3 hacimli tek bolgeli bir binanin saatlik 5R1C "
        "enerji simulasyonunu icerir. Kis tasarim sicakligi <b>" + _sayi(iklim.get("kis_tasarim_c"), 1) +
        " C</b>, yaz tasarim sicakligi <b>" + _sayi(iklim.get("yaz_tasarim_c"), 1) + " C</b> alinmistir."
    )
    motor.sonuc_kutusu(
        "YILLIK ISITMA ENERJISI",
        _sayi(isitma, 0),
        "kWh",
        True,
        "Ozgul: " + _sayi(sonuc_dict.get("isitma_kwh_m2"), 1) + " kWh/m2 - sogutma " +
        _sayi(sonuc_dict.get("sogutma_kwh_m2"), 1) + " kWh/m2",
    )
    motor.paragraf(
        "Yillik sogutma enerjisi <b>" + _sayi(sogutma, 0) + " kWh</b>. Tepe yukler: isitma <b>" +
        _sayi(sonuc_dict.get("tepe_isitma_w"), 0) + " W</b> (" + _sayi(sonuc_dict.get("tepe_isitma_w_m2"), 1) +
        " W/m2), sogutma <b>" + _sayi(sonuc_dict.get("tepe_sogutma_w"), 0) + " W</b>. Serbest salinim "
        "araligi <b>" + _sayi(sonuc_dict.get("serbest_seri_min_c"), 1) + " / " +
        _sayi(sonuc_dict.get("serbest_seri_max_c"), 1) + " C</b>."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(2, "Metodoloji ve Standartlar")
    motor.metodoloji(
        standart="TS EN ISO 52016-1 / TS EN ISO 13790",
        kaynak="ISO 52016-1 (saatlik 5R1C), ISO 13790 Ek C (basitlestirilmis model), ISO 52000-1 (cerceve)",
        formuller=[
            "C_m*dT_m/dt = H_tr_em*(T_ext - T_m) + H_tr_ms*(T_s - T_m) + Phi_m",
            "C_m*dT_s/dt = H_tr_w*(T_ext - T_s) + H_tr_ms*(T_m - T_s) + H_ve*(T_ve - T_s) + Phi_st",
            "T_air = (H_tr_is*T_s + H_ve*T_ve + Phi_ia)/(H_tr_is + H_ve)",
            "Ideal serbest yuk: set noktasini tutturan Phi_ek, iki ongoruyle dogrusal cozulur",
            "Yillik enerji: sum(Phi_ek)/1000  [kWh]",
        ],
    )
    motor.paragraf(
        "Iklim, tasarim sicakliklarindan turetilen tipik yil egrisidir (gercek TMY verisi degildir); gunes "
        "kazanci saatlik referans tablodan mevsimsel olcekle alinir. Isitma ve sogutma ideal (sinirsiz "
        "kapasiteli) sistem kabuluyle hesaplanir, bu yuzden tepe yukler kapasite secimi icin alt sinirdir."
    )
    motor.paragraf(
        "Kapsam siniri: tek bolge, sabit kullanim profili ve sabit ic kazanc kabulu; ilk 20 gunluk isinma "
        "turu muhasebeye dahil edilmez. Cok bolgeli ayirma, golgeleme geometrisi ve gercek sistem verimi "
        "bu raporun kapsaminda degildir."
    )
    motor.icerik.append(PageBreak())

    motor.bolum(3, "Hesap Girdileri")
    motor.tablo(
        "Bina ve Kabuk Girdileri",
        ["Parametre", "Deger", "Birim"],
        [
            ["Sehir", _metin(girdi_dict.get("sehir")), "-"],
            ["Kullanim profili", _metin(girdi_dict.get("kullanim_profili")), "-"],
            ["Isitilmis alan", _sayi(girdi_dict.get("alan_m2"), 1), "m2"],
            ["Ic hacim", _sayi(girdi_dict.get("hacim_m3"), 1), "m3"],
            ["Opak alan / U", _sayi(girdi_dict.get("opak_alan_m2"), 1) + " / " +
             _sayi(girdi_dict.get("opak_u_w_m2k"), 2), "m2 / W/m2K"],
            ["Pencere alani / U", _sayi(girdi_dict.get("pencere_alan_m2"), 1) + " / " +
             _sayi(girdi_dict.get("pencere_u_w_m2k"), 2), "m2 / W/m2K"],
            ["Pencere g degeri / golge", _sayi(girdi_dict.get("pencere_g_degeri"), 2) + " / " +
             _sayi(girdi_dict.get("golge_faktoru"), 2), "-"],
            ["Hava degisim sayisi", _sayi(girdi_dict.get("hava_degisim_1h"), 2), "1/h"],
            ["Ic kazanc", _sayi(girdi_dict.get("ic_kazanc_w_m2"), 1), "W/m2"],
            ["Set noktalari (isitma / sogutma)", _sayi(girdi_dict.get("isitma_set_c"), 1) + " / " +
             _sayi(girdi_dict.get("sogutma_set_c"), 1), "C"],
            ["Yon / gunes faktoru", _metin(girdi_dict.get("yon")) + " / " +
             _sayi(girdi_dict.get("gunes_faktoru"), 2), "-"],
            ["Isinma kapasitesi", _sayi(girdi_dict.get("isinma_kapasitesi_kj_m2k"), 0), "kJ/m2K"],
            ["Kutle alan orani", _sayi(girdi_dict.get("kutle_alan_orani"), 1), "-"],
        ],
        genislikler=[6.5*cm, 5.5*cm, 4*cm],
    )

    motor.bolum(4, "Isi Transferi ve Aylik Dagitim")
    motor.tablo(
        "5R1C Katsayilari",
        ["Katsayi", "Deger", "Aciklama"],
        [
            ["H_tr_is", _sayi(sonuc_dict.get("h_tr_is"), 2), "W/K (yuzey-ic hava)"],
            ["H_tr_ms", _sayi(sonuc_dict.get("h_tr_ms"), 2), "W/K (kutle-yuzey)"],
            ["H_tr_w", _sayi(sonuc_dict.get("h_tr_w"), 2), "W/K (pencere)"],
            ["H_tr_em", _sayi(sonuc_dict.get("h_tr_em"), 2), "W/K (opak)"],
            ["H_ve", _sayi(sonuc_dict.get("h_ve"), 2), "W/K (havalandirma)"],
            ["C_m", _sayi(sonuc_dict.get("c_m_mj_k"), 2), "MJ/K (isinma kapasitesi)"],
        ],
        genislikler=[4*cm, 4*cm, 8*cm],
    )
    aylik = sonuc_dict.get("aylik") or []
    if aylik:
        motor.tablo(
            "Aylik Enerji Dagitimi",
            ["Ay", "Dis ort. (C)", "Isitma (kWh)", "Sogutma (kWh)"],
            [[_metin(a.get("ay")), _sayi(a.get("dis_ort_c"), 1), _sayi(a.get("isitma_kwh"), 0),
              _sayi(a.get("sogutma_kwh"), 0)] for a in aylik],
            genislikler=[4*cm, 4*cm, 4*cm, 4*cm],
        )
    motor.paragraf("Model: <b>" + _metin(sonuc_dict.get("model"), "ISO 52016-1 5R1C") + "</b>")
    motor.icerik.append(PageBreak())

    motor.bolum(5, "Dogrulama ve Muhendis Onayi")
    motor.paragraf(
        "Dogrulama olcutu: sabit 0 C iklimde yillik isitma enerjisi H_es*DeltaT*8760 ile +- %2 icinde "
        "ortusmeli; tek zaman adimi ilerlemesi, 20 gunluk isinma turu muhasebe disi kalmali. Olcut "
        "<b>tests.web.test_calculation_engines.DinamikEnerjiTestleri</b> ile olculur."
    )
    motor.paragraf(
        "Rapor, kaydedilmis web girdisi ve sonucundan uretilmistir. Enerji kimlik belgesi hesabi, gercek "
        "TMY verisi ve sistem verimleri bu raporun kapsaminda degildir."
    )
    motor.imza()
    return motor.uret(cikti_yolu)
