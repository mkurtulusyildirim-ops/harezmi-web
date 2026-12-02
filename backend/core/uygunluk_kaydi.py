"""``UYGUNLIK_KAYDI.md`` üreticisi (tek kaynak: standart kataloğu + modül belgeleri).

Belge **elle yazılmaz**: standart kataloğu (`standart_katalogu`) ve modül "Hakkında"
verisinden (`app.module_docs`) türetilir. Böylece katalogda bir standart eklendiğinde,
durumu değiştiğinde veya bir sekme belgesi güncellendiğinde uygunluk kaydı sessizce
eskimez: `tests/web/test_release_gate.py` dosyanın kaynakla birebir aynı olduğunu
doğrular ve fark varsa yayını durdurur.

Yenilemek için (depo kökünden)::

    python backend/core/uygunluk_kaydi.py

Bu modül Qt/arayüz/web çerçevesi içe aktarmaz; yalnızca saf veri üretir.
"""
from __future__ import annotations

import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
_ROOT = _BACKEND.parent
for _yol in (str(_ROOT), str(_BACKEND)):
    if _yol not in sys.path:
        sys.path.insert(0, _yol)

from backend.core.standart_katalogu import (  # noqa: E402
    BELGE_TURU_UYARISI, DURUM_ETIKETLERI, DURUM_SIRASI, MOTOR_SURUMU,
    SOZLESME_SURUMU, kapsam_disi_listesi, katalog, durum_sayaci,
)

KAYIT_ADI = "UYGUNLIK_KAYDI.md"

# Hesap motoru -> (modül ya da sekme, ilgili standartlar, kaynak dosya, doğrulama testi, ölçüt).
# `modul` bir modül anahtarıysa modül "Hakkında" belgesi zorunludur; "sekme N" ise N numaralı
# sekme belgesi zorunludur. Standartların hiçbiri kapsam dışı/belirsiz olamaz ve en az biri
# "kodda uygulanır" olmalıdır; aksi hâlde motor iddiası boşta kalır (yayın kapısı denetler).
MOTORLAR = (
    dict(
        motor="PMV/PPD konfor", modul="konfor-pmv_ppd",
        dosya="backend/app/calculations/konfor.py",
        standartlar=("TS EN ISO 7730", "ASHRAE 55", "TS EN 16798-1"),
        test="tests.web.test_calculation_engines.KonforTestleri",
        olcut=("ISO 7730 Ek D referans örneği: 22 °C, 0,5 clo, 1,2 met, %60 RH → "
               "PMV ≈ -0,75 ± 0,03 · PPD %17 ± 0,5"),
    ),
    dict(
        motor="Aydınlatma (lümen yöntemi)", modul="aydinlatma-lumen",
        dosya="backend/app/calculations/aydinlatma.py",
        standartlar=("TS EN 12464-1", "TS EN 15193-1", "TS EN 15232-1"),
        test="tests.web.test_calculation_engines.AydinlatmaTestleri",
        olcut="Φ_toplam = E·A/(KU·MF) bağıntısı, oda endeksi ve armatür sayısı analitik çözümle ± %3",
    ),
    dict(
        motor="Paralel kanal dalı dengeleme", modul="hava-paralel_dal",
        dosya="backend/app/calculations/kanal_agi.py",
        standartlar=("ISO 5801 / ISO 3744", "TS EN 12237", "SMACNA / DW/144"),
        test="tests.web.test_calculation_engines.KanalAgiTestleri",
        olcut="Sürtünme + yerel kayıp toplamı Δp = (λ·L/D + Σζ)·ρv²/2 ile ± %1; fan çalışma noktası eğri kesişimi",
    ),
    dict(
        motor="Saatlik enerji simülasyonu (5R1C)", modul="enerji-saatlik_5r1c",
        dosya="backend/app/calculations/dinamik_enerji.py",
        standartlar=("TS EN ISO 52016-1", "TS EN ISO 13790", "TS EN ISO 52000-1"),
        test="tests.web.test_calculation_engines.DinamikEnerjiTestleri",
        olcut=("Sabit 0 °C iklimde yıllık ısıtma enerjisi H_eş·ΔT·8760 ile ± %2; "
               "tek zaman adımı ilerlemesi ve 20 günlük ısınma turu"),
    ),
    dict(
        motor="U değeri + TS 825 sınırı", modul="sekme 1",
        dosya="backend/app/routers/sekme1.py",
        standartlar=("TS EN ISO 6946", "TS 825", "TS EN ISO 13788"),
        test="tests.web.test_calculation_engines.Ts825UyumTestleri",
        olcut="Limit, bölge + bileşen tipi (duvar/çatı/taban) tablosundan; rapor motoruyla aynı kaynak",
    ),
)

DURUM_ACIKLAMALARI = {
    "uygulanir": "Hesap adımları motorda kodlanmış; çıktı bu bağıntıya dayanır.",
    "kismi": "Ana bağıntılar kodda; standardın bir bölümü basitleştirilmiş.",
    "referans": "Yalnızca yöntem seçimi, katalog verisi veya rapor metni için anılır.",
    "kapsam_disi": "Bu sürümde hesaplanmaz; arayüzde ve raporda açıkça belirtilir.",
}



def _tablo(basliklar, satirlar) -> list[str]:
    """Markdown tablo satırlarını üretir."""
    cizgi = "| " + " | ".join(basliklar) + " |"
    ayrac = "|" + "|".join("---" for _ in basliklar) + "|"
    govde = ["| " + " | ".join(str(hucre) for hucre in satir) + " |" for satir in satirlar]
    return [cizgi, ayrac] + govde


def _ozet_metni(sayac: dict) -> str:
    """Durum sayacını tek satırlık okunur özete çevirir."""
    parcalar = [f'{DURUM_ETIKETLERI[d].lower()} {sayac.get(d, 0)}'
                for d in DURUM_SIRASI if sayac.get(d, 0)]
    return " · ".join(parcalar) if parcalar else "kayıt yok"


def metin_uret() -> str:
    """Uygunluk kaydı belgesinin tam metnini üretir (deterministik)."""
    from backend.app import module_docs as MD

    kayitlar = katalog()
    satir = []
    satir.append("# Uygunluk Kaydı")
    satir.append("")
    satir.append(f"**Motor:** Harezmi MEK v{MOTOR_SURUMU} · hesap sözleşmesi "
                 f"v{SOZLESME_SURUMU}  ")
    satir.append(f"**Belge türü:** {BELGE_TURU_UYARISI}")
    satir.append("")
    satir.append("Bu dosya **otomatik üretilir**; elle düzenlenmez. Kaynaklar: "
                 "`backend/core/standart_katalogu.py` (standart kataloğu) ve "
                 "`backend/app/module_docs_data.py` (modül yöntem/formül/standart metinleri). "
                 "Yenilemek için `python backend/core/uygunluk_kaydi.py`; "
                 "`tests/web/test_release_gate.py` dosyanın kaynakla aynı olduğunu ve "
                 "listelenen her doğrulama testinin gerçekten çalıştığını denetler.")
    satir.append("")

    satir.append("## 1. Durum tanımları")
    satir.append("")
    satir.extend(_tablo(("Durum", "Anlamı"),
                        [[DURUM_ETIKETLERI[d], DURUM_ACIKLAMALARI[d]]
                         for d in DURUM_SIRASI if d in DURUM_ACIKLAMALARI]))
    satir.append("")
    satir.append("Katalogda bulunmayan bir kod `belirsiz` sayılır ve yayın kapısı testi "
                 "başarısız olur; böylece modül belgelerine sessizce yeni bir standart "
                 "iddiası eklenemez.")
    satir.append("")

    sayac = durum_sayaci(k["kod"] for k in kayitlar)
    satir.append(f"## 2. Standart kataloğu ({len(kayitlar)} kayıt)")
    satir.append("")
    satir.append(f"Dağılım: {_ozet_metni(sayac)}.")
    satir.append("")
    satir.extend(_tablo(("Kod", "Baskı", "Durum", "Kapsam"),
                        [[k["kod"], k["baski"], k["durum_etiket"], k["kapsam"]]
                         for k in kayitlar]))
    satir.append("")

    satir.append("## 3. Sekme bazlı belge kapsamı")
    satir.append("")
    satirlar = []
    for bilgi in MD.ozet():
        belge = MD.belge(bilgi["tab"])
        satirlar.append([
            bilgi["tab"], bilgi["ad"], len(bilgi["moduller"]),
            len(belge["formuller"]), len(belge["standartlar"]),
            _ozet_metni(belge["standart_ozeti"]),
        ])
    satir.extend(_tablo(("Sekme", "Ad", "Modül", "Formül", "Standart", "Standart durumu"),
                        satirlar))
    satir.append("")
    satir.append("Her sekmede yöntem, formül, standart, kaynak, kullanım adımı ve hesap "
                 "notu doludur; `module_docs.dogrula()` bunu denetler.")
    satir.append("")

    satir.append("## 4. Hesap motorları ve doğrulama")
    satir.append("")
    satir.extend(_tablo(
        ("Motor", "Modül / sekme", "İlgili standartlar", "Doğrulama testi", "Doğrulama ölçütü"),
        [[m["motor"], m["modul"], ", ".join(m["standartlar"]), f'`{m["test"]}`', m["olcut"]]
         for m in MOTORLAR]))
    satir.append("")
    satir.append("Motor kaynak dosyaları: " + ", ".join(f'`{m["dosya"]}`' for m in MOTORLAR) + ".")
    satir.append("")
    satir.append("Motorun ilgili standartlarından en az biri katalogda *kodda uygulanır* ya da "
                 "*kısmi uygulanır* durumunda olmak zorundadır; hiçbiri *kapsam dışı* veya "
                 "*belirsiz* olamaz. Listelenen doğrulama testleri yayın kapısı testinde "
                 "gerçekten çalıştırılır.")
    satir.append("")

    satir.append("## 5. Kapsam dışı yetenekler")
    satir.append("")
    satir.extend(_tablo(("Başlık", "Gerekçe"),
                        [[k["baslik"], k["gerekce"]] for k in kapsam_disi_listesi()]))
    satir.append("")

    satir.append("## 6. Doğrulama komutları")
    satir.append("")
    satir.append("Depo kökünden:")
    satir.append("")
    satir.append("```")
    satir.append('python -m unittest discover -s tests\\web -p "test_*.py"')
    satir.append("```")
    satir.append("")
    satir.append("Yayın kapısı (bu belge + standart sınıflandırması + motor testleri):")
    satir.append("")
    satir.append("```")
    satir.append("python -m unittest tests.web.test_release_gate -v")
    satir.append("```")
    satir.append("")
    return "\n".join(satir)


def yaz(hedef: Path | str | None = None) -> Path:
    """Belgeyi verilen yola (varsayılan: depo kökü) yazar ve yolu döndürür."""
    yol = Path(hedef) if hedef else _BACKEND.parent / KAYIT_ADI
    with open(yol, "w", encoding="utf-8", newline="\n") as dosya:
        dosya.write(metin_uret())
    return yol


if __name__ == "__main__":
    print(yaz())
