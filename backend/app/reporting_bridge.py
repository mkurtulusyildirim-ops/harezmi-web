"""Web hesap kayıtlarını masaüstü uzman PDF motorlarına bağlar.

Masaüstü sürümdeki 70+ PDF üreticisi ``core.reporting.pdf_registry`` içinde
hazırdır; ancak web sonuç ekranı yalnızca genel amaçlı JSON dökümü
üretiyordu. Bu köprü, web modül anahtarını doğru üreticiye eşler ve üretici
web girdi şemasıyla uyumlu değilse aynı uzman rapor motorunu kullanarak
canlı girdi/sonuç tablolarından güvenli bir rapor üretir.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


# Web modül anahtarı -> core.reporting.pdf_registry üretici anahtarı.
# Yalnızca gerçekten karşılığı olan modüller eşlenir; eşlenmeyen modüller
# canlı modül raporuyla (kapak + girdi + sonuç + yöntem) raporlanır.
REPORT_KEYS: dict[str, str] = {
    # Isıtma ana ve alt modülleri
    "kazan": "isitma_kazan_secimi",
    "radyator": "isitma_radyator_secimi",
    "genlesme": "isitma_genlesme_tanki",
    "isi-pompasi": "isitma_isi_pompasi",
    "boru": "isitma_boru_capi",
    "dogalgaz": "isitma_dogalgaz_boru_capi",
    "akumulasyon": "isitma_akumulasyon_boyler",
    "boyler": "isitma_akumulasyon_boyler",
    "esanjör": "isitma_isi_degistirici",
    "denge": "isitma_hidrolik_denge",
    "baglanti": "isitma_radyator_secimi",
    "baca": "isitma_baca_hesabi",
    "harici_yerden_isitma_hesapla": "isitma_yerden_isitma",
    "harici_sirkulasyon_pompasi_hesapla": "isitma_sirkulasyon_pompasi",
    "harici_borulama_hesapla": "isitma_boru_capi",
    "harici_serpantin_hesapla": "isitma_isi_degistirici",
    # Soğutma / VRF
    "harici_chiller_hesapla": "sogutma_chiller_hesabi",
    "harici_sogutma_kulesi_hesapla": "sogutma_kulesi_hesabi",
    "harici_soguk_hava_deposu_hesapla": "sogutma_soguk_hava_deposu_hesabi",
    "harici_hidronik_dengeleme_hesapla": "sogutma_hidronik_dengeleme_sogutma",
    "harici_hvac_otomasyon_hesapla": "sogutma_hvac_otomasyonu_bms",
    "harici_vrf_hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrf-tasarim": "sogutma_vrf_sistemleri_hesabi",
    "vrv_secim_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrv_boru_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrv_sarj_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrv_kapasite_motoru-hesapla": "vrv_kapasite",
    "vrv_enerji_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrv_refnet_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrv_yag_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    "vrv_ses_motoru-hesapla": "sogutma_vrf_sistemleri_hesabi",
    # Klima santrali / havalandırma
    "harici_klima_santrali_hesapla": "klima_santrali",
    "ahu-hucre": "klima_santrali",
    "ahu_model_secim_motoru-sec": "klima_santrali",
    "hava-hesapla_v6": "havalandirma_kanal_hesabi",
    "hava-kanal_boyutlandir": "havalandirma_kanal_hesabi",
    "hava-fan_sec": "havalandirma_kanal_hesabi",
    "hava-menfez_sec": "havalandirma_kanal_hesabi",
    "hava-duman_kontrolu": "havalandirma_kanal_hesabi",
    "hava-psikrometri": "havalandirma_kanal_hesabi",
    "hava-basinclandirma_merdiven": "havalandirma_merdiven_basinclandirma",
    "hava-basinclandirma_asansor": "havalandirma_asansor_basinclandirma",
    "hava-siginak_havalandirma": "havalandirma_siginak_havalandirma",
    "hava-siginak_taze_hava": "havalandirma_siginak_taze_hava",
    "hava-otopark_havalandirma": "havalandirma_otopark_havalandirma",
    "hava-fan_akustik": "havalandirma_kanal_hesabi",
    "hava-kanal_surtunme": "havalandirma_kanal_hesabi",
    "hava-ashrae_62_1": "havalandirma_kanal_hesabi",
    "sihhi-su_boru_kaybi": "sihhi_temiz_su_boru_capi",
    "yangin-sprinkler_uzak_alan": "yangin_hidrolik",
    # Havuz
    "havuz_motoru-havuz_hacmi_hesapla": "havuz_hacmi",
    "havuz_motoru-havuz_isi_kaybi_hesapla": "havuz_isi_kaybi",
    "havuz_motoru-havuz_isitma_hesapla": "havuz_isitma",
    "havuz_motoru-havuz_sirkulasyon_hesapla": "havuz_sirkulasyon",
    "havuz_motoru-havuz_filtrasyon_hesapla": "havuz_filtrasyon",
    "havuz_motoru-havuz_pompa_hesapla": "havuz_pompa",
    "havuz_motoru-havuz_boru_hesapla": "havuz_boru",
    "havuz_motoru-havuz_kimyasal_hesapla": "havuz_kimyasal",
    "havuz_motoru-havuz_nem_alma_hesapla": "havuz_nem_alma",
    "havuz_motoru-havuz_su_dengesi_hesapla": "havuz_su_dengesi",
    "havuz_motoru-havuz_sus_fiskiye_hesapla": "havuz_sus_fiskiye",
    "havuz_motoru-havuz_buhar_entegrasyon_hesapla": "havuz_buhar_entegrasyon",
    "havuz_motoru-havuz_projesi_hesapla": "havuz",
    # Sıhhi tesisat
    "sihhi_motoru-bahce_sulama_hesapla": "sihhi_bahce_sulama_hidroforu",
    "sihhi_motoru-gri_su_hesapla": "sihhi_gri_su",
    "sihhi_motoru-hidrofor_hesapla": "sihhi_hidrofor_hesabi",
    "sihhi_motoru-pis_su_hesapla": "sihhi_pis_su_tesistati",
    "sihhi_motoru-sicak_su_sirkulasyon_hesapla": "sihhi_sicak_su_sirkulasyon",
    "sihhi_motoru-su_deposu_hesapla": "sihhi_su_deposu",
    "sihhi_motoru-temiz_su_boru_capi_hesapla": "sihhi_temiz_su_boru_capi",
    "sihhi_motoru-yagmur_hasadi_hesapla": "sihhi_yagmur_hasadi",
    "sihhi_motoru-yagmur_inis_hesapla": "sihhi_yagmur_inis",
    "peyzaj_hidrofor_motoru-hesapla": "sihhi_peyzaj_hidrofor",
    "peyzaj_hidrofor_motoru-sprinkler_yogunluk": "sihhi_peyzaj_hidrofor",
    # Yangın
    "yangin_motoru-algilama_hesapla": "yangin_algilama",
    "yangin_motoru-boru_capi_hesapla": "yangin_boru_capi",
    "yangin_motoru-damper_hesapla": "yangin_damperi",
    "yangin_motoru-depo_hesapla": "yangin_su_deposu",
    "yangin_motoru-dolap_hesapla": "yangin_dolabi_secimi",
    "yangin_motoru-gazli_hesapla": "yangin_gazli_sondurme",
    "yangin_motoru-hidrant_hesapla": "yangin_hidrant_secimi",
    "yangin_motoru-hidrolik_hesapla": "yangin_hidrolik",
    "yangin_motoru-pompa_hesapla": "yangin_pompasi",
    "yangin_motoru-sprinkler_hesapla": "yangin_sprinkler_yerlesimi",
    "yangin_motoru-yangin_projesi_hesapla": "yangin",
    # Buhar
    "buhar_motoru-boru_capi_hesapla": "buhar_hatti_boru_capi",
    "buhar_motoru-ekipman_hesapla": "buhar_kullanim_ekipmanlari",
    "buhar_motoru-kazan_hesapla": "buhar_kazani",
    "buhar_motoru-kondens_hesapla": "buhar_kondens_tanki_pompa",
    "buhar_motoru-yalitim_hesapla": "buhar_boru_yalitim",
    # Ana sekmeler
    "isi-kazanci": "isi_kazanci",
    # Yeni hesap motorlari (uzman PDF: core.reporting.hesap_motoru_raporlari)
    "konfor-pmv_ppd": "konfor_pmv_ppd",
    "aydinlatma-lumen": "aydinlatma_lumen",
    "hava-paralel_dal": "kanal_paralel_dal",
    "enerji-saatlik_5r1c": "enerji_saatlik_5r1c",
}


def report_key(module: str) -> str | None:
    """Web modülü için varsa masaüstü PDF üretici anahtarını döndürür."""
    return REPORT_KEYS.get(module)


def available_report_keys() -> list[str]:
    """Masaüstü PDF kayıt defterindeki tüm üretici anahtarları."""
    from core.reporting.pdf_registry import pdf_uretici_listesi

    return pdf_uretici_listesi()


def _project_identity(project: dict[str, Any]) -> dict[str, str]:
    kunye = project.get("data", {}).get("kunye", {}) or {}
    return {
        "proje_adi": str(project.get("name") or kunye.get("proje_adi") or "Proje"),
        "muhendis": str(kunye.get("proje_muellifi") or kunye.get("muhendis") or "Belirtilmedi"),
        "oda_sicil": str(kunye.get("oda_sicil") or "-"),
    }


def _module_metadata(module: str, label: str) -> dict[str, Any]:
    return {
        "ad": label or module,
        "alt_baslik": "Web hesap kaydı · gerçek girdi ve sonuç",
        "standart": (
            "Rapor, web arayüzünde çalıştırılan hesabın kaydedilmiş girdi ve "
            "sonuçlarını içerir. Standart uygunluk denetimi ayrıca yapılmalıdır."
        ),
        "kaynak": "Harezmi MEP hesap kaydı",
        "formuller": [],
    }


def _normalized_payload(
    module: str, girdi: dict[str, Any], sonuc: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Bazı masaüstü raporlarının beklediği alan adlarını web kaydına uyarlar."""
    girdi = dict(girdi)
    sonuc = dict(sonuc)
    if module == "isi-kazanci":
        alan = girdi.get("mahal_alan_m2")
        if alan is not None and "toplam_alan_m2" not in girdi:
            girdi["toplam_alan_m2"] = alan
        if "sehir" not in girdi:
            girdi["sehir"] = "Belirtilmedi"
        if "q_duyulur_w" not in sonuc:
            sonuc["q_duyulur_w"] = float(sonuc.get("serpantin_duyulur_kw", 0) or 0) * 1000
        if "q_gizli_w" not in sonuc:
            sonuc["q_gizli_w"] = float(sonuc.get("serpantin_gizli_kw", 0) or 0) * 1000
    return girdi, sonuc




def _hakedis_pdf(project: dict[str, Any], result: dict[str, Any]) -> bytes:
    """Keşif sonucundan masaüstü Emlak Konut formatlı hakediş PDF'i üretir."""
    from datetime import date
    from types import SimpleNamespace
    from core.hakedis.pdf_generator import generate_pdf as hakedis_pdf

    sonuc = result.get("result") or {}
    girdi = result.get("input") or {}
    kunye = project.get("data", {}).get("kunye", {}) or {}
    ozet = dict(sonuc.get("ozet") or {})
    if not ozet:
        raise ValueError("Hakediş özeti bulunamadı; hesabı yeniden çalıştırın.")
    sozlesme = float(sonuc.get("sozlesme_bedeli_tl") or girdi.get("sozlesme_bedeli_tl") or 0)
    proje = SimpleNamespace(
        name=project.get("name") or "Proje",
        idare=kunye.get("isveren") or "İDARE",
        yuklenici=kunye.get("yuklenici") or kunye.get("proje_muellifi") or "YÜKLENİCİ",
        musavir=kunye.get("musavir") or kunye.get("proje_muellifi") or "MÜŞAVİR",
        yuklenici_yetkili=kunye.get("yuklenici_yetkili") or "",
        musavir_yetkili=kunye.get("musavir_yetkili") or "",
        kontrol_amiri=kunye.get("kontrol_amiri") or "",
        contract_amount=sozlesme,
        ihale_tarihi=kunye.get("ihale_tarihi") or "",
        yer_teslim=kunye.get("yer_teslim") or "",
        is_suresi_gun=kunye.get("is_suresi_gun") or 0,
        kdv_orani=float(girdi.get("kdv_yuzde", 20) or 0) / 100,
        tevkifat_orani=float(girdi.get("tevkifat_yuzde", 0) or 0) / 100,
        stopaj_orani=float(girdi.get("stopaj_yuzde", 0) or 0) / 100,
        gecici_kabul_orani=float(girdi.get("teminat_yuzde", 0) or 0) / 100,
        ek_teminat_orani=0.0,
        avans_kesinti_orani=float(girdi.get("avans_kesinti_yuzde", 0) or 0) / 100,
    )
    donem = sonuc.get("donem_tarihi") or girdi.get("donem_tarihi") or date.today()
    no = int(sonuc.get("hakedis_no") or girdi.get("hakedis_no") or 1)
    stream = hakedis_pdf(proje, ozet, no, donem)
    data = stream.getvalue()
    if not data.startswith(b"%PDF"):
        raise ValueError("Hakediş PDF motoru geçerli PDF üretmedi.")
    return data


def generate_pdf(project: dict[str, Any], result: dict[str, Any]) -> tuple[bytes, str]:
    """Kayıtlı bir web hesabından uzman PDF üretir.

    Dönüş: ``(pdf_baytlari, kullanilan_yol)``. ``kullanilan_yol`` değeri
    ``"uzman:<üretici>"`` veya ``"canli:<modül>"`` biçimindedir. Örnek
    değerlerle rapor üretilmez; girdi veya sonuç boşsa hata verilir.
    """
    module = str(result.get("module") or "")
    label = str(result.get("label") or module)
    girdi = result.get("input")
    sonuc = result.get("result")
    if not isinstance(girdi, dict) or not girdi:
        raise ValueError("PDF için kayıtlı hesap girdisi bulunamadı; önce hesabı çalıştırın.")
    if not isinstance(sonuc, dict) or not sonuc:
        raise ValueError("PDF için başarılı hesap sonucu bulunamadı; önce hesabı çalıştırın.")

    girdi, sonuc = _normalized_payload(module, girdi, sonuc)
    kimlik = _project_identity(project)
    key = report_key(module)
    errors: list[str] = []
    if module in ("kesif", "hakedis") and isinstance(sonuc.get("ozet"), dict):
        try:
            return _hakedis_pdf(project, result), "hakedis:emlak-konut"
        except Exception as exc:
            log.warning("Hakediş PDF motoru başarısız: %s", exc)
            errors.append(f"hakediş: {exc}")
    temp_dir = Path(tempfile.mkdtemp(prefix="harezmi-rapor-"))
    try:
        if key:
            try:
                from core.reporting.pdf_registry import pdf_uret

                path = Path(temp_dir) / "uzman.pdf"
                pdf_uret(
                    key,
                    proje_adi=kimlik["proje_adi"],
                    muhendis=kimlik["muhendis"],
                    oda_sicil=kimlik["oda_sicil"],
                    girdi_dict=girdi,
                    sonuc_dict=sonuc,
                    cikti_yolu=str(path),
                )
                data = path.read_bytes()
                if data.startswith(b"%PDF"):
                    return data, f"uzman:{key}"
                errors.append(f"{key}: geçerli PDF üretilmedi")
            except Exception as exc:  # üretici şeması web kaydıyla uyuşmayabilir
                log.warning("Uzman PDF üreticisi başarısız (%s): %s", key, exc)
                errors.append(f"{key}: {exc}")

        try:
            from core.reporting.live_module_report import live_module_pdf

            path = Path(temp_dir) / "canli.pdf"
            live_module_pdf(
                proje_adi=kimlik["proje_adi"],
                muhendis=kimlik["muhendis"],
                oda_sicil=kimlik["oda_sicil"],
                girdi_dict=girdi,
                sonuc_dict=sonuc,
                cikti_yolu=str(path),
                modul=_module_metadata(module, label),
            )
            data = path.read_bytes()
            if not data.startswith(b"%PDF"):
                raise ValueError("Canlı rapor motoru geçerli PDF üretmedi.")
            return data, f"canli:{module}"
        except Exception as exc:
            errors.append(f"canlı rapor: {exc}")
            raise RuntimeError("Uzman PDF üretilemedi. " + " | ".join(errors)) from exc
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

