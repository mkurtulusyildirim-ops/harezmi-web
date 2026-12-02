# Uygunluk Kaydı

**Motor:** Harezmi MEK v2.1.0 · hesap sözleşmesi v1.0  
**Belge türü:** Bu çıktı bir tasarım/hesap belgesidir; resmî BEP-TR enerji kimlik belgesi, onaylı proje veya yetkili kurum belgesi yerine geçmez.

Bu dosya **otomatik üretilir**; elle düzenlenmez. Kaynaklar: `backend/core/standart_katalogu.py` (standart kataloğu) ve `backend/app/module_docs_data.py` (modül yöntem/formül/standart metinleri). Yenilemek için `python backend/core/uygunluk_kaydi.py`; `tests/web/test_release_gate.py` dosyanın kaynakla aynı olduğunu ve listelenen her doğrulama testinin gerçekten çalıştığını denetler.

## 1. Durum tanımları

| Durum | Anlamı |
|---|---|
| Kodda uygulanır | Hesap adımları motorda kodlanmış; çıktı bu bağıntıya dayanır. |
| Kısmi uygulanır | Ana bağıntılar kodda; standardın bir bölümü basitleştirilmiş. |
| Yalnızca referans | Yalnızca yöntem seçimi, katalog verisi veya rapor metni için anılır. |
| Kapsam dışı | Bu sürümde hesaplanmaz; arayüzde ve raporda açıkça belirtilir. |

Katalogda bulunmayan bir kod `belirsiz` sayılır ve yayın kapısı testi başarısız olur; böylece modül belgelerine sessizce yeni bir standart iddiası eklenemez.

## 2. Standart kataloğu (97 kayıt)

Dağılım: kodda uygulanır 21 · kısmi uygulanır 30 · yalnızca referans 42 · kapsam dışı 4.

| Kod | Baskı | Durum | Kapsam |
|---|---|---|---|
| AHRI 550/590 | 2020 | Kısmi uygulanır | Chiller COP/EER anma koşulu karşılaştırması |
| ASHRAE 15 | 2019 | Yalnızca referans | Soğutucu şarj sınırı atfı; EN 378 sınıflandırması yok |
| ASHRAE 55 | 2020 | Kodda uygulanır | PMV/PPD ve hava hızı konfor denetimi (ISO 7730 bağıntıları) |
| ASHRAE 62.1-2019 | 2019 | Kodda uygulanır | Tablo 6-1 temiz hava debileri ve mahal bazlı toplama |
| ASHRAE 90.1 | 2022 | Yalnızca referans | Zarf/enerji referans değerleri karşılaştırma metni |
| ASHRAE Fundamentals | 2021 | Kodda uygulanır | RTS/CTS soğutma yükü, psikrometri, ADP/bypass/SHR |
| ASME B31.1 | 2020 | Kısmi uygulanır | Buhar hattı et kalınlığı karşılaştırması |
| BEP Yönetmeliği | 2022 | Kısmi uygulanır | EKB hesap özeti; resmî belge değildir |
| BYKHY | 2021 | Yalnızca referans | Yangından korunma yönetmeliği atfı |
| DIN 1946-4 | 2018 | Yalnızca referans | Hastane havalandırma hijyen katalog verisi |
| DIN 1946-6 | 2019 | Kısmi uygulanır | Konut havalandırma kademeleri; nem koruma basitleştirilmiş |
| DIN 19643-1 | 2012 | Kodda uygulanır | Havuz suyu arıtma, pH/klor dengesi ve yük hesabı |
| DIN 1986-100 | 2016 | Kısmi uygulanır | Yağmur suyu debisi ve kanal eğimi |
| DIN 1988-300 | 2012 | Kodda uygulanır | Eşdeğer debi/yük birimi tablosu ve boru çapı seçimi |
| ISO 10006 | 2017 | Yalnızca referans | Proje yönetimi atfı |
| ISO 10628-1 | 2014 | Kısmi uygulanır | Şema/metraj sınıflandırma eşlemesi |
| ISO 128-1 | 2020 | Yalnızca referans | Teknik resim çizim kuralları atfı |
| ISO 13567-1 | 2017 | Yalnızca referans | Katman adlandırma atfı |
| ISO 16739-1 (IFC 4.3) | 2018 | Kısmi uygulanır | IFC 4.3 sınırlı import/export |
| ISO 16890-1 | 2016 | Kısmi uygulanır | Filtre sınıfı eşlemesi (katalog verisi) |
| ISO 19005-2 | 2011 | Kapsam dışı | PDF/A-2 arşiv doğrulaması yapılmaz |
| ISO 19650-1 | 2019 | Yalnızca referans | BIM bilgi yönetimi atfı |
| ISO 19650-2 | 2019 | Yalnızca referans | BIM teslim süreci atfı |
| ISO 21500 | 2021 | Yalnızca referans | Proje yönetimi atfı |
| ISO 21502 | 2020 | Yalnızca referans | Proje yönetimi atfı |
| ISO 21508 | 2021 | Yalnızca referans | Kazanılmış değer atfı |
| ISO 32000-1 | 2020 | Kısmi uygulanır | PDF üretimi; PDF/A arşiv profili yok |
| ISO 5457 | 1999 | Yalnızca referans | Pafta formatı atfı; otomatik antet/pafta üretimi yok |
| ISO 5801 / ISO 3744 | 2017 | Yalnızca referans | Fan eğrisi ve ses gücü seviyesi atfı |
| ISO 9001 | 2015 | Yalnızca referans | Kalite yönetimi atfı |
| ISO/IEC 22989 | 2022 | Yalnızca referans | Yapay zekâ kavramları atfı |
| ISO/IEC 23894 | 2023 | Yalnızca referans | YZ risk yönetimi atfı |
| ISO/IEC 25059 | 2023 | Yalnızca referans | YZ kalite modeli atfı |
| ISO/IEC 42001 | 2023 | Yalnızca referans | YZ yönetim sistemi atfı |
| NFPA 13 / 14 / 20 | 2022 | Yalnızca referans | Sprinkler/pompa karşılaştırma metni; hesap EN 12845 ile |
| SMACNA / DW/144 | 2019 | Kısmi uygulanır | Kanal basınç sınıfı, sac kalınlığı, sızdırmazlık tabloları |
| TS 2164 | 1984 | Kodda uygulanır | Mahal ısı kaybı, iç/dış sıcaklık tabloları, radyatör seçimi |
| TS 825 | 2024 | Kodda uygulanır | Bölgesel U sınırları, yıllık ısıtma/soğutma enerjisi, Glaser nem denetimi |
| TS EN 12056-1–5 | 2000 | Kodda uygulanır | Atık su debisi, havalandırma ve iniş borusu hesabı |
| TS EN 12101-6 | 2006 | Kodda uygulanır | Basınçlandırma debisi, kaçış kapısı kuvveti ve sızıntı |
| TS EN 12237 | 2003 | Kısmi uygulanır | Kanal sızdırmazlık sınıfı atfı; sızıntı debisi ayrıca hesaplanmaz |
| TS EN 12464-1 | 2021 | Kodda uygulanır | Lümen yöntemi: oda endeksi, UF, korunmuş aydınlık düzeyi ve güç yoğunluğu |
| TS EN 1264 | 2015 | Kodda uygulanır | Yerden ısıtma yüzey sıcaklık sınırı ve ısı çıkışı |
| TS EN 12828 | 2014 | Kodda uygulanır | Genleşme deposu hacmi, ön basınç, emniyet ventili boyutu |
| TS EN 12831-1 | 2017 | Kısmi uygulanır | Φ_T/Φ_V/Φ_inf var; Φ_RH, bölgeleme ve ısıtma süresi basitleştirilmiş |
| TS EN 12845 | 2020 | Kısmi uygulanır | Yoğunluk/alan ve pompa seçimi; tam hidrolik dengeleme sınırlı |
| TS EN 12897 | 2016 | Yalnızca referans | Boyler hacmi ve ön ısıtma süresi bağlam metni |
| TS EN 12897 / TS EN 12566 | 2016 | Yalnızca referans | Boyler/atık su arıtma atıf metni |
| TS EN 12952 / 12953 | 2014 | Kısmi uygulanır | Kazan kapasitesi ve emniyet ventili; dayanım hesabı yok |
| TS EN 13053 | 2019 | Kısmi uygulanır | Santral bileşen hız/debi sınırları |
| TS EN 13384-1 | 2015 | Kodda uygulanır | Baca çekişi, basınç dengesi ve kesit kontrolü |
| TS EN 13451-1 | 2015 | Kodda uygulanır | Havuz sirkülasyon debisi, dönüş süresi ve güvenlik |
| TS EN 13480-3 | 2017 | Kısmi uygulanır | Boru et kalınlığı ve basınç sınıfı |
| TS EN 14394 / TS EN 303-5 | 2014 | Yalnızca referans | Kazan verim sınıfı atfı |
| TS EN 14511-1 | 2018 | Kısmi uygulanır | Isı pompası/chiller anma koşulu COP karşılaştırması |
| TS EN 14825 | 2019 | Yalnızca referans | Kısmi yük/sezon verimi atfı |
| TS EN 15004-1 | 2019 | Yalnızca referans | Gazlı söndürme atfı; agent hesabı NFPA 2001/ISO 14520 |
| TS EN 1505 / 1506 / 12237 | 2011 | Kısmi uygulanır | Kanal/menfez ölçü serisi ve katalog verisi |
| TS EN 15193-1 | 2021 | Yalnızca referans | Aydınlatma enerjisi referans metni |
| TS EN 15232-1 | 2017 | Yalnızca referans | Otomasyon sınıfı atfı |
| TS EN 15288-1/-2 | 2019 | Kısmi uygulanır | Havuz işletme/güvenlik sınıfı kontrol listesi |
| TS EN 15502 / TS EN 1775 | 2015 | Yalnızca referans | Kazan/gaz hattı atfı; gaz tesisatı hesabı yok |
| TS EN 16713-1 | 2016 | Yalnızca referans | Havuz filtrasyon sistemi atfı |
| TS EN 16798-1 | 2019 | Kısmi uygulanır | İç ortam kategori eşikleri; tam bina enerji hesabı yok |
| TS EN 16798-3 | 2017 | Yalnızca referans | Havalandırma sistemi sınıfı atfı |
| TS EN 1717 | 2011 | Kapsam dışı | Geri akış önleme sınıflandırması yok; rapor uyarı verir |
| TS EN 17412-1 | 2021 | Yalnızca referans | BIM bilgi seviyesi atfı |
| TS EN 1886 | 2009 | Yalnızca referans | Klima santrali mekanik sınıf atfı |
| TS EN 378-1 | 2017 | Kapsam dışı | Soğutucu güvenlik sınıfı ve mahal limiti hesabı yok |
| TS EN 442 | 2015 | Kısmi uygulanır | Radyatör ΔT düzeltmesi; norm ısı çıkışı kullanıcı kütüphanesinden |
| TS EN 54 serisi | 2014 | Yalnızca referans | Algılama/ihbar bileşen seçimi atfı |
| TS EN 671-1 | 2013 | Kodda uygulanır | Yangın dolabı debisi ve basınç kaybı |
| TS EN 806-1–5 | 2012 | Kodda uygulanır | Tesisat debisi, basınç kaybı, malzeme ve montaj kuralları |
| TS EN ISO 10006 | 2017 | Yalnızca referans | Proje yönetimi atfı |
| TS EN ISO 10077-1 | 2017 | Kısmi uygulanır | Pencere U değeri çerçeve/cam ağırlıklı hesap |
| TS EN ISO 10211 | 2017 | Kısmi uygulanır | ψ·L + χ·n ısı köprüsü eklemesi; 2B alan çözümü yok |
| TS EN ISO 10456 | 2011 | Kodda uygulanır | λ sıcaklık/nem düzeltme faktörleri |
| TS EN ISO 10628-1 | 2014 | Kısmi uygulanır | Şema/metraj sınıflandırma eşlemesi |
| TS EN ISO 12006-2 | 2015 | Kısmi uygulanır | Metraj sınıflandırma eşlemesi |
| TS EN ISO 12241 | 2022 | Kodda uygulanır | Yinelemeli yalıtım kalınlığı ve yüzey sıcaklığı |
| TS EN ISO 13370 | 2017 | Kısmi uygulanır | Toprak temaslı döşeme için eşdeğer U yaklaşımı |
| TS EN ISO 13788 | 2013 | Kodda uygulanır | Katman katman Glaser buhar difüzyonu ve yoğuşma denetimi |
| TS EN ISO 13789 | 2017 | Kısmi uygulanır | Toplam ısı transfer katsayısı; detaylı köprü kataloğu yok |
| TS EN ISO 13790 | 2008 | Kısmi uygulanır | 5R1C düğüm katsayıları ve saatlik çözüm; aylık yöntem kullanılmıyor |
| TS EN ISO 16739-1 | 2018 | Kısmi uygulanır | IFC 4.3 sınırlı import/export |
| TS EN ISO 17412-1 | 2021 | Yalnızca referans | BIM bilgi seviyesi atfı |
| TS EN ISO 19650-1 | 2019 | Yalnızca referans | BIM bilgi yönetimi atfı |
| TS EN ISO 19650-2 | 2019 | Yalnızca referans | BIM teslim süreci atfı |
| TS EN ISO 52000-1 | 2017 | Yalnızca referans | Enerji performansı çerçeve tanımları |
| TS EN ISO 52016-1 | 2017 | Kısmi uygulanır | 5R1C saatlik zarf modeli (tek bölge, sabit senaryo) |
| TS EN ISO 5457 | 2000 | Yalnızca referans | Pafta formatı atfı; otomatik antet/pafta üretimi yok |
| TS EN ISO 6946 | 2017 | Kodda uygulanır | Katmanlı yapı elemanı R ve U hesabı, yüzey dirençleri |
| TS EN ISO 7200 | 2004 | Kapsam dışı | Otomatik antet bloğu yok; PDF künyesi ayrı verilir |
| TS EN ISO 7730 | 2005 | Kodda uygulanır | PMV/PPD, DR ve kategori A/B/C sınırları; giysi yüzey sıcaklığı ikiye bölme ile |
| VDI 2078 | 2015 | Yalnızca referans | Soğutma yükü yöntem karşılaştırması |
| VDI 6022 | 2018 | Yalnızca referans | Hijyen denetim kontrol listesi metni |
| WHO Guidelines | 2021 | Yalnızca referans | Havuz suyu kalite hedef değerleri |

## 3. Sekme bazlı belge kapsamı

| Sekme | Ad | Modül | Formül | Standart | Standart durumu |
|---|---|---|---|---|---|
| 0 | Proje Künyesi | 0 | 4 | 4 | kodda uygulanır 1 · kısmi uygulanır 2 · yalnızca referans 1 |
| 1 | U Değeri / Isıl Performans | 0 | 6 | 6 | kodda uygulanır 4 · kısmi uygulanır 2 |
| 2 | Isı Kaybı | 1 | 5 | 5 | kodda uygulanır 1 · kısmi uygulanır 4 |
| 3 | Isı Kazancı | 2 | 5 | 5 | kodda uygulanır 2 · kısmi uygulanır 2 · yalnızca referans 1 |
| 4 | Havalandırma | 22 | 6 | 7 | kodda uygulanır 1 · kısmi uygulanır 5 · yalnızca referans 1 |
| 5 | Klima Santrali | 3 | 6 | 6 | kısmi uygulanır 2 · yalnızca referans 4 |
| 6 | Isıtma | 16 | 7 | 8 | kodda uygulanır 4 · kısmi uygulanır 2 · yalnızca referans 2 |
| 7 | Soğutma | 15 | 7 | 6 | kısmi uygulanır 2 · yalnızca referans 3 · kapsam dışı 1 |
| 8 | Havuz | 14 | 7 | 5 | kodda uygulanır 2 · kısmi uygulanır 1 · yalnızca referans 2 |
| 9 | Sıhhi Tesisat | 12 | 7 | 6 | kodda uygulanır 3 · kısmi uygulanır 1 · yalnızca referans 1 · kapsam dışı 1 |
| 10 | Yangın | 12 | 6 | 7 | kodda uygulanır 2 · kısmi uygulanır 1 · yalnızca referans 4 |
| 11 | Buhar | 5 | 6 | 5 | kodda uygulanır 1 · kısmi uygulanır 3 · yalnızca referans 1 |
| 12 | Raporlama | 0 | 4 | 5 | kodda uygulanır 1 · kısmi uygulanır 1 · yalnızca referans 1 · kapsam dışı 2 |
| 13 | Enerji Simülasyonu | 3 | 6 | 6 | kısmi uygulanır 2 · yalnızca referans 4 |
| 14 | PDF Denetimi | 0 | 4 | 4 | kısmi uygulanır 1 · yalnızca referans 1 · kapsam dışı 2 |
| 15 | DXF Denetimi | 0 | 4 | 4 | kısmi uygulanır 1 · yalnızca referans 3 |
| 16 | Hakediş & Keşif | 2 | 4 | 3 | kısmi uygulanır 1 · yalnızca referans 2 |
| 17 | Yapay Zeka Asistanı | 0 | 3 | 4 | yalnızca referans 4 |
| 18 | Proje Panosu | 0 | 3 | 4 | yalnızca referans 4 |
| 19 | BIM Model ve Hesap Bağlantısı | 0 | 4 | 4 | kısmi uygulanır 1 · yalnızca referans 3 |
| 20 | Aydınlatma | 1 | 6 | 3 | kodda uygulanır 1 · yalnızca referans 2 |

Her sekmede yöntem, formül, standart, kaynak, kullanım adımı ve hesap notu doludur; `module_docs.dogrula()` bunu denetler.

## 4. Hesap motorları ve doğrulama

| Motor | Modül / sekme | İlgili standartlar | Doğrulama testi | Doğrulama ölçütü |
|---|---|---|---|---|
| PMV/PPD konfor | konfor-pmv_ppd | TS EN ISO 7730, ASHRAE 55, TS EN 16798-1 | `tests.web.test_calculation_engines.KonforTestleri` | ISO 7730 Ek D referans örneği: 22 °C, 0,5 clo, 1,2 met, %60 RH → PMV ≈ -0,75 ± 0,03 · PPD %17 ± 0,5 |
| Aydınlatma (lümen yöntemi) | aydinlatma-lumen | TS EN 12464-1, TS EN 15193-1, TS EN 15232-1 | `tests.web.test_calculation_engines.AydinlatmaTestleri` | Φ_toplam = E·A/(KU·MF) bağıntısı, oda endeksi ve armatür sayısı analitik çözümle ± %3 |
| Paralel kanal dalı dengeleme | hava-paralel_dal | ISO 5801 / ISO 3744, TS EN 12237, SMACNA / DW/144 | `tests.web.test_calculation_engines.KanalAgiTestleri` | Sürtünme + yerel kayıp toplamı Δp = (λ·L/D + Σζ)·ρv²/2 ile ± %1; fan çalışma noktası eğri kesişimi |
| Saatlik enerji simülasyonu (5R1C) | enerji-saatlik_5r1c | TS EN ISO 52016-1, TS EN ISO 13790, TS EN ISO 52000-1 | `tests.web.test_calculation_engines.DinamikEnerjiTestleri` | Sabit 0 °C iklimde yıllık ısıtma enerjisi H_eş·ΔT·8760 ile ± %2; tek zaman adımı ilerlemesi ve 20 günlük ısınma turu |
| U değeri + TS 825 sınırı | sekme 1 | TS EN ISO 6946, TS 825, TS EN ISO 13788 | `tests.web.test_calculation_engines.Ts825UyumTestleri` | Limit, bölge + bileşen tipi (duvar/çatı/taban) tablosundan; rapor motoruyla aynı kaynak |

Motor kaynak dosyaları: `backend/app/calculations/konfor.py`, `backend/app/calculations/aydinlatma.py`, `backend/app/calculations/kanal_agi.py`, `backend/app/calculations/dinamik_enerji.py`, `backend/app/routers/sekme1.py`.

Motorun ilgili standartlarından en az biri katalogda *kodda uygulanır* ya da *kısmi uygulanır* durumunda olmak zorundadır; hiçbiri *kapsam dışı* veya *belirsiz* olamaz. Listelenen doğrulama testleri yayın kapısı testinde gerçekten çalıştırılır.

## 5. Kapsam dışı yetenekler

| Başlık | Gerekçe |
|---|---|
| Hesaplamalı akışkanlar dinamiği (CFD) | Hava dağılımı/konfor alanı analizi için CFD çözücü yok; kanal ve mahal debileri standart bağıntılarla boyutlandırılır. |
| BIM modelleme ve CAD çizim editörü | IFC import/export ve DXF okuma var; duvar/tesisat modeli yazılım içinde çizilmez, Revit/CAD ile çalışılır. |
| Resmî BEP-TR enerji kimlik belgesi | EKB çıktısı hesaplama özetidir; resmî belge yetkili kurum tarafından düzenlenir. |
| Üretici sertifikalı ürün kataloğu ve resmî rayiç veritabanı | Fiyatlar ve seçim tabloları kullanıcı kütüphanesinden gelir; resmî birim fiyat/rayiç servisi entegre değildir. |
| Oda akustiği ve titreşim tasarımı (EN 12354 serisi) | Akustik yayılım hesabı bu sürümde yok; kanal hızı ve ünite ses gücü seviyeleri raporlanır. |
| Tam doğrulanmış dinamik simülasyon (EnergyPlus/Modelica) | 5R1C saatlik zarf modeli var; EnergyPlus eş simülasyonu ve ASHRAE 140 tam doğrulama seti yol haritasındadır. |

## 6. Doğrulama komutları

Depo kökünden:

```
python -m unittest discover -s tests\web -p "test_*.py"
```

Yayın kapısı (bu belge + standart sınıflandırması + motor testleri):

```
python -m unittest tests.web.test_release_gate -v
```
