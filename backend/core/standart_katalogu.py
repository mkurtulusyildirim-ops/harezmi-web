"""Motor sürümü, standart iddia kataloğu ve kapsam sınırları.

Bu modül bilinçli olarak **hiçbir Qt/arayüz/web çerçevesi içe aktarmaz**.
Masaüstü uygulaması ve web uygulaması aynı hesap çekirdeğini kullanır; buradaki
katalog iki uygulamanın da "hangi standart ne ölçüde uygulanıyor" sorusuna aynı
cevabı vermesini sağlar. Yani iki ürün birbirinden bağımsız çalışır ama
standart beyanı tek kaynaktan gelir.

`durum` alanının anlamı:

* ``uygulanir``   : Hesap adımları motorda kodlanmış; çıktı bu bağıntıya dayanır.
* ``kismi``       : Ana bağıntılar kodda; standardın bir bölümü basitleştirilmiş.
* ``referans``    : Yalnızca yöntem seçimi, katalog verisi veya rapor metni için anılır.
* ``kapsam_disi`` : Bu sürümde hesaplanmaz. Arayüzde ve raporda açıkça belirtilir.

Katalogda bulunmayan bir kod ``belirsiz`` sayılır ve yayın kapısı testi
başarısız olur; böylece yeni bir standart iddiası sessizce eklenemez.
"""
from __future__ import annotations

import re
from datetime import datetime

MOTOR_SURUMU = "2.1.0"
SOZLESME_SURUMU = "1.0"

DURUM_ETIKETLERI = {
    "uygulanir": "Kodda uygulanır",
    "kismi": "Kısmi uygulanır",
    "referans": "Yalnızca referans",
    "kapsam_disi": "Kapsam dışı",
    "belirsiz": "Sınıflandırılmamış",
}

DURUM_SIRASI = ("uygulanir", "kismi", "referans", "kapsam_disi", "belirsiz")

# Raporlarda ve arayüzde görünen belge türü uyarısı.
BELGE_TURU_UYARISI = (
    "Bu çıktı bir tasarım/hesap belgesidir; resmî BEP-TR enerji kimlik belgesi, "
    "onaylı proje veya yetkili kurum belgesi yerine geçmez."
)

# Ürün sınıfı farkı olan, bu sürümde hesaplanmayan yetenekler.
# "Eksik" değil, yazılı konumlandırma sınırıdır; arayüz kapsam sayfası,
# README_WEB ve yayın kapısı aynı listeyi kullanır.
KAPSAM_DISI = (
    {
        "baslik": "Hesaplamalı akışkanlar dinamiği (CFD)",
        "gerekce": "Hava dağılımı/konfor alanı analizi için CFD çözücü yok; "
                   "kanal ve mahal debileri standart bağıntılarla boyutlandırılır.",
    },
    {
        "baslik": "BIM modelleme ve CAD çizim editörü",
        "gerekce": "IFC import/export ve DXF okuma var; duvar/tesisat modeli "
                   "yazılım içinde çizilmez, Revit/CAD ile çalışılır.",
    },
    {
        "baslik": "Resmî BEP-TR enerji kimlik belgesi",
        "gerekce": "EKB çıktısı hesaplama özetidir; resmî belge yetkili kurum "
                   "tarafından düzenlenir.",
    },
    {
        "baslik": "Üretici sertifikalı ürün kataloğu ve resmî rayiç veritabanı",
        "gerekce": "Fiyatlar ve seçim tabloları kullanıcı kütüphanesinden gelir; "
                   "resmî birim fiyat/rayiç servisi entegre değildir.",
    },
    {
        "baslik": "Oda akustiği ve titreşim tasarımı (EN 12354 serisi)",
        "gerekce": "Akustik yayılım hesabı bu sürümde yok; kanal hızı ve "
                   "ünite ses gücü seviyeleri raporlanır.",
    },
    {
        "baslik": "Tam doğrulanmış dinamik simülasyon (EnergyPlus/Modelica)",
        "gerekce": "5R1C saatlik zarf modeli var; EnergyPlus eş simülasyonu ve "
                   "ASHRAE 140 tam doğrulama seti yol haritasındadır.",
    },
)

# kod -> (durum, baski, kapsam aciklamasi)
_KAYITLAR = {
    "TS 825": ("uygulanir", "2024", "Bölgesel U sınırları, yıllık ısıtma/soğutma enerjisi, Glaser nem denetimi"),
    "TS 2164": ("uygulanir", "1984", "Mahal ısı kaybı, iç/dış sıcaklık tabloları, radyatör seçimi"),
    "TS EN 12831-1": ("kismi", "2017", "Φ_T/Φ_V/Φ_inf var; Φ_RH, bölgeleme ve ısıtma süresi basitleştirilmiş"),
    "TS EN 12828": ("uygulanir", "2014", "Genleşme deposu hacmi, ön basınç, emniyet ventili boyutu"),
    "TS EN 1264": ("uygulanir", "2015", "Yerden ısıtma yüzey sıcaklık sınırı ve ısı çıkışı"),
    "TS EN 442": ("kismi", "2015", "Radyatör ΔT düzeltmesi; norm ısı çıkışı kullanıcı kütüphanesinden"),
    "TS EN 12897": ("referans", "2016", "Boyler hacmi ve ön ısıtma süresi bağlam metni"),
    "TS EN 12897 / TS EN 12566": ("referans", "2016", "Boyler/atık su arıtma atıf metni"),
    "TS EN 13384-1": ("uygulanir", "2015", "Baca çekişi, basınç dengesi ve kesit kontrolü"),
    "TS EN 15502 / TS EN 1775": ("referans", "2015", "Kazan/gaz hattı atfı; gaz tesisatı hesabı yok"),
    "TS EN 14394 / TS EN 303-5": ("referans", "2014", "Kazan verim sınıfı atfı"),
    "TS EN ISO 6946": ("uygulanir", "2017", "Katmanlı yapı elemanı R ve U hesabı, yüzey dirençleri"),
    "TS EN ISO 10211": ("kismi", "2017", "ψ·L + χ·n ısı köprüsü eklemesi; 2B alan çözümü yok"),
    "TS EN ISO 10456": ("uygulanir", "2011", "λ sıcaklık/nem düzeltme faktörleri"),
    "TS EN ISO 13788": ("uygulanir", "2013", "Katman katman Glaser buhar difüzyonu ve yoğuşma denetimi"),
    "TS EN ISO 13789": ("kismi", "2017", "Toplam ısı transfer katsayısı; detaylı köprü kataloğu yok"),
    "TS EN ISO 10077-1": ("kismi", "2017", "Pencere U değeri çerçeve/cam ağırlıklı hesap"),
    "TS EN ISO 13370": ("kismi", "2017", "Toprak temaslı döşeme için eşdeğer U yaklaşımı"),
    "TS EN ISO 13790": ("kismi", "2008", "5R1C düğüm katsayıları ve saatlik çözüm; aylık yöntem kullanılmıyor"),
    "TS EN ISO 52000-1": ("referans", "2017", "Enerji performansı çerçeve tanımları"),
    "TS EN ISO 52016-1": ("kismi", "2017", "5R1C saatlik zarf modeli (tek bölge, sabit senaryo)"),
    "TS EN ISO 7200": ("kapsam_disi", "2004", "Otomatik antet bloğu yok; PDF künyesi ayrı verilir"),
    "TS EN ISO 16739-1": ("kismi", "2018", "IFC 4.3 sınırlı import/export"),
    "ISO 16739-1 (IFC 4.3)": ("kismi", "2018", "IFC 4.3 sınırlı import/export"),
    "TS EN ISO 19650-1": ("referans", "2019", "BIM bilgi yönetimi atfı"),
    "TS EN ISO 19650-2": ("referans", "2019", "BIM teslim süreci atfı"),
    "ISO 19650-1": ("referans", "2019", "BIM bilgi yönetimi atfı"),
    "ISO 19650-2": ("referans", "2019", "BIM teslim süreci atfı"),
    "TS EN 17412-1": ("referans", "2021", "BIM bilgi seviyesi atfı"),
    "TS EN ISO 17412-1": ("referans", "2021", "BIM bilgi seviyesi atfı"),
    "TS EN ISO 12006-2": ("kismi", "2015", "Metraj sınıflandırma eşlemesi"),
    "TS EN ISO 10006": ("referans", "2017", "Proje yönetimi atfı"),
    "ISO 10006": ("referans", "2017", "Proje yönetimi atfı"),
    "TS EN ISO 5457": ("referans", "2000", "Pafta formatı atfı; otomatik antet/pafta üretimi yok"),
    "ISO 5457": ("referans", "1999", "Pafta formatı atfı; otomatik antet/pafta üretimi yok"),
    "TS EN ISO 12241": ("uygulanir", "2022", "Yinelemeli yalıtım kalınlığı ve yüzey sıcaklığı"),
    "ASHRAE Fundamentals": ("uygulanir", "2021", "RTS/CTS soğutma yükü, psikrometri, ADP/bypass/SHR"),
    "ASHRAE 62.1-2019": ("uygulanir", "2019", "Tablo 6-1 temiz hava debileri ve mahal bazlı toplama"),
    "ASHRAE 55": ("uygulanir", "2020", "PMV/PPD ve hava hızı konfor denetimi (ISO 7730 bağıntıları)"),
    "TS EN ISO 7730": ("uygulanir", "2005", "PMV/PPD, DR ve kategori A/B/C sınırları; giysi yüzey sıcaklığı ikiye bölme ile"),
    "ASHRAE 90.1": ("referans", "2022", "Zarf/enerji referans değerleri karşılaştırma metni"),
    "ASHRAE 15": ("referans", "2019", "Soğutucu şarj sınırı atfı; EN 378 sınıflandırması yok"),
    "AHRI 550/590": ("kismi", "2020", "Chiller COP/EER anma koşulu karşılaştırması"),
    "TS EN 16798-1": ("kismi", "2019", "İç ortam kategori eşikleri; tam bina enerji hesabı yok"),
    "TS EN 16798-3": ("referans", "2017", "Havalandırma sistemi sınıfı atfı"),
    "TS EN 1505 / 1506 / 12237": ("kismi", "2011", "Kanal/menfez ölçü serisi ve katalog verisi"),
    "TS EN 12237": ("kismi", "2003", "Kanal sızdırmazlık sınıfı atfı; sızıntı debisi ayrıca hesaplanmaz"),
    "SMACNA / DW/144": ("kismi", "2019", "Kanal basınç sınıfı, sac kalınlığı, sızdırmazlık tabloları"),
    "ISO 5801 / ISO 3744": ("referans", "2017", "Fan eğrisi ve ses gücü seviyesi atfı"),
    "DIN 1946-6": ("kismi", "2019", "Konut havalandırma kademeleri; nem koruma basitleştirilmiş"),
    "DIN 1946-4": ("referans", "2018", "Hastane havalandırma hijyen katalog verisi"),
    "TS EN 1886": ("referans", "2009", "Klima santrali mekanik sınıf atfı"),
    "VDI 6022": ("referans", "2018", "Hijyen denetim kontrol listesi metni"),
    "TS EN 13053": ("kismi", "2019", "Santral bileşen hız/debi sınırları"),
    "ISO 16890-1": ("kismi", "2016", "Filtre sınıfı eşlemesi (katalog verisi)"),
    "TS EN 806-1–5": ("uygulanir", "2012", "Tesisat debisi, basınç kaybı, malzeme ve montaj kuralları"),
    "DIN 1988-300": ("uygulanir", "2012", "Eşdeğer debi/yük birimi tablosu ve boru çapı seçimi"),
    "DIN 1986-100": ("kismi", "2016", "Yağmur suyu debisi ve kanal eğimi"),
    "TS EN 12056-1–5": ("uygulanir", "2000", "Atık su debisi, havalandırma ve iniş borusu hesabı"),
    "TS EN 1717": ("kapsam_disi", "2011", "Geri akış önleme sınıflandırması yok; rapor uyarı verir"),
    "TS EN 12845": ("kismi", "2020", "Yoğunluk/alan ve pompa seçimi; tam hidrolik dengeleme sınırlı"),
    "TS EN 12101-6": ("uygulanir", "2006", "Basınçlandırma debisi, kaçış kapısı kuvveti ve sızıntı"),
    "NFPA 13 / 14 / 20": ("referans", "2022", "Sprinkler/pompa karşılaştırma metni; hesap EN 12845 ile"),
    "TS EN 15004-1": ("referans", "2019", "Gazlı söndürme atfı; agent hesabı NFPA 2001/ISO 14520"),
    "TS EN 671-1": ("uygulanir", "2013", "Yangın dolabı debisi ve basınç kaybı"),
    "TS EN 54 serisi": ("referans", "2014", "Algılama/ihbar bileşen seçimi atfı"),
    "BYKHY": ("referans", "2021", "Yangından korunma yönetmeliği atfı"),
    "TS EN 12952 / 12953": ("kismi", "2014", "Kazan kapasitesi ve emniyet ventili; dayanım hesabı yok"),
    "TS EN 13480-3": ("kismi", "2017", "Boru et kalınlığı ve basınç sınıfı"),
    "ASME B31.1": ("kismi", "2020", "Buhar hattı et kalınlığı karşılaştırması"),
    "TS EN 13451-1": ("uygulanir", "2015", "Havuz sirkülasyon debisi, dönüş süresi ve güvenlik"),
    "DIN 19643-1": ("uygulanir", "2012", "Havuz suyu arıtma, pH/klor dengesi ve yük hesabı"),
    "TS EN 16713-1": ("referans", "2016", "Havuz filtrasyon sistemi atfı"),
    "TS EN 15288-1/-2": ("kismi", "2019", "Havuz işletme/güvenlik sınıfı kontrol listesi"),
    "WHO Guidelines": ("referans", "2021", "Havuz suyu kalite hedef değerleri"),
    "TS EN 14511-1": ("kismi", "2018", "Isı pompası/chiller anma koşulu COP karşılaştırması"),
    "TS EN 14825": ("referans", "2019", "Kısmi yük/sezon verimi atfı"),
    "TS EN 378-1": ("kapsam_disi", "2017", "Soğutucu güvenlik sınıfı ve mahal limiti hesabı yok"),
    "VDI 2078": ("referans", "2015", "Soğutma yükü yöntem karşılaştırması"),
    "TS EN 15193-1": ("referans", "2021", "Aydınlatma enerjisi referans metni"),
    "TS EN 12464-1": ("uygulanir", "2021", "Lümen yöntemi: oda endeksi, UF, korunmuş aydınlık düzeyi ve güç yoğunluğu"),
    "TS EN 15232-1": ("referans", "2017", "Otomasyon sınıfı atfı"),
    "BEP Yönetmeliği": ("kismi", "2022", "EKB hesap özeti; resmî belge değildir"),
    "ISO 128-1": ("referans", "2020", "Teknik resim çizim kuralları atfı"),
    "ISO 13567-1": ("referans", "2017", "Katman adlandırma atfı"),
    "ISO 10628-1": ("kismi", "2014", "Şema/metraj sınıflandırma eşlemesi"),
    "TS EN ISO 10628-1": ("kismi", "2014", "Şema/metraj sınıflandırma eşlemesi"),
    "ISO 32000-1": ("kismi", "2020", "PDF üretimi; PDF/A arşiv profili yok"),
    "ISO 19005-2": ("kapsam_disi", "2011", "PDF/A-2 arşiv doğrulaması yapılmaz"),
    "ISO 9001": ("referans", "2015", "Kalite yönetimi atfı"),
    "ISO 21500": ("referans", "2021", "Proje yönetimi atfı"),
    "ISO 21502": ("referans", "2020", "Proje yönetimi atfı"),
    "ISO 21508": ("referans", "2021", "Kazanılmış değer atfı"),
    "ISO/IEC 22989": ("referans", "2022", "Yapay zekâ kavramları atfı"),
    "ISO/IEC 23894": ("referans", "2023", "YZ risk yönetimi atfı"),
    "ISO/IEC 25059": ("referans", "2023", "YZ kalite modeli atfı"),
    "ISO/IEC 42001": ("referans", "2023", "YZ yönetim sistemi atfı"),
}


_TOKEN = re.compile(r"[a-z]+|[0-9]+(?:[./][0-9]+)*")


def _tokenlar(kod) -> list[str]:
    return _TOKEN.findall(str(kod or "").casefold())


# Uzun anahtarlar önce denenir; böylece "TS EN 12897 / TS EN 12566" gibi
# bileşik kodlar "TS EN 12897" ile çakışmaz.
_INDIS = sorted(((_tokenlar(k), k) for k in _KAYITLAR), key=lambda x: -len(x[0]))


def kayit_bul(kod):
    """Verilen standart kodunun katalog kaydını döndürür (yoksa ``None``)."""
    hedef = _tokenlar(kod)
    if not hedef:
        return None
    for anahtar_tokenlari, anahtar in _INDIS:
        if hedef[:len(anahtar_tokenlari)] == anahtar_tokenlari:
            durum, baski, kapsam = _KAYITLAR[anahtar]
            return dict(kod=anahtar, ad=anahtar, durum=durum,
                        durum_etiket=DURUM_ETIKETLERI[durum], baski=baski, kapsam=kapsam)
    return None


def standart_bilgi(kod, kapsam_yedek: str = ""):
    """Modül belgelerindeki bir standart satırını katalog bilgisiyle zenginleştirir."""
    kayit = kayit_bul(kod)
    if kayit:
        kayit["kapsam"] = kayit["kapsam"] or kapsam_yedek
        return kayit
    return dict(kod=str(kod or ""), ad=str(kod or ""), durum="belirsiz",
                durum_etiket=DURUM_ETIKETLERI["belirsiz"], baski="", kapsam=kapsam_yedek)


def katalog():
    """Tüm katalog kayıtlarını kod sırasıyla döndürür (doküman/arayüz için)."""
    return [standart_bilgi(k) for k in sorted(_KAYITLAR)]


def durum_sayaci(kodlar=()) -> dict:
    """Verilen kodlar için durum dağılımını sayar."""
    sayac = {d: 0 for d in DURUM_SIRASI}
    for kod in kodlar:
        bilgi = standart_bilgi(kod)
        sayac[bilgi["durum"]] = sayac.get(bilgi["durum"], 0) + 1
    return sayac


def motor_kunyesi(ek_bilgi: dict | None = None) -> dict:
    """Rapor künyesi: motor sürümü, sözleşme sürümü, standart baskıları, belge türü."""
    kunye = dict(
        motor="Harezmi MEK",
        motor_surumu=MOTOR_SURUMU,
        sozlesme_surumu=SOZLESME_SURUMU,
        uretim_zamani=datetime.now().strftime("%d.%m.%Y %H:%M"),
        standart_baskilari={k: v[1] for k, v in sorted(_KAYITLAR.items())},
        belge_turu=BELGE_TURU_UYARISI,
    )
    if ek_bilgi:
        kunye.update(ek_bilgi)
    return kunye


def kunye_satirlari(kodlar=()) -> list[tuple[str, str]]:
    """Rapor kapaklarında kullanılacak (etiket, değer) satırları."""
    secili = [standart_bilgi(k) for k in kodlar]
    secili = [s for s in secili if s["durum"] in ("uygulanir", "kismi")]
    ozet = "; ".join(f'{s["kod"]} ({s["baski"]})' for s in secili if s["baski"]) or "Belirtilmedi"
    return [
        ("Hesap motoru", f"Harezmi MEK motor v{MOTOR_SURUMU} (sözleşme {SOZLESME_SURUMU})"),
        ("Standart baskıları", ozet),
        ("Belge türü", BELGE_TURU_UYARISI),
    ]


def kapsam_disi_listesi() -> list[dict]:
    """Kapsam dışı yeteneklerin kopyası (çağıran taraf değiştirebilir)."""
    return [dict(m) for m in KAPSAM_DISI]

