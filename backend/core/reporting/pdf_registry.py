"""PDF Rapor Kayit Sistemi - 66 PDF motorunu merkezi yonetir."""
from pathlib import Path
from datetime import datetime

from core.reporting.uzman_rapor_motoru import (
    u_hesabi_raporu, isitma_raporu, isi_kazanci_raporu,
    havalandirma_raporu, yangin_raporu, sihhi_raporu,
    buhar_raporu, havuz_raporu, vrv_kapasite_raporu,
    klima_santrali_raporu,
    dxf_denetimi_raporu,
    ISITMA_ALT_MODULLERI, HAVALANDIRMA_ALT_MODULLERI,
    YANGIN_ALT_MODULLERI, SIHHI_ALT_MODULLERI,
    HAVUZ_ALT_MODULLERI, BUHAR_ALT_MODULLERI, SOGUTMA_ALT_MODULLERI,
)
from core.reporting.hesap_motoru_raporlari import (
    konfor_raporu, aydinlatma_raporu, kanal_dali_raporu, saatlik_enerji_raporu,
)


def _alt_wrapper(alt_dict, modul_id):
    """Alt modulu yalnizca gercek çalışma verisiyle raporlar."""
    def wrapper(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu, **kw):
        modul = alt_dict[modul_id]
        from core.reporting.live_module_report import live_module_pdf
        return live_module_pdf(
            proje_adi=proje_adi, muhendis=muhendis, oda_sicil=oda_sicil,
            modul=modul,
            girdi_dict=girdi_dict,
            sonuc_dict=sonuc_dict,
            cikti_yolu=cikti_yolu,
        )
    wrapper._modul = alt_dict[modul_id]
    return wrapper


# Ana sekmeler


def _hakedis_wrapper(proje_adi, muhendis, oda_sicil, girdi_dict, sonuc_dict, cikti_yolu, **kw):
    """Hakedis mevcut PDF generator'ini kullanir."""
    try:
        from core.hakedis.pdf_generator import generate_pdf
        # Basit PDF uret
        from core.reporting.uzman_rapor_motoru import UzmanRaporMotoru
        motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
        motor.kapak("HAKEDIS RAPORU", "Metraj ve Maliyet")
        motor.bolum(1, "Yonetici Ozeti")
        motor.paragraf("Hakedis detaylari icin lutfen mevcut '📄 Ozet & PDF' sekmesini kullanin.")
        motor.imza()
        return motor.uret(cikti_yolu)
    except Exception as e:
        raise RuntimeError("Hakedis PDF: " + str(e))

PDF_URETICILERI = {
    "u_hesabi": u_hesabi_raporu,
    "isitma": isitma_raporu,
    "isi_kazanci": isi_kazanci_raporu,
    "havalandirma": havalandirma_raporu,
    "yangin": yangin_raporu,
    "sihhi": sihhi_raporu,
    "buhar": buhar_raporu,
    "havuz": havuz_raporu,
    "vrv_kapasite": vrv_kapasite_raporu,
    "klima_santrali": klima_santrali_raporu,
    "hakedis": _hakedis_wrapper,
    "dxf_denetimi": dxf_denetimi_raporu,
    # Yeni hesap motorlari: konfor, aydinlatma, paralel kanal dali, saatlik enerji
    "konfor_pmv_ppd": konfor_raporu,
    "aydinlatma_lumen": aydinlatma_raporu,
    "kanal_paralel_dal": kanal_dali_raporu,
    "enerji_saatlik_5r1c": saatlik_enerji_raporu,
}

# Alt moduller
for _mid in ISITMA_ALT_MODULLERI:
    _key = _mid if _mid.startswith("isitma_") else f"isitma_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(ISITMA_ALT_MODULLERI, _mid)
for _mid in HAVALANDIRMA_ALT_MODULLERI:
    _key = _mid if _mid.startswith("havalandirma_") else f"havalandirma_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(HAVALANDIRMA_ALT_MODULLERI, _mid)
for _mid in YANGIN_ALT_MODULLERI:
    _key = _mid if _mid.startswith("yangin_") else f"yangin_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(YANGIN_ALT_MODULLERI, _mid)
for _mid in SIHHI_ALT_MODULLERI:
    _key = _mid if _mid.startswith("sihhi_") else f"sihhi_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(SIHHI_ALT_MODULLERI, _mid)
for _mid in HAVUZ_ALT_MODULLERI:
    _key = _mid if _mid.startswith("havuz_") else f"havuz_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(HAVUZ_ALT_MODULLERI, _mid)
for _mid in BUHAR_ALT_MODULLERI:
    _key = _mid if _mid.startswith("buhar_") else f"buhar_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(BUHAR_ALT_MODULLERI, _mid)
for _mid in SOGUTMA_ALT_MODULLERI:
    _key = _mid if _mid.startswith("sogutma_") else f"sogutma_{_mid}"
    PDF_URETICILERI[_key] = _alt_wrapper(SOGUTMA_ALT_MODULLERI, _mid)


def pdf_uret(arac_adi, proje_adi="Proje", muhendis="", oda_sicil="",
             girdi_dict=None, sonuc_dict=None, cikti_yolu=None):
    """Merkezi PDF uret. arac_adi: 'klima_santrali', 'isitma_kazan', vs."""
    if arac_adi not in PDF_URETICILERI:
        raise ValueError(f"'{arac_adi}' icin PDF ureticisi yok. Gecerli: {list(PDF_URETICILERI.keys())[:10]}...")

    # Boş girdilerle rapor motorlarının örnek/şablon verilerini gerçek proje
    # sonucu gibi kullanmasını engelle. Rapor yalnızca aktif hesap verisiyle üretilir.
    if not isinstance(girdi_dict, dict) or not girdi_dict:
        raise ValueError("PDF için gerçek hesap girdileri bulunamadı; örnek değerlerle proje raporu üretilmedi.")
    if not isinstance(sonuc_dict, dict) or not sonuc_dict:
        raise ValueError("PDF için başarılı hesap sonucu bulunamadı; önce ilgili modülde hesabı çalıştırın.")

    if cikti_yolu is None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        cikti_yolu = f"projeler/raporlama/AI_{arac_adi}_{ts}.pdf"

    uretici = PDF_URETICILERI[arac_adi]
    return uretici(
        proje_adi=proje_adi, muhendis=muhendis or "Belirtilmedi",
        oda_sicil=oda_sicil or "-",
        girdi_dict=girdi_dict or {}, sonuc_dict=sonuc_dict or {},
        cikti_yolu=cikti_yolu,
    )


def pdf_uretici_listesi():
    """Tum PDF ureticilerinin listesini dondurur."""
    return sorted(PDF_URETICILERI.keys())


def pdf_uretici_sayisi():
    return len(PDF_URETICILERI)
