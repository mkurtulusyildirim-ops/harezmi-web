"""Modül "Hakkında" içerikleri.

İçerik üç katmanda tutulur:
* ``AILELER``  : sekme/hesap ailesi düzeyinde yöntem, formüller, standartlar, kaynaklar.
* ``MODUL_EK`` : tek modüle özel formüller, notlar ve ek standartlar.
* ``ARACLAR``  : hesap modülü olmayan sekmeler (proje künyesi, raporlama, denetim ...).

Metinler mühendislik eğitimi amacı taşır; her formülün değişkenleri ve bir örnek
değeri verilir. Standart numaraları ve yayın yılları yürürlükteki basımlara göre
yazılmıştır; proje tesliminde ilgili standardın güncel basımı esas alınmalıdır.
"""

AILELER = {
1: {
    'baslik': 'Isıl performans ve U değeri',
    'yontem': ('Bir yapı bileşeninin ısı geçirgenliği (U değeri), kesitteki tüm dirençlerin '
               'toplamının tersidir. TS 825, iklim bölgelerine göre izin verilen en büyük U '
               'değerlerini tanımlar; ısı köprüleri TS EN ISO 10211 ile hesaplanan psi ve ki '
               'katsayılarıyla U değerine eklenir. Yoğuşma riski TS EN ISO 13788 (Glaser) '
               'yöntemiyle, katman ara yüzeylerinde doyma basıncı ile kısmi buhar basıncının '
               'karşılaştırılmasıyla denetlenir.'),
    'formuller': [
        {'ad': 'Bileşen ısıl direnci', 'ifade': "R_T = R_si + Σ (d_i / λ_i) + R_se",
         'aciklama': ('d katman kalınlığı (m), λ tasarım ısı iletkenliği (W/mK). İç yüzey '
                      'direnci R_si = 0,13 m²K/W, dış yüzey R_se = 0,04 m²K/W alınır.'),
         'ornek': 'R_T = 0,13 + (0,03/0,13) + (0,015/0,04) + (0,135/0,04) + 0,04 = 4,295 m²K/W'},
        {'ad': 'Isı geçirgenlik katsayısı', 'ifade': 'U = 1 / R_T   (W/m²K)',
         'aciklama': 'Isı köprüsü düzeltmesi yapılacaksa U = U_0 + ΔU kullanılır.',
         'ornek': 'U = 1 / 4,295 = 0,2328 W/m²K → TS 825 sınırının altında'},
        {'ad': 'Isı köprüsü düzeltmesi', 'ifade': 'ΔU = (Σ ψ_j · l_j + Σ χ_k) / A',
         'aciklama': ('ψ lineer ısı köprüsü geçirgenliği (W/mK), l uzunluk (m), χ noktasal '
                      'geçirgenlik (W/K). Basitleştirilmiş hesapta %5–10 zammı kullanılabilir.'),
         'ornek': 'ΔU = (0,05 · 12 + 0,03 · 4) / 18 = 0,040 W/m²K'},
        {'ad': 'Doymuş buhar basıncı (Magnus)', 'ifade': 'p_sat(T) = 610,5 · exp(17,269·T / (237,3 + T))  [Pa]',
         'aciklama': 'T ≥ 0 °C için geçerlidir; T < 0 °C için buz üzeri bağıntı kullanılır.',
         'ornek': 'p_sat(20 °C) = 2337 Pa · p_sat(-3 °C) = 490 Pa'},
        {'ad': 'Kısmi buhar basıncı', 'ifade': 'p = φ · p_sat   ve   Z = μ · d',
         'aciklama': ('φ bağıl nem (0–1), Z difüzyon direnci (m). Ara yüzeyde p değeri Z ile '
                      'doğrusal enterpolasyonla bulunur; p > p_sat ise yoğuşma vardır.'),
         'ornek': 'p_i = 0,50 · 2337 = 1169 Pa (iç), p_d = 0,80 · 490 = 392 Pa (dış)'},
        {'ad': 'Yoğuşan su miktarı', 'ifade': 'g_c = (p - p_sat) / (Z · r_v / T)   [kg/m²s]',
         'aciklama': ('Yoğuşma düzlemi ile buharlaşma düzlemi arasındaki basınç farkından '
                      'bulunur; kış boyunca toplam yoğuşma, yazın buharlaşabilecek miktardan '
                      'küçük olmalıdır (TS EN ISO 13788).'),
         'ornek': 'g_c = 0,012 kg/m² → kışın 4,3 kg/m² birikir, yazın buharlaşabilir'},
    ],
    'standartlar': [
        {'kod': 'TS 825', 'ad': 'Binalarda ısı yalıtım kuralları', 'kapsam': 'İklim bölgelerine göre U sınırları, ısı kaybı esasları'},
        {'kod': 'TS EN ISO 6946', 'ad': 'Yapı bileşenleri - ısıl direnç ve ısı geçirgenliği', 'kapsam': 'R_T ve U hesabı, yüzey dirençleri'},
        {'kod': 'TS EN ISO 10211', 'ad': 'Isıl köprüler - ısı akışları ve yüzey sıcaklıkları', 'kapsam': 'ψ ve χ katsayıları'},
        {'kod': 'TS EN ISO 13788', 'ad': 'İç yüzey sıcaklığı ve yoğuşma riski', 'kapsam': 'Glaser yöntemi, kritik yüzey nemi'},
        {'kod': 'TS EN ISO 13789', 'ad': 'İletim ve havalandırma ısı transfer katsayıları', 'kapsam': 'Bina düzeyinde H_T, H_V'},
        {'kod': 'TS EN ISO 10456', 'ad': 'Isıl özellikler ve tasarım değerleri', 'kapsam': 'λ tasarım değerine dönüşüm'},
    ],
    'kaynaklar': [
        {'baslik': 'Vereinfachte Berechnung der Dampfdiffusion durch geschichtete Wände bei Ausscheidung von Wasser und Eis',
         'yayin': 'Kältetechnik 10 (11/12)', 'yil': '1958', 'yazar': 'H. Glaser'},
        {'baslik': 'Thermal bridges in building construction - calculation of heat flows and surface temperatures',
         'yayin': 'ISO 10211:2017', 'yil': '2017', 'yazar': 'ISO/TC 163'},
        {'baslik': 'Heat, air and moisture control in building envelopes',
         'yayin': 'ASHRAE Handbook - Fundamentals, Chapter 25', 'yil': '2021', 'yazar': 'ASHRAE'},
        {'baslik': 'Türkiye iklim bölgelerine göre yalıtım kalınlığı optimizasyonu',
         'yayin': 'Tesisat Mühendisliği Dergisi (MMO)', 'yil': '2019', 'yazar': 'MMO yayını'},
    ],
    'kullanim': [
        'Bileşen tipini seçin (dış duvar, çatı, döşeme ...); R_si ve R_se otomatik gelir.',
        'Katmanları kalınlıklarıyla girin; malzeme listesinden seçtiğinizde λ değeri gelir.',
        'Isı köprüsü ψ, χ, uzunluk ve adet bilgilerini girerek zammı hesaplayın.',
        'Şehir seçimi TS 825 iklim bölgesini ve dış tasarım sıcaklığını belirler.',
        'Sonucu kayıtlı elemanlara ekleyerek diğer modüllerde U değeri olarak kullanın.',
    ],
    'ipuclari': [
        'Katman sırası içten dışa doğru olmalıdır; sıra değişirse Glaser eğrisi de değişir.',
        'Buhar kesiciyi sıcak tarafta tutmak yoğuşma riskini azaltır.',
        'U değeri sınırın çok altındaysa kalınlık optimizasyonu ile maliyet düşürülebilir.',
    ],
    'notlar': [
        'U değeri, katmanların beyan edilen ısıl iletkenliği (λ) ile hesaplanır; yaşlanma, nem ve derz düzeltmesi otomatik uygulanmaz.',
        'Yüzeysel ısı taşınım dirençleri TS EN ISO 6946 değerlerinden alınır (iç ortam 0,13–0,17 · dış ortam 0,04 m²K/W).',
        'Noktasal ve çizgisel ısı köprüleri U değerine eklenmez; TS 825 denetiminde ayrıca değerlendirilir.',
        'Tanımlı U sınırı, şehrin TS 825 iklim bölgesine ve seçilen bileşen tipine (duvar / çatı / taban) göre aynı referans tablosundan alınır; örneğin İstanbul 2. bölgede duvar 0,60 · çatı 0,40 · taban 0,50 W/m²K.',
    ],
},
2: {
    'baslik': 'Bina ısı kaybı',
    'yontem': ('Isı kaybı, iletim ve havalandırma bileşenlerinin toplamıdır (TS EN 12831-1). '
               'İletim kaybı her mahal için U·A·ΔT çarpımıyla, havalandırma kaybı ise infiltrasyon '
               'veya hijyenik minimum debinin ısıtılmasıyla bulunur. Mahal sıcaklığı ile komşu '
               'mahal sıcaklığı arasındaki fark, iç bölme ve tavan/döşeme kayıplarında düzeltme '
               'katsayısı olarak kullanılır. Sonuç, ısıtıcı seçimi ve kazan kapasitesinin temelidir.'),
    'formuller': [
        {'ad': 'Toplam ısı kaybı', 'ifade': 'Φ = Φ_T + Φ_V   [W]',
         'aciklama': 'Φ_T iletim, Φ_V havalandırma kaybı. Yönlere göre ayrı hesap yapılabilir.',
         'ornek': 'Φ = 1.450 + 320 = 1.770 W'},
        {'ad': 'İletim kaybı', 'ifade': 'Φ_T = Σ [ U_i · A_i · (θ_int - θ_e) · f_k ]',
         'aciklama': ('f_k sıcaklık düzeltme katsayısıdır; dış duvar için 1,0, komşu mahal '
                      'için (θ_int - θ_komşu)/(θ_int - θ_e).'),
         'ornek': '0,35 · 18 · (20 - (-3)) = 144,9 W (duvar başına)'},
        {'ad': 'Havalandırma kaybı', 'ifade': 'Φ_V = ρ · c_p · V̇ · (θ_int - θ_e)',
         'aciklama': 'ρ·c_p ≈ 1,2 · 1005 ≈ 1206 J/m³K. V̇ infiltrasyon veya minimum debidir.',
         'ornek': '1206 · 0,03 · 23 = 832 W (30 m³/h sızıntı)'},
        {'ad': 'Minimum hijyenik debi', 'ifade': 'V̇_min = n_min · V_mahal',
         'aciklama': 'Konutlarda n_min = 0,5 h⁻¹ (TS EN 12831-1 Ek A).',
         'ornek': 'V = 54 m³ → V̇_min = 27 m³/h'},
        {'ad': 'Zemine oturan döşeme', 'ifade': "U_equiv = f(B', d_t, λ_zemin)   (TS EN ISO 13370)",
         'aciklama': ('Toprak sıcaklığı ve döşeme boyutu dikkate alınır; kışın dış hava yerine '
                      'toprak sıcaklığı kullanılır.'),
         'ornek': "B' = 4 m, U_equiv ≈ 0,42 W/m²K"},
    ],
    'standartlar': [
        {'kod': 'TS EN 12831-1', 'ad': 'Isıtma sistemleri - tasarım ısı yükünün hesaplanması', 'kapsam': 'Φ_T, Φ_V, mahal ve bina yükü'},
        {'kod': 'TS 825', 'ad': 'Binalarda ısı yalıtım kuralları', 'kapsam': 'Ülke iklim verileri, U sınırları'},
        {'kod': 'TS EN ISO 13789', 'ad': 'İletim ve havalandırma ısı transfer katsayıları', 'kapsam': 'H_T, H_V'},
        {'kod': 'TS EN ISO 13370', 'ad': 'Zeminle ısı transferi', 'kapsam': 'Zemine oturan döşemeler'},
        {'kod': 'TS EN ISO 10077-1', 'ad': 'Pencere ve kapı ısıl performansı', 'kapsam': 'Çerçeve ve cam U değerleri'},
    ],
    'kaynaklar': [
        {'baslik': 'Nonresidential cooling and heating load calculations',
         'yayin': 'ASHRAE Handbook - Fundamentals, Chapter 18', 'yil': '2021', 'yazar': 'ASHRAE'},
        {'baslik': 'Design heat load - theory and calculation method',
         'yayin': 'EN 12831-1:2017, Annex A-B', 'yil': '2017', 'yazar': 'CEN/TC 228'},
        {'baslik': 'Binalarda ısı kaybı hesabında iç sıcaklık ve kullanım senaryoları',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2020', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Mahal adı, alan ve yükseklik bilgilerini girin.',
        'Yapı elemanlarını (duvar, pencere, döşeme) liste olarak ekleyin; U değerlerini kütüphaneden seçebilirsiniz.',
        'İç sıcaklık, dış sıcaklık ve havalandırma debisini kontrol edin.',
        'Hesapla düğmesi mahal yükünü ve adım adım ara işlemleri üretir.',
        'Sonuç projedeki mahal listesine yazılır ve ısıtma modüllerine aktarılabilir.',
    ],
    'ipuclari': [
        'Mahal sınırları ısıtılmayan hacimlere komşuysa komşu sıcaklığı mutlaka girin.',
        'Tüm mahalleri tek seferde hesaplamak için "Tüm mahalleri hesapla" düğmesini kullanın.',
        'Havalandırma debisi ısı geri kazanım verimi ile birlikte kaybı doğrudan azaltır.',
    ],
    'notlar': [
        'Dış sıcaklık TS EN 12831-1 kış dış tasarım sıcaklığıdır; ara değerler için enterpolasyon yapılmaz.',
        'Isı köprüsü katkısı ΔU_tb ile toplanır; köprü uzunluğu girilmediyse yalnızca düzlemsel kayıplar hesaplanır.',
        'Enfiltrasyon debisi doğrama sızdırmazlık sınıfına göre tahmin edilir; ölçüm varsa (blower door) elle girilmelidir.',
    ],
},
3: {
    'baslik': 'Soğutma yükü (ısı kazancı)',
    'yontem': ('Soğutma yükü, mahalle giren ısı kazançlarının zaman gecikmesi ve yapı kütlesi '
               'etkisiyle dönüştürülmüş halidir. Anlık kazanç ile soğutma yükü aynı şey değildir: '
               'güneş kazancı camdan geçer, yapı kütlesinde depolanır ve saatler sonra yüke dönüşür. '
               'Radyant zaman serisi (RTS) yöntemi bu gecikmeyi 24 saatlik katsayılarla modeller. '
               'Hesap; iletim, güneş, kişi, aydınlatma, cihaz ve havalandırma bileşenlerini saatlik '
               'olarak toplar ve pik yükü verir.'),
    'formuller': [
        {'ad': 'İletim kazancı (sol-hava)', 'ifade': 'Q_c = U · A · (T_sol - T_i)',
         'aciklama': 'T_sol = T_o + α·I/h_o - ε·ΔR/h_o ile güneş etkisi dış sıcaklığa eklenir.',
         'ornek': '0,35 · 18 · (38 - 24) = 88 W'},
        {'ad': 'Güneş kazancı', 'ifade': 'Q_s = Σ (A_gl · SHGC · I_θ · F_sh)',
         'aciklama': ('SHGC cam güneş ısı kazanç katsayısı, I_θ yüzeye gelen ışınım (W/m²), '
                      'F_sh gölgeleme faktörüdür.'),
         'ornek': '6 m² · 0,45 · 520 · 0,8 = 1.123 W'},
        {'ad': 'Kişi ve ekipman kazancı', 'ifade': 'Q_p = n · (q_duyulur + q_gizli) ;  Q_e = Σ P_e · F_k',
         'aciklama': 'Duyulur/gizli yükler ASHRAE Handbook Fundamentals Tablo 1 değerlerinden alınır.',
         'ornek': '8 kişi · (75 + 55) = 1.040 W'},
        {'ad': 'Radyant zaman serisi', 'ifade': 'Q_θ = Σ (q_{θ-t} · r_t),  t = 0…23',
         'aciklama': 'r_t radyant zaman serisi katsayıları, yapı ağırlığına göre seçilir.',
         'ornek': 'Pik yük 14:00 yerine 16:00 sularında oluşur (kütle gecikmesi)'},
        {'ad': 'Havalandırma yükü', 'ifade': 'Q_v = ρ · c_p · V̇ · (T_o - T_i) · (1 - η)',
         'aciklama': 'η ısı geri kazanım verimidir; yazın baypas (free cooling) ayrıca değerlendirilir.',
         'ornek': '1206 · 0,15 · 10 · (1 - 0,6) = 724 W'},
    ],
    'standartlar': [
        {'kod': 'ASHRAE Fundamentals', 'ad': 'Nonresidential cooling and heating load calculations (Böl. 18)', 'kapsam': 'RTS yöntemi, kazanç tabloları'},
        {'kod': 'TS EN ISO 52016-1', 'ad': 'Binaların enerji performansı - ısıtma/soğutma ihtiyacı', 'kapsam': 'Saatlik bina enerji dengesi'},
        {'kod': 'VDI 2078', 'ad': 'Isıl yük hesabı', 'kapsam': 'Alman ekolü soğutma yükü'},
        {'kod': 'ASHRAE 55', 'ad': 'Termal konfor koşulları', 'kapsam': 'Tasarım iç sıcaklığı ve hava hızı'},
        {'kod': 'TS EN 16798-1', 'ad': 'İç ortam girdi parametreleri', 'kapsam': 'Konfor sınıfları, tasarım sıcaklıkları'},
    ],
    'kaynaklar': [
        {'baslik': 'The radiant time series cooling load calculation procedure',
         'yayin': 'ASHRAE Transactions 103(2)', 'yil': '1997', 'yazar': 'J.D. Spitler, D.E. Fisher, C.O. Pedersen'},
        {'baslik': 'Cooling and heating load calculation principles',
         'yayin': 'ASHRAE', 'yil': '1998', 'yazar': 'Pedersen, Fisher, Spitler, Liesen'},
        {'baslik': 'Binalarda soğutma yükü hesabında cam ve gölgeleme etkileri',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2021', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Mahal adı, alan ve hacmini girin; iç tasarım sıcaklığını seçin.',
        'Yapı elemanlarını ve cam alanlarını ekleyin; SHGC ve yön bilgisi güneş kazancını belirler.',
        'Kişi sayısı, cihaz ve aydınlatma güçlerini girin.',
        'Taze hava debisi ve geri kazanım verimini yazın.',
        'Hesapla sonrası saatlik yük grafiğinden pik saati okuyun ve cihaz seçiminde kullanın.',
    ],
    'ipuclari': [
        'Batı cephesi camları akşam saatlerinde pik yük üretir; gölgeleme katsayısı kritik önemdedir.',
        'Gizli yük oranı yüksekse (kalabalık mahal) cihaz seçiminde SHR dikkate alınmalıdır.',
        'Pik yük tarih/saat bilgisi, VRF ve chiller kapasite düzeltmesinde kullanılır.',
    ],
    'notlar': [
        'Güneş kazancı yön ve ay bazlı ışınım tablolarıyla hesaplanır; gölgeleme faktörü cam/çerçeve tipine bağlıdır.',
        'İç kazançlar kişi, aydınlatma ve ekipman yoğunluğu varsayımlarına dayanır; kullanım senaryosu değişirse sonuç değişir.',
        'Opak yüzeylerde kütle etkisi (zaman gecikmesi) ihmal edilmez; hafif yapılarda pik saat kayması büyür.',
    ],
},
4: {
    'baslik': 'Havalandırma ve kanal sistemleri',
    'yontem': ('Havalandırma hesabı üç eksende yürür: (1) hijyenik taze hava debisi, (2) kanal '
               'boyutlandırma ve basınç kaybı, (3) fan seçimi ve akustik. Taze hava debisi '
               'ASHRAE 62.1 kişi ve alan bazlı yöntemiyle veya konutlarda DIN 1946-6 hava '
               'değişim oranıyla bulunur. Kanallarda sürtünme kaybı Darcy-Weisbach, yerel '
               'kayıplar ζ katsayılarıyla hesaplanır; eşdeğer çap yuvarlak/dikdörtgen dönüşümü '
               'için kullanılır. Fan mil gücü debi × toplam basınç / verim ilişkisinden, akustik '
               'değerler ISO 5801 ve ISO 3744 ölçüm esaslarına göre değerlendirilir.'),
    'formuller': [
        {'ad': 'ASHRAE 62.1 taze hava', 'ifade': 'V_bz = R_p · P_z + R_a · A_z   ;   V_oz = V_bz / E_z',
         'aciklama': ('R_p kişi başı debi (L/s·kişi), R_a alan başı debi (L/s·m²), E_z bölge '
                      'havalandırma verimidir (ASHRAE 62.1-2019 Tablo 6-1 ve 6-2).'),
         'ornek': 'Ofis: 5 L/s·kişi · 8 + 0,3 L/s·m² · 60 = 58 L/s'},
        {'ad': 'Hava değişim sayısı', 'ifade': 'n = V̇ / V_mahal   [h⁻¹]',
         'aciklama': 'Konutlarda DIN 1946-6, otoparkta CO seyreltme esası kullanılır.',
         'ornek': 'V̇ = 180 m³/h, V = 54 m³ → n = 3,3 h⁻¹'},
        {'ad': 'Sürtünme kaybı', 'ifade': 'Δp_s = f · (L / D) · (ρ · v² / 2)',
         'aciklama': ('f Darcy sürtünme katsayısı; Colebrook-White veya Swamee-Jain bağıntısıyla '
                      'Reynolds sayısına ve bağıl pürüzlülüğe (ε/D) göre bulunur.'),
         'ornek': 'f = 0,021 · (12/0,3) · (1,2 · 6²/2) = 18,1 Pa'},
        {'ad': 'Yerel kayıplar', 'ifade': 'Δp_z = Σ ζ · (ρ · v² / 2)',
         'aciklama': 'Dirsek, ayrılma, menfez ve damper kayıpları ζ katsayılarıyla toplanır.',
         'ornek': 'Σζ = 2,4 → 2,4 · 21,6 = 51,8 Pa'},
        {'ad': 'Eşdeğer çap', 'ifade': "D_eq = 1,30 · (a · b)^0,625 / (a + b)^0,25",
         'aciklama': 'Dikdörtgen kesitin yuvarlak kanala eşdeğer çapı (m). Sürtünme için eşdeğer çap, debi için hidrolik çap kullanılır.',
         'ornek': 'a = 0,6 m, b = 0,4 m → D_eq ≈ 0,55 m'},
        {'ad': 'Fan gücü', 'ifade': 'P_mil = V̇ · Δp_t / η_t   ;   P_el = P_mil / (η_kayış · η_motor)',
         'aciklama': 'V̇ (m³/s), Δp_t toplam basınç (Pa), η_t fan toplam verimidir.',
         'ornek': '0,5 m³/s · 450 Pa / 0,68 = 331 W → motor 0,55 kW'},
    ],
    'standartlar': [
        {'kod': 'ASHRAE 62.1-2019', 'ad': 'Ventilation for acceptable indoor air quality', 'kapsam': 'Taze hava debisi, E_z tabloları'},
        {'kod': 'TS EN 16798-1', 'ad': 'Binalarda havalandırma - iç ortam girdileri', 'kapsam': 'Kategori ve tasarım debileri'},
        {'kod': 'DIN 1946-6', 'ad': 'Konutlarda havalandırma', 'kapsam': 'Hava değişim oranları, cihaz seçimi'},
        {'kod': 'SMACNA / DW/144', 'ad': 'Kanal yapım ve montaj standartları', 'kapsam': 'Kanal sınıfı, sac kalınlığı, sızdırmazlık'},
        {'kod': 'TS EN 1505 / 1506 / 12237', 'ad': 'Metal kanallar ve sızdırmazlık', 'kapsam': 'Ölçü, dayanım, sızdırmazlık sınıfı'},
        {'kod': 'ISO 5801 / ISO 3744', 'ad': 'Fan performansı ve akustik ölçüm', 'kapsam': 'Fan eğrisi, LwA ölçümü'},
        {'kod': 'ISO 16890-1', 'ad': 'Hava filtreleri sınıflandırması', 'kapsam': 'ePM1/ePM2.5/ePM10 verimleri'},
    ],
    'kaynaklar': [
        {'baslik': 'Turbulent flow in pipes, with particular reference to the transition region between the smooth and rough pipe laws',
         'yayin': 'Journal of the Institution of Civil Engineers 11(4)', 'yil': '1939', 'yazar': 'C.F. Colebrook'},
        {'baslik': 'ASHRAE 62.1 User’s Manual', 'yayin': 'ASHRAE', 'yil': '2019', 'yazar': 'ASHRAE'},
        {'baslik': 'Duct design - friction chart and equal friction method',
         'yayin': 'ASHRAE Handbook - Fundamentals, Chapter 21', 'yil': '2021', 'yazar': 'ASHRAE'},
        {'baslik': 'Kanal sistemlerinde basınç kaybı ve fan enerjisi optimizasyonu',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2018', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Önce mahal veya sistem debisini belirleyin (ASHRAE 62.1, ACH veya CO seyreltme).',
        'Kanal segmentlerini uzunluk, debi ve kesit bilgisiyle girin; boyutlandırma önerisi alın.',
        'Sürtünme ve yerel kayıpları toplayarak en elverişsiz hat basıncını bulun.',
        'Fan seçiminde debi–basınç eğrisi ve verim tepesini birlikte değerlendirin.',
        'Akustik modülüyle NC hedefini kontrol edin, gerekiyorsa susturucu uzunluğu hesaplayın.',
    ],
    'ipuclari': [
        'Kanal hızı konutlarda 3–5 m/s, ana kanallarda 6–8 m/s aralığında tutulursa hem ses hem kayıp dengelenir.',
        'Dikdörtgen kanalda aynı kesit alanı için en-küçük kenar 1:3 oranını aşmamalıdır.',
        'VAV veya debi kontrollü sistemde fan basıncı sabit tutulmamalı, en elverişsiz hat üzerinden ölçülmelidir.',
    ],
    'notlar': [
        'Kanal basınç kaybı Darcy-Weisbach ve yerel kayıp katsayılarıyla toplanır; galvaniz kanal pürüzlülüğü 0,15 mm alınır.',
        'Menfez/difüzör kayıpları proje kataloğundan gelir; katalog boşsa varsayılan üretici verisi kullanılır.',
        'Fan ve motor verimi SFP hesabında sabit kabul edilir; frekans konvertörü kaybı ayrıca eklenmez.',
    ],
},
5: {
    'baslik': 'Klima santrali (AHU)',
    'yontem': ('Klima santrali hesabı, hava debisi ile psikrometrik durum noktaları arasındaki '
               'enerji dengesidir. Soğutucu batarya yükü havanın entalpi farkından, ısıtıcı '
               'batarya yükü kuru termometre farkından bulunur. Batarya çıkışına yaklaşım '
               '(bypass faktörü) ve fan ısı kazancı, tasarım durum noktasını kaydırır. Hücre '
               'sırası (filtre → ısıtıcı/soğutucu → nemlendirici → fan) basınç kaybı ve hijyen '
               'açısından standartlarla sınırlandırılır; TS EN 1886 mekanik performansı, '
               'TS EN 13053 ise anma değerlerini tanımlar.'),
    'formuller': [
        {'ad': 'Soğutucu batarya yükü', 'ifade': 'Q_soğ = V̇ · ρ · (h_giriş - h_çıkış)',
         'aciklama': 'Toplam yük (duyulur + gizli); entalpi psikrometrik diyagramdan okunur.',
         'ornek': '1,5 m³/s · 1,2 · (58 - 38) kJ/kg = 36 kW'},
        {'ad': 'Isıtıcı batarya yükü', 'ifade': 'Q_ısı = V̇ · ρ · c_p · (t_çıkış - t_giriş)',
         'aciklama': 'c_p ≈ 1,005 kJ/kgK; kızgın buhar veya sıcak su kullanan bataryalarda ortam sıcaklığı farkı da eklenir.',
         'ornek': '1,5 · 1,2 · 1,005 · (32 - 12) = 36,2 kW'},
        {'ad': 'Duyulur ısı oranı', 'ifade': 'SHR = Q_duyulur / (Q_duyulur + Q_gizli)',
         'aciklama': 'Cihaz seçiminde ADB ve batarya sıra sayısı SHR ile uyumlu olmalıdır.',
         'ornek': 'SHR = 0,78 → 6 sıralı batarya yeterli'},
        {'ad': 'Baypas faktörü', 'ifade': 'BF = (t_çıkış - t_ADB) / (t_giriş - t_ADB)',
         'aciklama': 'ADB aparat çiy noktası; BF batarya yüzey alanı ve hava hızıyla azalır.',
         'ornek': 'BF = 0,15 → çıkış 13,2 °C'},
        {'ad': 'Fan ısı kazancı', 'ifade': 'Δt_fan = P_fan / (V̇ · ρ · c_p)',
         'aciklama': 'Fanın mil gücü hava akımına ısı olarak eklenir; besleme sıcaklığı buna göre düzeltilir.',
         'ornek': 'Δt = 4,5 kW / (1,5 · 1,2 · 1,005) = 2,5 K'},
        {'ad': 'Hücre kesit hızı', 'ifade': 'v = V̇ / A_hücre',
         'aciklama': 'Filtre hücresinde 2,0–2,8 m/s, soğutucu bataryada 2,0–2,8 m/s, damla tutucuda ≤ 3 m/s önerilir.',
         'ornek': 'v = 1,5 / 0,75 = 2,0 m/s'},
    ],
    'standartlar': [
        {'kod': 'TS EN 13053', 'ad': 'Klima santralleri - anma değerleri ve performans', 'kapsam': 'Hava debisi, basınç, güç sınıfları'},
        {'kod': 'TS EN 1886', 'ad': 'Klima santralleri - mekanik performans', 'kapsam': 'Gövde dayanımı, sızdırmazlık, ısıl köprü sınıfı'},
        {'kod': 'TS EN 16798-3', 'ad': 'Ticari binalarda havalandırma ve iklimlendirme', 'kapsam': 'Sistem sınıflandırması'},
        {'kod': 'ISO 16890-1', 'ad': 'Hava filtreleri', 'kapsam': 'Filtre sınıfı ve basınç kaybı'},
        {'kod': 'VDI 6022', 'ad': 'Hijyenik klima santrali tasarımı', 'kapsam': 'Temizlik, drenaj, erişim'},
        {'kod': 'DIN 1946-4', 'ad': 'Hastane ve bakım alanları havalandırması', 'kapsam': 'Hasta odası ve ameliyathane sınıfları'},
    ],
    'kaynaklar': [
        {'baslik': 'Air-handling units', 'yayin': 'ASHRAE Handbook - HVAC Systems and Equipment (2020)',
         'yil': '2020', 'yazar': 'ASHRAE'},
        {'baslik': 'Air handling units - rating and performance for units, components and sections',
         'yayin': 'EN 13053:2019', 'yil': '2019', 'yazar': 'CEN/TC 156'},
        {'baslik': 'Hijyenik klima santrali tasarımında VDI 6022 uygulamaları',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2022', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Santral tipini seçin (taze hava, karışım, %100 taze) ve toplam debiyi girin.',
        'Hücreleri sırayla ekleyin: filtre, ısıtıcı, soğutucu, nemlendirici, fan, susturucu.',
        'Isıtma/soğutma yüklerini mahal hesabından aktarın veya elle girin.',
        'Batarya yüzey hızı ve filtre sınıfını kontrol ederek basınç kaybı toplamını okuyun.',
        'Fan seçimini toplam basınç ve debiye göre yapın; ses ve enerji sınıfını değerlendirin.',
    ],
    'ipuclari': [
        'Soğutucu batarya çıkışında damla tutucu unutulmamalıdır; yüksek hızda su sürüklenmesi olur.',
        'Fanı bataryadan sonra koymak motor ısısının besleme havasına karışmasını önler, ancak fan ısı kazancı yine hesaba eklenir.',
        'Hücre erişim kapakları ve drenaj eğimleri VDI 6022 hijyen şartlarıdır.',
    ],
    'notlar': [
        'Hücre sırası ve hava debisi kullanıcı girdisine göre korunur; otomatik hücre ekleme veya boyutlandırma yapılmaz.',
        'Isı geri kazanım verimi cihaz tipine göre sabit alınır; donma koruması ve bypass etkisi hesaba katılmaz.',
        'VDI 6022 hijyen gereksinimleri kontrol listesi olarak raporlanır; uygunluk beyanı üretilmez.',
    ],
},
6: {
    'baslik': 'Isıtma sistemleri',
    'yontem': ('Isıtma sisteminde hesap zinciri şu sırayla ilerler: mahal ısı kaybı → toplam bina '
               'yükü → kaynak (kazan/ısı pompası) kapasitesi → ısıtıcı (radyatör/yerden ısıtma) '
               'seçimi → boru çapı ve pompa → genleşme tankı ve baca. Her adım bir öncekinin '
               'çıktısını girdi olarak kullanır; bu nedenle mahal kayıpları tamamlanmadan kaynak '
               'kapasitesi belirlenmemelidir. Boru çaplarında hız ve birim boy kaybı sınırları, '
               'pompa seçiminde ise en elverişsiz devre esas alınır.'),
    'formuller': [
        {'ad': 'Kaynak kapasitesi', 'ifade': 'Q_k = (1 + pay) · Σ Q_mahal',
         'aciklama': 'Pay; boru kaybı, ısınma süresi ve emniyet için %10–20 aralığında alınır.',
         'ornek': 'Q_k = 1,15 · 42 kW = 48,3 kW'},
        {'ad': 'Radyatör kapasite düzeltmesi', 'ifade': 'Q = Q_70 · (ΔT_lm / 70)^n',
         'aciklama': 'n üretici kataloğundan (genelde 1,28–1,32); ΔT_lm logaritmik ortalama sıcaklık farkıdır.',
         'ornek': 'ΔT_lm = 50 K → Q = 1.800 · (50/70)^1,3 = 1.144 W'},
        {'ad': 'Genleşme tankı hacmi', 'ifade': 'V_n = (V_e + V_w) · (p_e + 1) / (p_e - p_0)',
         'aciklama': ('V_e genleşme hacmi, V_w su dolgusu, p_0 ön basınç, p_e emniyet basıncı (bar). '
                      'Statik yükseklik p_0 = H/10 + 0,3 bar.'),
         'ornek': 'V_n = (6,5 + 3,0) · 4,0 / (4,0 - 2,0) = 19 L → 25 L tank'},
        {'ad': 'Pompa basıncı ve gücü', 'ifade': 'H = Σ(R · L + Z) + H_st   ;   P = ρ · g · Q · H / η',
         'aciklama': 'R birim boy kaybı (Pa/m veya mmSS/m), Z yerel kayıplar, H_st statik yükseklik.',
         'ornek': 'H = 42 kPa → P = 1000 · 9,81 · 0,0012 · 4,3 / 0,6 = 84 W'},
        {'ad': 'Baca çekişi', 'ifade': 'Δp_ç = (ρ_hava - ρ_baca) · g · H',
         'aciklama': ('Baca kesiti TS EN 13384-1 ile sıcaklık, basınç ve kütle debisine göre '
                      'boyutlandırılır; dirsek ve terminal kayıpları eklenir.'),
         'ornek': 'Δp_ç = (1,20 - 0,75) · 9,81 · 8 = 35 Pa'},
        {'ad': 'Sıcak su (boyler) kapasitesi', 'ifade': 'Q_DHW = V · ρ · c · (θ_sıcak - θ_soğuk) / t',
         'aciklama': 'Tepesi çekilen debi ve depolama hacmi DIN 4708 N katsayısıyla boyutlandırılır.',
         'ornek': '300 L · 4,187 · 50 / 3600 = 17,4 kW (1 saatte ısıtma)'},
        {'ad': 'Doğalgaz boru kaybı', 'ifade': "Δp = 23200 · ρ · L · Q^1,82 / D^4,82   (Renouard)",
         'aciklama': 'Q (m³/h), D (mm), L (m). TS EN 1775 ve gaz dağıtım şirketi kuralları esas alınır.',
         'ornek': 'L = 25 m, Q = 4 m³/h, D = 26 mm → Δp ≈ 1,1 mbar'},
    ],
    'standartlar': [
        {'kod': 'TS EN 12831-1', 'ad': 'Tasarım ısı yükü hesabı', 'kapsam': 'Mahal ve bina yükü'},
        {'kod': 'TS 2164', 'ad': 'Kalorifer tesisatı projelendirme kuralları', 'kapsam': 'Boru çapı, radyatör, pompa seçimi'},
        {'kod': 'TS EN 12828', 'ad': 'Sulu ısıtma sistemleri tasarımı', 'kapsam': 'Emniyet donanımı, genleşme tankı'},
        {'kod': 'TS EN 442', 'ad': 'Radyatörler ve konvektörler', 'kapsam': 'Anma ısıl gücü, ΔT=70 K'},
        {'kod': 'TS EN 1264', 'ad': 'Yerden ısıtma sistemleri', 'kapsam': 'Boru aralığı, yüzey sıcaklığı, ısıl çıktı'},
        {'kod': 'TS EN 12897', 'ad': 'Sıcak su boyleri', 'kapsam': 'Boyler tasarım ve emniyet kuralları'},
        {'kod': 'TS EN 13384-1', 'ad': 'Baca hesabı - termal ve akış', 'kapsam': 'Baca kesiti ve çekiş'},
        {'kod': 'TS EN 15502 / TS EN 1775', 'ad': 'Gaz yakıtlı kazanlar / gaz tesisatı', 'kapsam': 'Kazan verimi, gaz boru boyutlandırma'},
    ],
    'kaynaklar': [
        {'baslik': 'Taschenbuch für Heizung und Klimatechnik', 'yayin': 'Oldenbourg Industrieverlag',
         'yil': '2019', 'yazar': 'H. Recknagel, E. Sprenger, E.-R. Schramek'},
        {'baslik': 'Hydronic heating and cooling', 'yayin': 'ASHRAE Handbook - HVAC Systems and Equipment (2020)',
         'yil': '2020', 'yazar': 'ASHRAE'},
        {'baslik': 'Kalorifer tesisatlarında boru çapı ve pompa seçimi', 'yayin': 'Tesisat Mühendisliği Dergisi',
         'yil': '2017', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Önce Isı Kaybı sekmesinde mahal yüklerini hesaplayın; "Mahal sonuçlarını aktar" düğmesiyle bu modüle taşıyın.',
        'Sistem tipini (radyatör, yerden ısıtma, fancoil) ve gidiş/dönüş sıcaklıklarını seçin.',
        'Kaynak kapasitesini pay ile birlikte belirleyin; kaskad veya modülasyon seçeneklerini değerlendirin.',
        'Boru devrelerini girerek çapları ve pompa basıncını hesaplayın.',
        'Genleşme tankı ve baca boyutlarını kontrol edin; raporu PDF olarak indirin.',
    ],
    'ipuclari': [
        'Yoğuşmalı kazanlarda dönüş sıcaklığı 55 °C altına indikçe verim belirgin artar.',
        'Yerden ısıtmada yüzey sıcaklığı 29 °C (ıslak hacim 33 °C) sınırını aşmamalıdır.',
        'Pompa seçiminde vana otoritesi ve denge vanası için %20–30 ek basınç bırakılmalıdır.',
    ],
    'notlar': [
        'Boru çapı, seçilen hız ve sürtünme sınırına göre bir üst standart çapa yuvarlanır.',
        'Pompa basıncı en elverişsiz hat üzerinden bulunur; denge vanası ve filtre kayıpları kullanıcı girdisidir.',
        'Genleşme deposu ön basıncı statik yükseklikten hesaplanır; emniyet ventili ve serbest genleşme hacmi ayrıca doğrulanmalıdır.',
    ],
},
7: {
    'baslik': 'Soğutma sistemleri',
    'yontem': ('Soğutma tarafında hesap, soğutma yükünü (kW) cihaz kapasitesine ve hidronik/soğutucu '
               'akışkan devresine dönüştürmektir. Chiller seçiminde tam yük COP değeri tek başına '
               'yeterli değildir; kısmi yük performansı (IPLV/NPLV, SEER) ve kondenser sıcaklığı '
               'belirleyicidir. Soğutma kulesi, soğutma kulesi yaklaşımı (approach) ve sıcaklık '
               'aralığı (range) ile boyutlandırılır. VRF sistemlerde kapasite; iç/dış sıcaklık, '
               'kombinasyon oranı ve boru uzunluğuna göre düzeltilir; boru şarjı ve yağ dönüşü '
               'ayrıca hesaplanır.'),
    'formuller': [
        {'ad': 'Su debisi', 'ifade': 'm = Q / (c_p · ΔT)   ;   V̇ = m / ρ',
         'aciklama': 'c_p = 4,187 kJ/kgK. 5 K ΔT için pratik kural: 0,172 m³/h · kW.',
         'ornek': 'Q = 100 kW, ΔT = 5 K → V̇ = 17,2 m³/h'},
        {'ad': 'Chiller verimi', 'ifade': 'COP = Q_soğutma / P_elektrik   ;   EER = 3,412 · COP',
         'aciklama': 'Kısmi yükte IPLV/NPLV (EN 14825 ve AHRI 550/590) karşılaştırılır.',
         'ornek': 'Q = 350 kW, P = 110 kW → COP = 3,18'},
        {'ad': 'Soğutma kulesi', 'ifade': 'range = t_su,giriş - t_su,çıkış   ;   approach = t_su,çıkış - t_yaş',
         'aciklama': 'Yaklaşım 3–5 K aralığında seçilir; %1 yaş termometre tasarım değeridir.',
         'ornek': '37/32 °C su, 26 °C yaş termometre → range 5 K, approach 6 K'},
        {'ad': 'Kule ısıl kapasitesi', 'ifade': 'Q = m_su · c_p · range',
         'aciklama': 'Buharlaşma kaybı yaklaşık range’in %1’i kadardır (1 K ≈ %0,15–0,2).',
         'ornek': 'm = 20 kg/s → Q = 20 · 4,187 · 5 = 419 kW'},
        {'ad': 'VRF kapasite düzeltmesi', 'ifade': 'Q_ef = Q_anma · f_sıcaklık · f_boru · f_kombinasyon',
         'aciklama': 'Üretici tabloları kullanılır; kombinasyon oranı genellikle %50–130 aralığındadır.',
         'ornek': '14 kW · 0,92 · 0,95 · 1,00 = 12,2 kW'},
        {'ad': 'VRF ek soğutucu şarjı', 'ifade': 'W_ek = Σ (L_i · g_i) - W_fabrika',
         'aciklama': 'g_i sıvı hattı çapına göre kg/m cinsinden üretici değeridir.',
         'ornek': '42 m sıvı hat · 0,045 kg/m = 1,9 kg'},
        {'ad': 'Denge vanası otoritesi', 'ifade': 'a = Δp_vana / (Δp_vana + Δp_devre)',
         'aciklama': 'Otorite 0,3–0,7 aralığında olmalıdır; çok düşük otorite kontrol kararsızlığı yaratır.',
         'ornek': 'Δp_vana = 25 kPa, devre 30 kPa → a = 0,45'},
    ],
    'standartlar': [
        {'kod': 'TS EN 14511-1', 'ad': 'Soğutucu gruplar ve ısı pompaları - performans', 'kapsam': 'Kapasite ve COP ölçüm koşulları'},
        {'kod': 'TS EN 14825', 'ad': 'Kısmi yük performansı (SEER/SCOP)', 'kapsam': 'Mevsimsel verim hesabı'},
        {'kod': 'TS EN 378-1', 'ad': 'Soğutma sistemleri ve ısı pompaları - güvenlik', 'kapsam': 'Soğutucu akışkan sınıfı, doldurma limitleri'},
        {'kod': 'AHRI 550/590', 'ad': 'Water-chilling packages performance rating', 'kapsam': 'IPLV/NPLV, toleranslar'},
        {'kod': 'ASHRAE 15', 'ad': 'Safety standard for refrigeration systems', 'kapsam': 'Makine dairesi ve havalandırma'},
        {'kod': 'VDI 2078', 'ad': 'Isıl yük hesabı', 'kapsam': 'Soğutma yükü'},
    ],
    'kaynaklar': [
        {'baslik': 'Refrigeration', 'yayin': 'ASHRAE Handbook - Refrigeration (2022)', 'yil': '2022', 'yazar': 'ASHRAE'},
        {'baslik': 'Performance rating of water-chilling and heat pump water-heating packages using the vapor compression cycle',
         'yayin': 'AHRI Standard 550/590 (I-P)', 'yil': '2020', 'yazar': 'AHRI'},
        {'baslik': 'VRF sistemlerde boru uzunluğu ve kombinasyon oranının kapasiteye etkisi',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2020', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Soğutma yükünü Isı Kazancı sekmesinden aktarın veya tasarım değerini girin.',
        'Sistem tipini seçin (chiller, VRF, split, soğuk oda) ve çalışma sıcaklıklarını belirleyin.',
        'Hidronik devrede debi ve boru çapını, VRF’de iç ünite dağılımını ve boru uzunluklarını girin.',
        'Kule, pompa ve denge vanası seçimlerini otorite ve yaklaşım değerleriyle doğrulayın.',
        'Sonuçları enerji modülüne aktararak yıllık tüketim ve CO₂ karşılaştırması yapın.',
    ],
    'ipuclari': [
        'Chiller evaporatör çıkış sıcaklığını 1 K yükseltmek verimi yaklaşık %2–3 artırır.',
        'Kule yaklaşımı küçüldükçe kule büyür; yatırım ve işletme maliyeti arasında denge kurulmalıdır.',
        'VRF’de ilk ayrılma (refnet) sonrası boru çapları üretici tablosuna göre düşürülmelidir.',
    ],
    'notlar': [
        'Kombinasyon oranı iç ünite toplam kapasitesinin dış ünite kapasitesine oranıdır; üretici üst sınırı aşılırsa uyarı verilir.',
        'Soğutucu akışkan boru çapı üretici tablosuyla sınırlandırılır; eşdeğer uzunluk dirsek ve refnet kayıplarını içerir.',
        'Chiller seçiminde kısmi yük (IPLV) değeri kullanılmaz; yıllık enerji tüketimi enerji simülasyonu sekmesinde hesaplanır.',
    ],
},
8: {
    'baslik': 'Havuz tesisatı',
    'yontem': ('Havuz hesabı; su hacmi ve sirkülasyon süresinden başlar, filtrasyon debisi ve '
               'filtrasyon hızına, oradan ısıtma/nem alma yüküne ve su kimyasına uzanır. '
               'Buharlaşma en büyük ısı kaybı kalemidir; yüzey alanı, su-hava buhar basınç farkı '
               've hava hızı ile hesaplanır. Kapalı havuzlarda buharlaşan su nem alma cihazının '
               'gizli yükünü oluşturur. Sirkülasyon süresi (turnover) havuz tipine göre '
               'standartlarda tanımlıdır; filtrasyon hızı filtrenin kesit alanını belirler.'),
    'formuller': [
        {'ad': 'Havuz hacmi', 'ifade': 'V = A · h_ort   (m³)',
         'aciklama': 'A yüzey alanı (m²), h_ort ortalama derinlik (m).',
         'ornek': '12 m · 6 m · 1,5 m = 108 m³'},
        {'ad': 'Sirkülasyon debisi', 'ifade': 'Q_s = V / t_turnover   (m³/h)',
         'aciklama': 'Turnover süresi halka açık havuzlarda 4–6 saat, özel havuzlarda 6–8 saat alınır.',
         'ornek': '108 m³ / 6 h = 18 m³/h'},
        {'ad': 'Filtrasyon alanı', 'ifade': 'A_f = Q_s / v_f',
         'aciklama': 'Kum filtrede v_f = 20–30 m/h, cam filtrede 25–35 m/h, kartuşta daha düşük hız seçilir.',
         'ornek': '18 / 25 = 0,72 m² → 2 adet Ø 700 mm filtre'},
        {'ad': 'Buharlaşma kaybı', 'ifade': 'W = A · (p_w - p_a) · (0,089 + 0,0782 · v) / Y',
         'aciklama': ('ASHRAE bağıntısı: p_w su yüzeyi buhar basıncı (kPa), p_a hava buhar basıncı, '
                      'v hava hızı (m/s), Y gizli ısı (≈ 2.450 kJ/kg). Sonuç kg/s.'),
         'ornek': '72 m², Δp = 1,1 kPa, v = 0,2 m/s → W ≈ 0,0034 kg/s (12 kg/h)'},
        {'ad': 'Isı kaybı', 'ifade': 'Q = U · A · (t_su - t_i) + W · h_fg + Q_makyaj',
         'aciklama': 'Makyaj suyunun ısıtılması enerji bilançosunun önemli kalemidir.',
         'ornek': 'Q = 0,17 kW (iletim) + 8,17 kW (buharlaşma) + 1,0 kW (makyaj) ≈ 9,3 kW'},
        {'ad': 'Su dengesi', 'ifade': 'V_makyaj = W_buharlaşma + V_yıkama + V_sıçrama + V_kaçak',
         'aciklama': 'Ters yıkama (backwash) günlük %2–5, sıçrama %1–2 alınır.',
         'ornek': '12 + 5 + 2 = 19 kg/h makyaj suyu'},
        {'ad': 'Su kimyası', 'ifade': 'pH 7,2–7,8 ; serbest Cl 0,3–1,0 mg/L ; bağlı Cl ≤ 0,2 mg/L',
         'aciklama': 'DIN 19643 yüzme havuzu suyu arıtma kurallarıdır; dezenfeksiyon yan ürünleri izlenir.',
         'ornek': 'Bağlı klor 0,35 mg/L → şok klorlama gerekli'},
    ],
    'standartlar': [
        {'kod': 'TS EN 15288-1/-2', 'ad': 'Yüzme havuzları - tasarım ve işletme', 'kapsam': 'Güvenlik, su derinliği, işletme'},
        {'kod': 'TS EN 13451-1', 'ad': 'Yüzme havuzu ekipmanı güvenliği', 'kapsam': 'Ekipman ve emiş güvenliği'},
        {'kod': 'DIN 19643-1', 'ad': 'Yüzme ve banyo suyu arıtma', 'kapsam': 'Filtrasyon, dezenfeksiyon, pH'},
        {'kod': 'TS EN 16713-1', 'ad': 'Konut havuzları - su sistemleri', 'kapsam': 'Filtrasyon sistemi tasarımı'},
        {'kod': 'WHO Guidelines', 'ad': 'Safe recreational water environments', 'kapsam': 'Mikrobiyolojik ve kimyasal limitler'},
    ],
    'kaynaklar': [
        {'baslik': 'Swimming pools', 'yayin': 'ASHRAE Handbook - HVAC Applications (2019)', 'yil': '2019', 'yazar': 'ASHRAE'},
        {'baslik': 'Guidelines for safe recreational water environments, Vol. 2: Swimming pools and similar environments',
         'yayin': 'World Health Organization', 'yil': '2006', 'yazar': 'WHO'},
        {'baslik': 'Kapalı havuzlarda nem alma ve enerji geri kazanımı', 'yayin': 'Tesisat Mühendisliği Dergisi',
         'yil': '2019', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Havuz tipini (açık/kapalı, özel/halka açık) seçin; sirkülasyon süresi buna göre belirlenir.',
        'Havuz boyutları ve ortalama derinliği girerek hacmi ve debiyi hesaplayın.',
        'Filtre tipini seçin; filtrasyon hızı ve filtre adedini kontrol edin.',
        'Buharlaşma ve ısı kaybı için su/hava sıcaklığı ile hava hızını girin.',
        'Kapalı havuzda nem alma cihazı kapasitesini gizli yükle karşılaştırın.',
    ],
    'ipuclari': [
        'Havuz suyu sıcaklığını 1 K düşürmek buharlaşma ve ısı kaybını belirgin azaltır.',
        'Kapalı havuzda yüzey hava hızı 0,15–0,25 m/s üzerine çıkarsa buharlaşma hızla artar.',
        'Emiş ağzı hızı 0,5 m/s altında tutulmalıdır (TS EN 13451-1 emiş güvenliği).',
    ],
    'notlar': [
        'Su yüzeyi buharlaşması, su–hava sıcaklık farkına bağlı ampirik katsayı ile hesaplanır; havuz kullanım dışı saatler ayrı değerlendirilir.',
        'Nem alma kapasitesi mahal hava debisi ve dış hava oranına göre belirlenir; latent yük ayrıca raporlanır.',
        'Kloramin ve taze hava gereksinimi kullanım yoğunluğuna göre tahmin edilir; ölçüm değerleri elle girilebilir.',
    ],
},
9: {
    'baslik': 'Sıhhi tesisat',
    'yontem': ('Sıhhi tesisat hesabı temiz su, sıcak su, yağmur suyu ve pis su alt sistemlerinden '
               'oluşur. Temiz su boru çapı, armatür birimlerinden türetilen eşzamanlı debiye ve hız '
               'sınırlarına göre belirlenir; basınç kaybı Hazen-Williams veya Darcy-Weisbach ile '
               'hesaplanır. Yağmur suyu debisi yağış şiddeti × toplama alanı × akış katsayısıdır. '
               'Pis su hatlarında doluluk oranı ve kendini temizleme hızı (0,7 m/s) korunmalıdır. '
               'Hidrofor ve depo hacmi, pik debi ile depolama süresine göre seçilir.'),
    'formuller': [
        {'ad': 'Hazen-Williams kaybı', 'ifade': 'h_f = 10,67 · L · Q^1,852 / (C^1,852 · D^4,87)',
         'aciklama': 'Q (m³/s), D (m), L (m). C katsayısı çelikte ≈ 120, PPRC’de ≈ 140, bakırda ≈ 130.',
         'ornek': 'Q = 1,2 L/s, D = 32 mm, L = 25 m → h_f ≈ 1,9 mSS'},
        {'ad': 'Darcy-Weisbach kaybı', 'ifade': 'h_f = f · (L / D) · (v² / 2g)',
         'aciklama': 'f Colebrook-White ile hesaplanır; hassas hesapta Reynolds ve pürüzlülük kullanılır.',
         'ornek': 'f = 0,024, L = 25 m, D = 0,032 m, v = 1,5 m/s → h_f = 2,15 mSS'},
        {'ad': 'Eşzamanlı debi', 'ifade': 'Q = f(Σ armatür birimi)   (TS EN 806-3 / DIN 1988-300)',
         'aciklama': 'Armatür birimi tablosu ve eşzamanlılık eğrisi kullanılır; debi arttıkça aynı anda açık oran azalır.',
         'ornek': 'Σ 24 AU → Q ≈ 1,2 L/s'},
        {'ad': 'Yağmur suyu debisi', 'ifade': 'Q = r_(5,5) · A · C · 0,001   (L/s)',
         'aciklama': ('r_(5,5) 5 dakikalık yağış şiddeti (L/s·ha), A toplama alanı (m²), C akış '
                      'katsayısı (çatı 0,9–1,0). TS EN 12056-3 ve DIN 1986-100 esas alınır.'),
         'ornek': '300 L/s·ha · 450 m² · 0,95 → Q ≈ 12,8 L/s'},
        {'ad': 'Hidrofor basıncı', 'ifade': 'H = H_st + H_kayıp + H_çıkış',
         'aciklama': 'En elverişsiz armatürde 1,0–2,0 bar çıkış basıncı bırakılmalıdır.',
         'ornek': 'H = 18 + 6 + 15 = 39 mSS (≈ 3,9 bar)'},
        {'ad': 'Sıcak su enerjisi', 'ifade': 'Q = V · ρ · c · (θ_sıcak - θ_soğuk) / t',
         'aciklama': 'Sirkülasyon hattı ısı kaybı boru yalıtımıyla azaltılır; DIN 4708 pik faktörü kullanılır.',
         'ornek': '500 L, 50 K, 2 saat → 14,5 kW'},
        {'ad': 'Pis su doluluk oranı', 'ifade': 'h/D ≤ 0,7   ve   v ≥ 0,7 m/s',
         'aciklama': 'TS EN 12056-2: yatay hatlarda kendini temizleme hızı ve havalandırma şartı.',
         'ornek': 'DN100, Q = 4 L/s → h/D = 0,55, v = 1,1 m/s'},
    ],
    'standartlar': [
        {'kod': 'TS EN 806-1…5', 'ad': 'İçme suyu tesisatı kuralları', 'kapsam': 'Tasarım, boru çapı, montaj'},
        {'kod': 'TS EN 1717', 'ad': 'İçme suyunun kirlenmeye karşı korunması', 'kapsam': 'Geri akış önleyiciler'},
        {'kod': 'DIN 1988-300', 'ad': 'İçme suyu tesisatı boyutlandırma', 'kapsam': 'Armatür birimi ve debi'},
        {'kod': 'TS EN 12056-1…5', 'ad': 'Yerçekimi drenaj sistemleri', 'kapsam': 'Pis su, yağmur suyu, havalandırma'},
        {'kod': 'DIN 1986-100', 'ad': 'Yağmur suyu drenajı', 'kapsam': 'Yağış şiddeti ve akış katsayıları'},
        {'kod': 'TS EN 12897 / TS EN 12566', 'ad': 'Boyler / küçük atıksu arıtma', 'kapsam': 'Depolama ve arıtma'},
    ],
    'kaynaklar': [
        {'baslik': 'Plumbing', 'yayin': 'ASHRAE Handbook - HVAC Applications (2019)', 'yil': '2019', 'yazar': 'ASHRAE'},
        {'baslik': 'Hazen-Williams formula and nomographs for water distribution',
         'yayin': 'Journal of the New England Water Works Association', 'yil': '1905', 'yazar': 'A. Hazen, G.S. Williams'},
        {'baslik': 'Bina içme suyu tesisatlarında basınç kaybı ve çap seçimi',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2018', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Tesisat tipini seçin: temiz su, sıcak su, yağmur suyu, pis su veya hidrofor.',
        'Armatür sayıları veya debi bilgisini girin; eşzamanlı debi otomatik türetilir.',
        'Boru malzemesi ve uzunlukları girerek çap önerisi ile basınç kaybını hesaplayın.',
        'Yağmur suyunda şehir yağış şiddeti ve akış katsayısını kontrol edin.',
        'Hidrofor/depo hacmini pik debi ve depolama süresine göre doğrulayın.',
    ],
    'ipuclari': [
        'Temiz su hattında hız 1,5–2,0 m/s aralığında tutulursa gürültü ve aşınma sınırlanır.',
        'Sıcak su sirkülasyon pompası dönüş sıcaklığı 55 °C altına düşerse konfor şikâyeti başlar.',
        'Yağmur suyu hasadında depo hacmi, kurak dönem ve kullanım profiline göre boyutlandırılmalıdır.',
    ],
    'notlar': [
        'Basınç kaybı eşdeğer boru uzunluğu ve hız sınırlarına göre hesaplanır; en elverişsiz musluk esas alınır.',
        'Sıcak su dolaşım hattı ısı kaybı boru yalıtımı ve çevre sıcaklığına bağlıdır; geri dönüş debisi varsayılan alınır.',
        'Yağmur suyu hasadı verimi çatı alanı, yağış ve filtre kaybıyla sınırlıdır; depo taşma debisi hesaba katılmaz.',
    ],
},
10: {
    'baslik': 'Yangın söndürme sistemleri',
    'yontem': ('Yangın sistemleri hesabı, tehlike sınıfına göre belirlenen tasarım yoğunluğu ve '
               'çalışma alanından başlar. Sprinklerde debi, yoğunluk × alan ilişkisiyle bulunur ve '
               'en elverişsiz 1.500 m² (veya standartta tanımlı alan) hidrolik olarak hesaplanır. '
               'Hidrant, dolap ve pompa kapasitesi aynı hidrolik modele eklenir; NFPA 20 pompa '
               'eğrisi ve jokey pompa hacmi kontrol edilir. Duman kontrolünde basınçlandırma '
               'sistemleri TS EN 12101-6 ile kapı kuvveti, hava hızı ve basınç farkı açısından '
               'boyutlandırılır.'),
    'formuller': [
        {'ad': 'Sprinkler tasarım debisi', 'ifade': 'Q = ρ_d · A_çalışma   (L/dk)',
         'aciklama': 'ρ_d tasarım yoğunluğu (mm/dk veya L/dk·m²), A_çalışma çalışma alanı (m²).',
         'ornek': '6,1 mm/dk · 140 m² = 854 L/dk'},
        {'ad': 'Sprinkler debisi', 'ifade': 'q = K · √p',
         'aciklama': 'K sprinkler akış katsayısı (L/dk·bar^0,5), p meme basıncı (bar).',
         'ornek': 'K = 80, p = 1,0 bar → q = 80 L/dk'},
        {'ad': 'Hidrolik kayıp', 'ifade': 'h_f = 10,67 · L · Q^1,852 / (C^1,852 · D^4,87)',
         'aciklama': 'Yangın hidroliğinde C = 120 (siyah çelik) kullanılır; dirsek ve te eşdeğer uzunlukla eklenir.',
         'ornek': 'DN80, 45 m, 1.000 L/dk → h_f ≈ 12,4 mSS'},
        {'ad': 'Pompa eğrisi (NFPA 20)', 'ifade': '%150 Q’da ≥ %65 H   ;   %100 Q’da ≥ %100 H',
         'aciklama': 'Jokey pompa, ana pompanın basınç düşüşünü tolere edecek şekilde seçilir.',
         'ornek': 'Q = 1.000 L/dk, H = 80 m → 1.500 L/dk’da en az 52 m'},
        {'ad': 'Basınçlandırma debisi', 'ifade': 'V̇ = A_sızıntı · v_kapı + Σ (A_aralık · v)',
         'aciklama': ('TS EN 12101-6: kapalı kapıda 50 Pa, kapı geçiş hızı ≤ 1 m/s, kapı açma '
                      'kuvveti ≤ 100 N. Sızıntı alanı kapı/duvar detayından alınır.'),
         'ornek': '0,02 m² · 1 m/s · 3.600 = 72 m³/h + sızıntılar'},
        {'ad': 'Gazlı söndürme miktarı', 'ifade': 'm = V · C / (100 - C) · (1 / s)',
         'aciklama': 'C tasarım konsantrasyonu (%), s buhar hacmi düzeltmesi; TS EN 15004-1 / NFPA 2001.',
         'ornek': 'V = 120 m³, C = 7,5% → ≈ 9,7 kg temiz ajan'},
    ],
    'standartlar': [
        {'kod': 'BYKHY', 'ad': 'Binaların Yangından Korunması Hakkında Yönetmelik', 'kapsam': 'Türkiye zorunlu yangın şartları'},
        {'kod': 'TS EN 12845', 'ad': 'Otomatik sprinkler sistemleri - tasarım ve montaj', 'kapsam': 'Tehlike sınıfı, yoğunluk, pompa'},
        {'kod': 'NFPA 13 / 14 / 20', 'ad': 'Sprinkler / standpipe / yangın pompası', 'kapsam': 'Uluslararası hidrolik ve pompa kuralları'},
        {'kod': 'TS EN 12101-6', 'ad': 'Duman ve ısı kontrolü - basınç farkı sistemleri', 'kapsam': 'Merdiven ve kaçış yolu basınçlandırma'},
        {'kod': 'TS EN 671-1', 'ad': 'Hortum makaralı yangın dolapları', 'kapsam': 'Dolap debisi ve basıncı'},
        {'kod': 'TS EN 54 serisi', 'ad': 'Yangın algılama ve alarm sistemleri', 'kapsam': 'Dedektör ve panel tasarımı'},
        {'kod': 'TS EN 15004-1', 'ad': 'Gazlı söndürme sistemleri', 'kapsam': 'Tasarım konsantrasyonu, tutma süresi'},
    ],
    'kaynaklar': [
        {'baslik': 'NFPA 13 - Standard for the installation of sprinkler systems', 'yayin': 'NFPA', 'yil': '2022', 'yazar': 'NFPA'},
        {'baslik': 'SFPE Handbook of Fire Protection Engineering (5th ed.)', 'yayin': 'Springer / SFPE',
         'yil': '2016', 'yazar': 'M.J. Hurley ve ark.'},
        {'baslik': 'Binalarda duman kontrolü ve basınçlandırma tasarım esasları',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2021', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Yapı tehlike sınıfını (hafif, sıradan, tehlike) ve sprinkler tipini seçin.',
        'Tasarım yoğunluğu ve çalışma alanını standart tablosundan girin.',
        'Boru güzergâhını, çap ve uzunlukları girerek en elverişsiz alan hidroliğini hesaplayın.',
        'Hidrant ve dolap debilerini ekleyip pompa debisi/basıncını belirleyin.',
        'Duman kontrolü için basınçlandırma debisini ve kapı kuvvetini doğrulayın.',
    ],
    'ipuclari': [
        'Sprinkler koruma alanı, tavan yüksekliği ve yangın yükü sınıfı yoğunluğu değiştirir.',
        'Depo ve pompa dairesi yangın dayanım süresi, pompa çalışma süresiyle uyumlu olmalıdır.',
        'Basınçlandırmada tek kapı açıkken 50 Pa korunamıyorsa kaçak alanı veya fan kapasitesi yeniden değerlendirilmelidir.',
    ],
    'notlar': [
        'Basınçlandırma debisi kaçak alanı ve tasarım basınç farkından hesaplanır; kapı açılma kuvveti kontrolü ayrıca yapılmalıdır.',
        'Duman kontrol senaryosu tek mahal/bölge için üretilir; çok bölgeli sistemlerde her bölge ayrı hesaplanmalıdır.',
        'Damper ve kanal dayanım sınıfı standart tablolara göre önerilir; uygulama projesinde yetkili mühendis onayı gerekir.',
    ],
},
11: {
    'baslik': 'Buhar sistemleri',
    'yontem': ('Buhar hesabı, doymuş veya kızgın buharın entalpisi üzerinden enerji taşınımıyla '
               'başlar. Boru çapı, buharın özgül hacmi ve izin verilen hız sınırıyla belirlenir; '
               'kondens hatları flash buhar oranına göre ayrı boyutlandırılır. Yalıtım kalınlığı '
               'ekonomik optimizasyonla seçilir; kritik yarıçap altındaki yalıtım ısı kaybını '
               'artırabilir. Kazan ve basınçlı ekipman tasarımı TS EN 12952/12953 ile, boru '
               'tesisatı TS EN 13480-3 ve ASME B31.1 ile uyumlu olmalıdır.'),
    'formuller': [
        {'ad': 'Buhar enerjisi', 'ifade': 'Q = m · (h_2 - h_1)',
         'aciklama': 'Doymuş buharda h_g, kızgın buharda sıcaklık ve basınca bağlı entalpi kullanılır.',
         'ornek': 'm = 0,5 kg/s, h = 2.750 - 419 kJ/kg → Q = 1.165 kW'},
        {'ad': 'Flash buhar oranı', 'ifade': 'x = (h_f1 - h_f2) / h_fg2',
         'aciklama': 'Yüksek basınçlı kondens, düşük basınca düştüğünde bir kısmı buharlaşır.',
         'ornek': '8 bar → 0 bar: x = (721 - 419) / 2.257 = 0,134'},
        {'ad': 'Buhar boru çapı', 'ifade': 'A = m · v / u   ;   D = √(4A / π)',
         'aciklama': 'u izin verilen hız: doymuş buharda 25–40 m/s, kızgın buharda 40–60 m/s.',
         'ornek': 'm = 0,5 kg/s, v = 0,24 m³/kg, u = 30 m/s → D ≈ 71 mm → DN80'},
        {'ad': 'Boru ısı kaybı', 'ifade': 'q = (T_yüzey - T_ortam) / (R_yalıtım + R_taşınım)',
         'aciklama': 'Silindirik yalıtımda R = ln(r2/r1)/(2πkL) + 1/(h·2πr2L).',
         'ornek': 'DN80, 50 mm yalıtım → q ≈ 55 W/m'},
        {'ad': 'Kritik yarıçap', 'ifade': 'r_k = k / h',
         'aciklama': 'Yalıtım dış yarıçapı r_k’den küçükse ısı kaybı artabilir; ince borularda kontrol edilir.',
         'ornek': 'k = 0,045 W/mK, h = 8 W/m²K → r_k = 5,6 mm'},
        {'ad': 'Kondens miktarı', 'ifade': 'm_c = Q / h_fg',
         'aciklama': 'Kondenstop kapasitesi emniyet katsayısı (1,5–2) ile büyütülür.',
         'ornek': 'Q = 1.165 kW, h_fg = 2.043 kJ/kg → 0,57 kg/s'},
    ],
    'standartlar': [
        {'kod': 'TS EN 12952 / 12953', 'ad': 'Su borulu ve alev duman borulu kazanlar', 'kapsam': 'Tasarım, malzeme, emniyet'},
        {'kod': 'TS EN 13480-3', 'ad': 'Metalik endüstriyel boru tesisatı - tasarım', 'kapsam': 'Et kalınlığı, destek, esneklik'},
        {'kod': 'ASME B31.1', 'ad': 'Power piping', 'kapsam': 'Buhar boru tasarımı ve muayene'},
        {'kod': 'TS EN ISO 12241', 'ad': 'Bina tesisatında ısıl yalıtım hesabı', 'kapsam': 'Yalıtım kalınlığı, yüzey sıcaklığı'},
        {'kod': 'TS EN 14394 / TS EN 303-5', 'ad': 'Sıcak su kazanları', 'kapsam': 'Verim ve emisyon sınıfları'},
    ],
    'kaynaklar': [
        {'baslik': 'Steam Engineering Design Guide', 'yayin': 'Spirax Sarco', 'yil': '2019', 'yazar': 'Spirax Sarco'},
        {'baslik': 'ASME B31.1 - Power Piping', 'yayin': 'ASME', 'yil': '2022', 'yazar': 'ASME'},
        {'baslik': 'Endüstriyel buhar tesisatlarında kondens ve flash buhar yönetimi',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2020', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Buhar basıncı, sıcaklığı ve debisini girin; doymuş/kızgın seçimini yapın.',
        'Ekipman yükünü veya ısı değiştirici kapasitesini belirleyin.',
        'Boru güzergâhı ve uzunluğuna göre çap ve ısı kaybını hesaplayın.',
        'Kondens hatlarını flash buhar oranına göre boyutlandırın.',
        'Yalıtım kalınlığı ve yüzey sıcaklığını güvenlik sınırlarına göre doğrulayın.',
    ],
    'ipuclari': [
        'Buhar hattında su darbesi (water hammer) riski için kondens drenajı ve eğim korunmalıdır.',
        'Flash buhar geri kazanımı, kazan yakıt tüketimini belirgin azaltır.',
        'Yüzey sıcaklığı 60 °C üzerindeki hatlarda dokunma koruması zorunludur.',
    ],
    'notlar': [
        'Kondens miktarı hat ısı kaybı ve buharın gizli ısısından hesaplanır; kızgın buhar ve flaş buhar ayrı değerlendirilir.',
        'Boru çapı buhar hızı sınırına göre seçilir; gürültü ve erozyon için üst hız sınırı aşılmamalıdır.',
        'Yalıtım kalınlığı ekonomik optimizasyonla belirlenir; kondens kapanı tipi ve sayısı kullanıcı girdisidir.',
    ],
},
13: {
    'baslik': 'Enerji simülasyonu ve enerji kimlik belgesi',
    'yontem': ('Enerji hesabı, bina ısı dengesinin yıl boyunca çözülmesidir. Basitleştirilmiş '
               'yaklaşımda derece-gün yöntemi, detaylı yaklaşımda saatlik (8760) bina enerji '
               'dengesi kullanılır. Isıtma/soğutma ihtiyacı sistem verimleriyle (COP, SCOP, kazan '
               'verimi) elektrik/gaz tüketimine dönüştürülür; birincil enerji ve CO₂ emisyonu '
               'dönüşüm katsayılarıyla hesaplanır. Türkiye’de enerji kimlik belgesi (EKB) sınıfı '
               'BEP Yönetmeliği ve BEP-TR metodolojisine göre A–G aralığında belirlenir.'),
    'formuller': [
        {'ad': 'Derece-gün yöntemi', 'ifade': 'Q_yıl = U · A · HDD · 24 / 1.000   (kWh)',
         'aciklama': 'HDD (heating degree days, K·gün) şehir için meteorolojik veriden alınır.',
         'ornek': 'UA = 320 W/K, HDD = 1.850 → Q = 14.208 kWh'},
        {'ad': 'Sistem tüketimi', 'ifade': 'E = Q_ihtiyaç / η_sistem',
         'aciklama': 'Isı pompasında mevsimsel verim SCOP, kazanda mevsimsel verim η_s kullanılır.',
         'ornek': '14.208 / 3,2 = 4.440 kWh elektrik'},
        {'ad': 'Saatlik profil', 'ifade': 'E = Σ_t (P_t · Δt)',
         'aciklama': '8760 saatlik yük profili; saatlik dış sıcaklık, iç kazanç ve kütle etkisiyle üretilir.',
         'ornek': 'Pik 42 kW, yıllık 18.500 kWh ısıtma'},
        {'ad': 'Birincil enerji', 'ifade': 'PE = Σ (E_taşıyıcı · f_pe)',
         'aciklama': 'f_pe birincil enerji dönüşüm katsayısıdır (elektrik, gaz ve bölge ısıtması için farklı).',
         'ornek': '4.440 kWh · 1,9 = 8.436 kWh PE'},
        {'ad': 'CO₂ emisyonu', 'ifade': 'm_CO₂ = Σ (E_taşıyıcı · k_CO₂)',
         'aciklama': 'k_CO₂ kg CO₂/kWh cinsinden ulusal/uluslararası faktörlerden alınır.',
         'ornek': '4.440 · 0,44 = 1.954 kg CO₂/yıl'},
        {'ad': 'EKB göstergesi', 'ifade': 'EKB = (E_ısıtma + E_soğutma + E_DHW + E_aydınlatma) / A_kullanım',
         'aciklama': 'Sonuç kWh/m²yıl olarak A–G sınıfına eşlenir; yenilenebilir oran ayrıca raporlanır.',
         'ornek': '78 kWh/m²yıl → B sınıfı'},
    ],
    'standartlar': [
        {'kod': 'BEP Yönetmeliği', 'ad': 'Binalarda Enerji Performansı Yönetmeliği', 'kapsam': 'EKB, asgari enerji performansı'},
        {'kod': 'TS EN ISO 52000-1', 'ad': 'Binalarda enerji performansı - genel çerçeve', 'kapsam': 'EPB modüler yapısı'},
        {'kod': 'TS EN ISO 52016-1', 'ad': 'Isıtma/soğutma ihtiyacı hesabı', 'kapsam': 'Saatlik ve aylık yöntem'},
        {'kod': 'TS EN 15193-1', 'ad': 'Aydınlatma enerjisi', 'kapsam': 'LENI göstergesi'},
        {'kod': 'TS EN 15232-1', 'ad': 'Bina otomasyonunun enerji etkisi', 'kapsam': 'BACS sınıfları A-D'},
        {'kod': 'ASHRAE 90.1', 'ad': 'Energy standard for buildings', 'kapsam': 'Uluslararası referans performans'},
    ],
    'kaynaklar': [
        {'baslik': 'Directive (EU) 2018/844 amending the Energy Performance of Buildings Directive',
         'yayin': 'Official Journal of the EU', 'yil': '2018', 'yazar': 'European Parliament'},
        {'baslik': 'ASHRAE 90.1-2022 - Energy Standard for Sites and Buildings Except Low-Rise Residential Buildings',
         'yayin': 'ASHRAE', 'yil': '2022', 'yazar': 'ASHRAE'},
        {'baslik': 'Binalarda enerji kimlik belgesi sınıflandırması ve maliyet-optimum analizi',
         'yayin': 'Tesisat Mühendisliği Dergisi', 'yil': '2021', 'yazar': 'MMO'},
    ],
    'kullanim': [
        'Şehir ve bina kullanım tipini seçin; iklim ve kullanım profili otomatik gelir.',
        'Proje mahallerini ve sistem verimlerini girin ya da kayıtlı hesaplardan aktarın.',
        '8760 saatlik profili çalıştırarak pik yük ve yıllık tüketimi görün.',
        'Enerji taşıyıcılarını ve birim fiyatları girerek maliyet karşılaştırması yapın.',
        'Sonucu EKB sınıfı ve yenilenebilir oran ile birlikte raporlayın.',
    ],
    'ipuclari': [
        'Isı pompası + fotovoltaik kombinasyonu birincil enerjiyi belirgin düşürür.',
        'Aydınlatma ve fan güçleri toplam tüketimde küçümsenmeyecek paya sahiptir.',
        'Saatlik profilde iç kazanç ve kullanım senaryosu, pik yükü doğrudan etkiler.',
    ],
    'notlar': [
        'Saatlik profil iklim verisi, kullanım senaryosu ve iç kazanç girdilerine göre üretilir; aylık yöntemle karşılaştırılarak doğrulanmalıdır.',
        'Enerji sınıfı EKB/TS 825 sınır değerlerine göre belirlenir; birincil enerji dönüşüm katsayıları sabit kabul edilir.',
        'Karbon salımı yakıt emisyon faktörleriyle hesaplanır; yenilenebilir üretim varsa mahsuplaştırma yapılmaz.',
    ],
},
20: {
    'baslik': 'Aydınlatma tasarımı ve aydınlık düzeyi',
    'yontem': ('İç mekân aydınlatması, hedef aydınlık düzeyini (E, lx) sağlayacak armatür sayısının '
               'belirlenmesiyle boyutlandırılır. Lümen (akı) yöntemi, mahal yüzeylerinden yansıyan '
               'ışığı kullanma faktörü (UF) ile temsil eder ve bakım faktörü (MF) ile kirlenme/yaşlanma '
               'payı bırakır. Oda endeksi (k) mahal geometrisini UF tablosuna bağlar. Sonuç, TS EN '
               '12464-1 korunmuş aydınlık düzeyi ve güç yoğunluğu (W/m²) ile karşılaştırılır; kamaşma '
               '(UGR) ve renk sadeliği (Ra) hedef değer olarak raporlanır, ışık şiddeti dağılımı '
               'hesaplanmaz.'),
    'formuller': [
        {'ad': 'Oda endeksi', 'ifade': 'k = (L · W) / (h_m · (L + W))',
         'aciklama': 'L, W mahal boyutları (m), h_m armatür ile çalışma düzlemi arası yükseklik (m).',
         'ornek': 'L = 6 m, W = 4 m, h_m = 2,2 m → k = 1,09'},
        {'ad': 'Kullanma faktörü', 'ifade': 'UF = UF_tablo(k) · [1 + 0,45·(ρ_t - 0,70) + 0,25·(ρ_d - 0,50)]',
         'aciklama': 'UF tablosu 0,70 tavan ve 0,50 duvar yansıması için verilir; diğer yansımalarda doğrusal düzeltme yapılır.',
         'ornek': 'k = 1,09 → UF ≈ 0,47 (ρ_t = 0,70, ρ_d = 0,50)'},
        {'ad': 'Armatür adedi', 'ifade': 'N = ⌈(E_hedef · A) / (Φ · UF · MF)⌉',
         'aciklama': 'Φ armatür ışık akısı (lm), MF bakım faktörü (0,8 tipik). Sonuç yukarı yuvarlanır.',
         'ornek': '500 · 24 / (3600 · 0,47 · 0,80) = 8,9 → N = 9'},
        {'ad': 'Sağlanan aydınlık düzeyi', 'ifade': 'E_s = (N · Φ · UF · MF) / A',
         'aciklama': 'Korunmuş değerdir; hedefin altında kalırsa armatür sayısı artırılır.',
         'ornek': '9 · 3600 · 0,47 · 0,80 / 24 = 507 lx ≥ 500 lx'},
        {'ad': 'Güç yoğunluğu', 'ifade': 'LPD = (N · P_a) / A   (W/m²)',
         'aciklama': 'P_a armatür gücü (W). Enerji verimliliği göstergesi olarak raporlanır.',
         'ornek': '9 · 36 / 24 = 13,5 W/m²'},
        {'ad': 'Yerleşim ızgarası', 'ifade': 'n_L ≈ ⌈√(N · L / W)⌉ ,  s ≈ L / n_L',
         'aciklama': 'Armatürler dikdörtgen ızgaraya eşit aralıkla dağıtılır; s ≈ 1,5·h_m üzerine çıkarsa düzgünlük bozulur.',
         'ornek': 'N = 9, L/W = 1,5 → 4 × 3 yerleşim, s ≈ 1,5 m'},
    ],
    'standartlar': [
        {'kod': 'TS EN 12464-1', 'ad': 'Işık ve aydınlatma - İç mekân çalışma yerleri',
         'kapsam': 'Korunmuş aydınlık düzeyi, UGR ve Ra hedefleri'},
        {'kod': 'TS EN 15193-1', 'ad': 'Binaların enerji performansı - Aydınlatma enerjisi (LENI)',
         'kapsam': 'Güç yoğunluğu göstergesi'},
        {'kod': 'TS EN 15232-1', 'ad': 'Bina otomasyonunun enerji etkisi',
         'kapsam': 'Aydınlatma kontrol sınıfları atfı'},
    ],
    'kaynaklar': [
        {'baslik': 'EN 12464-1:2021 - Light and lighting: Lighting of work places, indoor work places',
         'yayin': 'CEN', 'yil': '2021', 'yazar': 'CEN/TC 169'},
        {'baslik': 'CIE 097 - Maintenance of indoor electric lighting systems',
         'yayin': 'Commission Internationale de l\'Eclairage', 'yil': '2005', 'yazar': 'CIE'},
        {'baslik': 'The IESNA Lighting Handbook (10th edition) - lumen method and utilization factors',
         'yayin': 'IES', 'yil': '2011', 'yazar': 'IESNA'},
    ],
    'kullanim': [
        'Mahal boyutlarını, armatür gücünü ve ışık akısını girin.',
        'Kullanım amacına göre hedef aydınlık düzeyini (lx) seçin; EN 12464-1 tablosundan okunur.',
        'Montaj yüksekliği ve bakım faktörünü belirleyerek oda endeksini oluşturun.',
        'Armatür adedini, sağlanan aydınlık düzeyini ve güç yoğunluğunu sonuç tablosunda okuyun.',
        'Yerleşim ızgarasını tavandaki aksamla (menfez, kolon, sprinkler) çakışmayacak şekilde uyarlayın.',
    ],
    'ipuclari': [
        'Yüksek tavanlı mahallerde (depo, spor salonu) oda endeksi büyür; UF artar ve daha az armatür yeterli olur.',
        'Bakım faktörü düşürülürse ilk yatırım artar ama bakım aralığı uzar; ofis için 0,80, kirli ortam için 0,65 tipiktir.',
        'Armatür adedi hesabı tek başına yeterli değildir; kamaşma ve gölge kontrolü yerleşimle sağlanır.',
        'Aydınlatma gücü, ısı kazancı hesabında iç yük olarak ayrıca girilmelidir.',
    ],
    'notlar': [
        'Lümen yöntemi ortalama aydınlık düzeyi verir; noktasal (grid) hesap için üretici fotometrik verisi ve DIALux/Relux gerekir.',
        'UF tablosu tipik prizmatik/opak difüzörlü armatür için tanımlıdır; farklı optiklerde üretici tablosu kullanılmalıdır.',
        'UGR ve renk sadeliği bu sürümde hesaplanmaz; raporda hedef değer olarak gösterilir.',
        'Acil aydınlatma ve kaçış yolu aydınlatması TS EN 1838 kapsamında ayrı bir tasarım konusudur.',
    ],
},

}


# ---------------------------------------------------------------------------
# Tek modüle özel ekler
# ---------------------------------------------------------------------------
MODUL_EK = {}

MODUL_EK.update({
'isi-kaybi': {
    'baslik': 'Mahal ısı kaybı — hesap notları',
    'formuller': [
        {'ad': 'Komşu mahal düzeltmesi', 'ifade': 'f_k = (θ_int - θ_komşu) / (θ_int - θ_e)',
         'aciklama': 'Isıtılmayan hacme komşu elemanlarda sıcaklık farkı bu katsayı ile küçültülür; komşu sıcaklık mahal sıcaklığına eşitse kayıp sıfırdır.',
         'ornek': 'θ_int = 20 °C, θ_komşu = 12 °C, θ_e = -3 °C → f_k = 0,348'},
        {'ad': 'Isı geri kazanımlı havalandırma kaybı', 'ifade': 'Φ_V = ρ · c_p · V̇ · (θ_int - θ_e) · (1 - η)',
         'aciklama': 'η ısı geri kazanım verimidir (0–1); egzozdan geri alınan ısı havalandırma kaybını doğrudan azaltır.',
         'ornek': '1206 · 0,03 · 23 · (1 - 0,6) = 333 W'},
    ],
    'notlar': [
        'İletim kaybı her yapı elemanı için ayrı ΔT ile hesaplanır; tek mahal içinde farklı yön ve komşuluk varsa satır bazlı hesap kullanılır.',
        'Havalandırma kaybında infiltrasyon ile hijyenik minimum debiden büyük olanı esas alınır (TS EN 12831-1).',
        'Zemine oturan döşemede dış hava sıcaklığı yerine toprak sıcaklığı kullanılır (TS EN ISO 13370).',
        'Başarılı hesap, mahal girdilerini projedeki mahal listesine yazar; sonraki açılışta mahal seçimi korunur.',
    ],
},
'isi-kazanci': {
    'baslik': 'Isı kazancı — hesap notları',
    'formuller': [
        {'ad': 'Sol-hava sıcaklığı', 'ifade': 'T_sol = T_o + α · I / h_o - ε · ΔR / h_o',
         'aciklama': 'α yutuculuk (0,6–0,9), h_o dış yüzey ısı taşınım katsayısı (≈ 20 W/m²K), I yüzeye gelen ışınımdır.',
         'ornek': '32 + 0,7 · 700 / 20 - 0 = 56,5 °C'}, 
        {'ad': 'Karışım entalpisi', 'ifade': 'h_mix = x · h_dış + (1 - x) · h_iç',
         'aciklama': 'Karışım havasında taze hava oranı x ile iki noktanın entalpisi arasında doğrusal geçiş yapılır.',
         'ornek': 'x = 0,3 · 78 + 0,7 · 58 = 64 kJ/kg'},
        {'ad': 'Duyulur ısı oranı', 'ifade': 'SHR = Q_duyulur / (Q_duyulur + Q_gizli)',
         'aciklama': 'Cihaz ve batarya seçiminde duyulur/gizli oranı, seçilen ekipmanın SHR değeriyle uyumlu olmalıdır.',
         'ornek': 'Q_duyulur = 7,8 kW, Q_toplam = 10 kW → SHR = 0,78'},
    ],
    'notlar': [
        'Radyant zaman serisi katsayıları yapı ağırlığına göre seçilir; hafif yapıda pik yük daha erken saatte oluşur.',
        'Güneş kazancında cam alanı toplam pencere alanıdır; çerçeve ve gölgeleme etkisi SHGC içinde birleştirilir.',
        'İç yüklerde eşzamanlılık faktörü kullanılmazsa pik yük gereğinden büyük çıkar; kullanım senaryosu proje künyesinden gelir.',
        'Saatlik seri ve pik saat, cihaz kapasitesi ile VRF kapasite düzeltmesinde doğrudan kullanılır.',
    ],
},
'hava-hesapla_v6': {
    'baslik': 'Kanal ağı — hesap notları',
    'formuller': [
        {'ad': 'Kritik hat basıncı', 'ifade': 'Δp_sistem = max(Σ Δp_i) + Δp_cihaz',
         'aciklama': 'Kaynaktan en uzak/en elverişsiz menfeze kadar birikimli kayıp esas alınır; diğer hatlar denge damperiyle ayarlanır.',
         'ornek': 'Kritik hat 420 Pa + filtre/batarya 180 Pa = 600 Pa'},
        {'ad': 'Sızdırmazlık payı', 'ifade': 'V̇_tasarım = V̇_ihtiyaç · (1 + k_kaçak)',
         'aciklama': 'k_kaçak kanal sızdırmazlık sınıfına göre yaklaşık %2–10 aralığındadır (DW/144, TS EN 12237).',
         'ornek': '2.000 m³/h · 1,05 = 2.100 m³/h'},
    ],
    'notlar': [
        'Dikdörtgen kesitte eşdeğer çap sürtünme kaybı için, hidrolik çap hız–debi dönüşümü için kullanılır.',
        'Kayıtlı X/Y/Z koordinatları 3B şematik görünümü üretir; bu görünüm ölçekli CAD uygulama çizimi değildir.',
        'Basınç ve ses alanları hesap sonrası dolar; tasarım değiştiğinde önceki sonuç geçersiz sayılır ve arayüz bunu bildirir.',
        'Döngü içeren güzergâhlar reddedilir; dal bağlantıları kaynak bölüm numarasıyla tanımlanır.',
    ],
},
'hava-kanal_boyutlandir': {
    'baslik': 'Kanal boyutlandırma — hesap notları',
    'formuller': [
        {'ad': 'Hız sınırına göre kesit', 'ifade': 'A = V̇ / v',
         'aciklama': 'Seçilen tasarım hızı kesit alanını belirler; dikdörtgen kesitte en/boy oranı ayrıca sınırlandırılır.',
         'ornek': '0,5 m³/s / 6 m/s = 0,083 m² → 500 × 200 mm'},
        {'ad': 'Eşit sürtünme yöntemi', 'ifade': 'R = Δp / L   (Pa/m)',
         'aciklama': 'Ana hat boyunca sabit birim boy kaybı hedeflenir; kol debileri bu R değeriyle boyutlandırılır.',
         'ornek': 'R = 1,0 Pa/m hedefiyle 12 m kol → 12 Pa sürtünme'},
    ],
    'notlar': [
        'Konutlarda 3–5 m/s, ana kanallarda 6–8 m/s hız aralığı hem sesi hem kaybı dengeler.',
        'Menfez çıkışında 2–3 m/s üzerine çıkıldığında üfleme sesi belirgin artar.',
        'En-boy oranı 1:3’ü aştığında sürtünme ve gövde titreşimi artar; gerekiyorsa çift kanal veya yuvarlak kesit kullanılır.',
    ],
},
'hava-fan_sec': {
    'baslik': 'Fan seçimi — hesap notları',
    'formuller': [
        {'ad': 'Fan yasaları', 'ifade': 'Q ∝ n   ;   Δp ∝ n²   ;   P ∝ n³',
         'aciklama': 'Devir değişimiyle debi doğrusal, basınç karesiyle, güç küpüyle değişir; VFD ile debi kısma önemli enerji tasarrufu sağlar.',
         'ornek': 'Devir %80’e inerse güç 0,8³ = 0,51 → %49'},
        {'ad': 'Çalışma noktası', 'ifade': 'Δp_fan(Q) = Δp_sistem(Q)',
         'aciklama': 'Fan eğrisi ile sistem karakteristiğinin kesişimi gerçek debi ve basıncı verir; katalog eğrisi kullanılmalıdır.',
         'ornek': 'Kesişim: 2.100 m³/h · 600 Pa · %72 verim'},
    ],
    'notlar': [
        'Fan seçiminde filtre kirlenmiş basıncı, susturucu ve damper kayıpları toplam basınca eklenir.',
        'Kayış-kasnak ve motor verimi ayrıca hesaba katılır; mil gücü ile elektrik gücü aynı değildir.',
        'Fan eğrisi üzerinde çalışma noktası verim tepesinin solunda kalırsa debi kararsızlığı (pompalama) görülebilir.',
    ],
},
})

MODUL_EK.update({
'hava-menfez_sec': {
    'baslik': 'Menfez seçimi — hesap notları',
    'formuller': [
        {'ad': 'Menfez debisi', 'ifade': 'q = A_ef · v_ef',
         'aciklama': 'A_ef efektif (serbest) alandır; katalogda verilen net alan ile brüt alan karıştırılmamalıdır.',
         'ornek': '0,045 m² · 3 m/s = 0,135 m³/s = 486 m³/h'},
        {'ad': 'Yaklaşık atış mesafesi', 'ifade': 'L ≈ k · v_0 · √A_0',
         'aciklama': 'k menfez tipine ve kanat açısına göre katalogdan alınır; son hız 0,25 m/s varsayımıyla değerlendirilir.',
         'ornek': 'k = 1,8 · 3 · √0,045 ≈ 1,14 m'},
    ],
    'notlar': [
        'Konfor bölgesinde hava hızı ısıtma için 0,15–0,20 m/s, soğutma için 0,25 m/s altında tutulmalıdır (ASHRAE 55).',
        'Ses gücü seviyesi debi ile artar; mahal tipine göre NC/RC hedefi seçilir ve basınç kaybı bu hedefle birlikte değerlendirilir.',
        'Kayıtlı firma katalogları seçim listesine eklenir; ölçü ve debi sınırları dışındaki istekler reddedilir.',
        'Tavan yüksekliği ve atış yönü, ısıtma ve soğutma mevsimi için ayrı ayrı kontrol edilir.',
    ],
},
'hava-psikrometri': {
    'baslik': 'Psikrometri — hesap notları',
    'formuller': [
        {'ad': 'Nemli hava entalpisi', 'ifade': 'h = 1,006 · t + w · (2.501 + 1,86 · t)',
         'aciklama': 't kuru termometre sıcaklığı (°C), w mutlak nem (kg/kg) alınır; sonuç kJ/kg kuru havadır.',
         'ornek': 't = 24 °C, w = 0,0095 → h ≈ 49,7 kJ/kg'},
        {'ad': 'Yaklaşık çiy noktası', 'ifade': 't_dp ≈ t - (100 - RH) / 5',
         'aciklama': 'Hızlı ön kontrolde kullanılır; kesin değer için Magnus/Tetens denklemi veya tablo kullanılmalıdır.',
         'ornek': 't = 24 °C, RH = %50 → t_dp ≈ 14 °C'},
        {'ad': 'Yoğuşma kontrolü', 'ifade': 'θ_yüzey ≥ t_dp   (yoğuşma yok)',
         'aciklama': 'Soğuk yüzey sıcaklığı çiy noktasının altına inerse yüzeyde yoğuşma başlar.',
         'ornek': 'θ_yüzey = 16 °C > t_dp = 14 °C → yoğuşma yok'},
    ],
    'notlar': [
        'Hesap deniz seviyesi basıncı 101,325 kPa varsayar; rakım girildiğinde doygunluk basıncı düzeltilir.',
        'Karışım noktası iki hava durumu arasında kütle oranıyla doğrusal bulunur; entalpi ve nem aynı oranla değişir.',
        'Serpantin çıkışındaki %90–95 bağıl nem (bypass faktörü) cihaz seçiminde dikkate alınır.',
    ],
},
'hava-basinclandirma_merdiven': {
    'baslik': 'Merdiven basınçlandırma — hesap notları',
    'formuller': [
        {'ad': 'Kaçak debisi', 'ifade': 'V̇_kaçak = A_kaçak · √(2 · Δp / ρ)',
         'aciklama': 'Kapı ve pencere aralıklarındaki toplam kaçak alanı üzerinden basınç farkına bağlı sızıntı hesaplanır.',
         'ornek': 'A_kaçak = 0,02 m², Δp = 50 Pa → 0,116 m³/s ≈ 418 m³/h'},
        {'ad': 'Kapı açma kuvveti', 'ifade': 'F ≤ 100 N',
         'aciklama': 'Kapı genişliği ve basınç farkına göre hesaplanan kuvvet sınırı aşmamalıdır (TS EN 12101-6).',
         'ornek': 'Δp = 50 Pa, genişlik 1,0 m → F ≈ 55 N (kabul)'},
    ],
    'notlar': [
        'Kapalı kapı durumunda 50 Pa, kapı geçiş anında kapı kesitinde 1 m/s üst sınırı kontrol edilir.',
        'Kaçış kapısı açıldığında basınç düşer; standartta tanımlı çok kapılı senaryolar ayrı ayrı çözülür.',
        'Basınçlandırma fanı ve kanalı, yangın süresi boyunca çalışacak şekilde (dayanım ve besleme) seçilir.',
    ],
},
})

MODUL_EK.update({
'hava-basinclandirma_asansor': {
    'baslik': 'Asansör kuyusu basınçlandırma — hesap notları',
    'formuller': [
        {'ad': 'Tasarım basınç farkı', 'ifade': 'Δp = 50 Pa (kapalı kabin)',
         'aciklama': 'Kuyu ile kat koridoru arasındaki basınç farkı, duman sızmasını önleyecek seviyede tutulur.',
         'ornek': '50 Pa hedefi ±10 Pa toleransla kontrol edilir'},
        {'ad': 'Kuyu kaçak debisi', 'ifade': 'V̇ = A_kaçak · √(2 · Δp / ρ)',
         'aciklama': 'Kuyu kapıları ve kabin boşlukları toplam kaçak alanı üzerinden hesaplanır.',
         'ornek': 'A_kaçak = 0,03 m² → 627 m³/h'},
    ],
    'notlar': [
        'Piston etkisi nedeniyle yüksek kuyularda üst ve alt bölgede farklı basınçlar oluşur; tek nokta ölçümü yeterli değildir.',
        'Basınç tahliye damperi, aşırı basınçta kapı kuvvetini sınırlamak için kullanılır.',
        'Kabin içinde pozitif basınç, kapı açıldığında duman girişini engelleyecek şekilde doğrulanır.',
    ],
},
'hava-otopark_havalandirma': {
    'baslik': 'Otopark havalandırma — hesap notları',
    'formuller': [
        {'ad': 'CO seyreltme debisi', 'ifade': 'V̇ = G_CO / (C_hedef - C_dış)',
         'aciklama': 'G_CO araç trafiğine göre CO üretimi, C_hedef mahal sınır değeridir.',
         'ornek': 'G = 0,012 m³/s, C_hedef = 30 ppm → 1.440 m³/h'},
        {'ad': 'Jet fan itkisi', 'ifade': 'F = ṁ · Δv',
         'aciklama': 'Jet fan, kanalsız çözümde hava kütlesine itki uygulayarak yönlendirilmiş hava akışı oluşturur.',
         'ornek': 'ṁ = 2,4 kg/s, Δv = 12 m/s → F = 28,8 N'},
    ],
    'notlar': [
        'CO sensörü ile kademeli çalışma, sürekli tam kapasite çalışmaya göre belirgin enerji tasarrufu sağlar.',
        'Yangın senaryosunda %100 taze hava ve duman tahliye moduna geçilir; jet fan yönü bu modda ayrıca projelendirilir.',
        'Besleme ve egzoz menfezlerinin konumu kısa devre akışı önleyecek şekilde seçilir.',
    ],
},
'hava-duman_kontrolu': {
    'baslik': 'Duman kontrolü — hesap notları',
    'formuller': [
        {'ad': 'Duman tabakası debisi', 'ifade': 'V̇_duman = A_taban · v_duman',
         'aciklama': 'Tasarım yangın alanı üzerinden duman tabakasını belirli bir hızda çekmek için gereken debidir.',
         'ornek': 'A = 300 m², v = 0,05 m/s → 15 m³/s'},
        {'ad': 'Baca etkisi (kaldırma)', 'ifade': 'Δp = (ρ_soğuk - ρ_sıcak) · g · h',
         'aciklama': 'Sıcak duman ile çevre havası arasındaki yoğunluk farkı düşey akışı sürükler.',
         'ornek': '(1,2 - 0,9) · 9,81 · 6 ≈ 17,7 Pa'},
    ],
    'notlar': [
        'Tasarım yangını büyüklüğü ve duman yayılım senaryosu projeye özeldir; standart değerler yalnızca başlangıç kabulüdür.',
        'Duman perdesi, besleme ve egzoz dengesi birlikte değerlendirilir; tek başına debi hesabı yeterli değildir.',
        'Basınçlandırılmış kaçış yolları ile duman tahliye sistemi arasındaki basınç dengesi doğrulanmalıdır.',
    ],
},
})

MODUL_EK.update({
'kazan': {
    'baslik': 'Kazan seçimi — hesap notları',
    'formuller': [
        {'ad': 'Yakıt tüketimi', 'ifade': 'B = Q_k / (η · H_u)',
         'aciklama': 'H_u yakıtın alt ısıl değeridir; yoğuşmalı kazanda gizli ısı geri kazanıldığı için η birden büyük görünebilir.',
         'ornek': 'Q_k = 120 kW, η = 1,05, H_u = 9,6 kWh/m³ → 11,9 m³/h'},
        {'ad': 'Kaskad kademesi', 'ifade': 'n_çalışan = min( N , ceil(Q_ihtiyaç / Q_birim) )',
         'aciklama': 'Kaskadda ihtiyaç kadar kazan devreye alınır; bir kazan yedek (N+1) bırakılması işletme güvenliği sağlar.',
         'ornek': '3 × 50 kW, ihtiyaç 80 kW → 2 kazan çalışır (%80 modülasyon)'},
    ],
    'notlar': [
        'Kaskad hidrolik bağlantısı ters dönüş (reverse-return) veya hidrolik denge kabı ile yapılmalıdır; aksi halde ilk kazan fazla yüklenir.',
        'Yoğuşmalı kazanda dönüş suyu 55 °C altına indikçe gizli ısı geri kazanımı artar; düşük sıcaklık tasarımı tercih edilmelidir.',
        'Baca gazı sıcaklığı ve CO₂/O₂ oranı verimi doğrudan etkiler; baca kesiti kazan tipine göre (TS EN 13384-1) hesaplanır.',
        'Kazan girişinde gaz basınç regülatörü ve gaz kaçak kontrolü zorunludur (TS EN 1775).',
    ],
},
'radyator': {
    'baslik': 'Radyatör seçimi — hesap notları',
    'formuller': [
        {'ad': 'Sıcaklık düzeltmesi (EN 442)', 'ifade': 'Q = Q_anma · (ΔT_lm / ΔT_anma)^n',
         'aciklama': 'ΔT_lm = (t_g + t_d)/2 - t_i; n üretici kataloğundan alınır (panel radyatörde ≈ 1,3).',
         'ornek': '75/65/20 anma, 55/45/20 işletme → ΔT_lm = 30 °C, düzeltme (30/50)^1,3 = 0,50'},
        {'ad': 'Kütlesel debi', 'ifade': 'ṁ = Q / (c_p · (t_g - t_d))',
         'aciklama': 'Radyatör debisi, seçilen ΔT ve kapasiteye göre belirlenir; vana K_v değeri bu debiye göre seçilir.',
         'ornek': '1,5 kW / (4,18 · 10) = 0,036 kg/s ≈ 129 kg/h'},
    ],
    'notlar': [
        'Düşük sıcaklıkta (55/45) çalışan sistemlerde aynı kapasite için daha büyük radyatör gerekir; seçim bu işletme rejimine göre yapılmalıdır.',
        'Panel radyatörlerde alt bağlantı ile üst bağlantı arasında kapasite farkı vardır; katalog düzeltme faktörleri uygulanır.',
        'Termostatik radyatör vanası ve dinamik denge vanası birlikte kullanıldığında hidrolik denge sağlanır.',
        'Aynı odadaki radyatörler seri değil paralel bağlanır; aksi halde son radyatör soğuk kalır.',
    ],
},
'genlesme': {
    'baslik': 'Genleşme tankı — hesap notları',
    'formuller': [
        {'ad': 'Ön basınç', 'ifade': 'p_0 = H / 10 + 0,3 bar',
         'aciklama': 'H sistemin en yüksek noktasına olan statik yüksekliktir (m); 0,3 bar emniyet payıdır.',
         'ornek': 'H = 15 m → p_0 = 1,8 bar'},
        {'ad': 'Emniyet basıncı sınırı', 'ifade': 'p_e ≤ p_ventil - 0,5 bar',
         'aciklama': 'Tank ön basıncı ve nihai basınç, emniyet ventili açma basıncının en az 0,5 bar altında kalmalıdır.',
         'ornek': 'Ventil 3 bar → p_e ≤ 2,5 bar'},
        {'ad': 'Faydalı hacim', 'ifade': 'V_n = (V_s · n) / (1 - p_0 / p_e)',
         'aciklama': 'n genleşme katsayısıdır (su için 10–90 °C aralığında ≈ 0,0359); antifriz oranı arttıkça büyür.',
         'ornek': 'V_s = 600 L → V_n ≈ 55 L'},
    ],
    'notlar': [
        'Ön basınç, sistemin en yüksek noktasındaki statik basıncın üzerinde olmalıdır; aksi halde üst noktalarda vakum oluşur.',
        'Antifriz karışımı genleşme katsayısını ve ısı taşıma kapasitesini değiştirir; tank hacmi buna göre büyütülür.',
        'Membran tank ön basıncı yıllık bakımda kontrol edilir; su tarafındaki basınç ile karıştırılmamalıdır.',
        'Sistem su hacmi, boru iç hacmi + kazan + batarya + radyatör hacimlerinin toplamıdır.',
    ],
},
'boru': {
    'baslik': 'Boru çapı — hesap notları',
    'formuller': [
        {'ad': 'Kütlesel debi', 'ifade': 'ṁ = Q / (c_p · ΔT)',
         'aciklama': 'Kapasite ve tasarım sıcaklık farkından debi bulunur; su için c_p ≈ 4,18 kJ/kgK.',
         'ornek': '40 kW / (4,18 · 15) = 0,638 kg/s'},
        {'ad': 'Hız', 'ifade': 'v = V̇ / (π · D_i² / 4)',
         'aciklama': 'İç çaptan hız hesaplanır; hız sınırı ses ve erozyon açısından kontrol edilir.',
         'ornek': 'V̇ = 0,00064 m³/s, D_i = 0,026 m → v = 1,2 m/s'},
        {'ad': 'Birim boy kaybı (Darcy-Weisbach)', 'ifade': 'R = f · (1 / D_i) · (ρ · v² / 2)',
         'aciklama': 'f sürtünme katsayısıdır (Colebrook); plastik boruda pürüzlülük küçük olduğu için kayıp düşer.',
         'ornek': 'f = 0,024, D = 0,026 m, v = 1,2 m/s → R ≈ 665 Pa/m'},
    ],
    'notlar': [
        'Isıtma devrelerinde 0,5–1,5 m/s hız ve 100–300 Pa/m birim kayıp hedefi dengeli bir tasarım verir.',
        'Yerel kayıplar (dirsek, vana, kol) ζ katsayılarıyla eklenir; varsayılan tablo yalnızca ön boyutlandırma içindir.',
        'Paralel devrelerde pompa en elverişsiz devreye göre seçilir, diğer devreler denge vanalarıyla ayarlanır.',
        'PPR-C boruda sıcaklık ve basınç birlikte düşürülür; kapasite tablosu işletme sıcaklığına göre okunmalıdır.',
    ],
},
})

MODUL_EK.update({
'dogalgaz': {
    'baslik': 'Doğalgaz hattı — hesap notları',
    'formuller': [
        {'ad': 'Gaz debisi', 'ifade': 'Q_gaz = Q_k / H_u',
         'aciklama': 'Cihaz kapasitesi, alt ısıl değere bölünerek hacimsel debi bulunur; doğalgaz için H_u ≈ 9,6 kWh/m³.',
         'ornek': '60 kW / 9,6 = 6,25 m³/h'},
        {'ad': 'Eşdeğer uzunluk', 'ifade': 'L_eş = L + Σ ζ_i · (D / λ)',
         'aciklama': 'Yerel kayıplar eşdeğer boru uzunluğuna çevrilerek Renouard hesabında toplam uzunluk olarak kullanılır.',
         'ornek': 'L = 20 m + 6 dirsek ≈ 24 m'},
    ],
    'notlar': [
        'Hesap TS EN 1775 ve dağıtım şirketi şartnamesine göre yapılır; iç tesisat ile servis hattı sorumluluk sınırı ayrıdır.',
        'Sayaç kapasitesi tasarım debisinin üzerinde seçilir (G4 ≈ 6 m³/h, G6 ≈ 10 m³/h); sayaç tipi debiye göre belirlenir.',
        'Gaz hattı ile elektrik tesisatı, baca ve havalandırma arasındaki mesafe kuralları uygulanır.',
        'Hatta gaz kaçak testi için hava ile basınçlandırma yapılır; sonuç raporda ayrıca belgelenir.',
    ],
},
'boyler': {
    'baslik': 'Boyler / sıcak su deposu — hesap notları',
    'formuller': [
        {'ad': 'Depo hacmi', 'ifade': 'V = Q_pik · t_tepe / (ρ · c_p · ΔT)',
         'aciklama': 'Pik çekim süresi ve kullanılabilir sıcak su sıcaklık farkına göre depolama hacmi belirlenir.',
         'ornek': 'Q_pik = 80 kW, t = 0,5 h → V ≈ 830 L'},
        {'ad': 'Sirkülasyon debisi', 'ifade': 'V̇ = Q / (ρ · c_p · (t_g - t_d))',
         'aciklama': 'Serpantin veya plakalı eşanjör devresinin debisi, seçilen sıcaklık farkına göre bulunur.',
         'ornek': '80 kW, ΔT = 20 K → 3,4 m³/h'},
    ],
    'notlar': [
        'Pik debi (DIN 4708 / TS 1258) ile sürekli güç ayrı seçilir; depo pik talebi, serpantin sürekli yükü karşılar.',
        'Lejyonella riski için depo sıcaklığı 60 °C, dağıtımda 55 °C altına düşmemelidir; dönüş hattı sirkülasyonu sürekli olmalıdır.',
        'Boyler ile kazan arasındaki hidrolik ayrım ve emniyet grubu (genleşme, emniyet ventili, çek valf) doğru sıralanmalıdır.',
        'Katı yakıt veya ısı pompası kaynağında boyler serpantin alanı düşük sıcaklıkta büyütülmelidir.',
    ],
},
'baca': {
    'baslik': 'Baca hesabı — hesap notları',
    'formuller': [
        {'ad': 'Çekiş basıncı', 'ifade': 'Δp_ç = (ρ_hava - ρ_gaz) · g · H',
         'aciklama': 'Baca yüksekliği ve gaz sıcaklığı doğal çekişi belirler; gaz soğudukça çekiş azalır.',
         'ornek': '(1,20 - 0,85) · 9,81 · 8 ≈ 27,5 Pa'},
        {'ad': 'Sürtünme kaybı', 'ifade': 'Δp_kayıp = (λ · H / D + Σ ζ) · (ρ_gaz · v² / 2)',
         'aciklama': 'Baca kesiti küçüldükçe hız ve kayıp artar; doğal çekişli sistemde toplam kayıp çekişi aşmamalıdır.',
         'ornek': 'λ = 0,04, H/D = 40, v = 3 m/s → ≈ 21 Pa'},
    ],
    'notlar': [
        'TS EN 13384-1 hesabında gaz sıcaklığı baca boyunca soğur; soğuma ve baca malzemesi ısı iletkenliği hesaba katılır.',
        'Yoğuşmalı kazanda baca malzemesi (PPS/PP) ve kondens tahliyesi ayrıca değerlendirilir; ortak baca kullanılamaz.',
        'Baca tepesi, çatı ve komşu yapı yüksekliğine göre konumlandırılır; geri akış (downwash) önlenmelidir.',
        'Yatay baca uzunluğu sınırlandırılır; düşey mesafe toplam direnci azaltır.',
    ],
},
'isi-pompasi': {
    'baslik': 'Isı pompası — hesap notları',
    'formuller': [
        {'ad': 'Isıtma COP', 'ifade': 'COP = Q_ısıtma / P_elektrik',
         'aciklama': 'Anlık verim göstergesidir; mevsimsel değerlendirme için SCOP/SPF kullanılır.',
         'ornek': '12 kW ısıtma / 3 kW elektrik = COP 4,0'},
        {'ad': 'Bivalent nokta', 'ifade': 'Q_hp(θ_e) = Q_bina(θ_e)',
         'aciklama': 'Isı pompası kapasitesinin bina yükünü karşıladığı dış sıcaklık; altında ek ısıtıcı devreye girer.',
         'ornek': 'θ_e = -2 °C altında 3 kW elektrikli ısıtıcı devreye girer'},
        {'ad': 'Kaynak sıcaklığı etkisi', 'ifade': 'COP ≈ η_Carnot · T_kond / (T_kond - T_kaynak)',
         'aciklama': 'Kondensasyon ve kaynak sıcaklığı farkı küçüldükçe verim artar; düşük sıcaklık ısıtma sistemleri bu nedenle tercih edilir.',
         'ornek': 'T_kond = 35 °C, T_kaynak = 5 °C → teorik COP ≈ 10, gerçek ≈ 4'},
    ],
    'notlar': [
        'Hava kaynaklı ısı pompasında dış sıcaklık düştükçe kapasite azalır, defrost döngüsü mevsimsel verimi düşürür.',
        'Toprak kaynaklı sistemde toprak ısı değiştirici uzunluğu toprak iletkenliği ve yıllık enerji çekimine göre belirlenir.',
        'Isıtma sisteminin düşük sıcaklıkta (35–45 °C) çalışması COP’u belirgin biçimde artırır; radyatör seçimi buna göre yapılmalıdır.',
        'Sıcak su hazırlığında boyler serpantini ve depolama hacmi ısı pompası kapasitesine göre boyutlandırılır.',
    ],
},
})

MODUL_EK.update({
'ahu-hucre': {
    'baslik': 'AHU hücre tasarımı — hesap notları',
    'formuller': [
        {'ad': 'Toplam basınç kaybı', 'ifade': 'Δp_toplam = Σ Δp_hücre + Δp_filtre(kirlenmiş)',
         'aciklama': 'Fan seçimi temiz filtreye göre değil, kirlenmiş filtre basıncına göre yapılır.',
         'ornek': 'Filtre 180 Pa + batarya 90 Pa + susturucu 40 Pa = 310 Pa'},
        {'ad': 'Batarya yüzey hızı', 'ifade': 'v_yüzey = V̇ / A_batarya',
         'aciklama': 'Yüzey hızı arttıkça ısı transferi iyileşir ancak damla sürüklenmesi ve basınç kaybı artar; soğutucuda 2,5 m/s sınırı yaygındır.',
         'ornek': '2,2 m³/s / 1,4 m² = 1,57 m/s'},
    ],
    'notlar': [
        'Hücre sırası: filtre → ısıtıcı/soğutucu → nemlendirici → fan → susturucu; damla tutucu soğutucudan hemen sonra gelir.',
        'Hijyenik uygulamada hücre içi erişim, drenaj eğimi ve yüzey temizliği VDI 6022 kapsamında değerlendirilir.',
        'Hücre kesiti kanal hızıyla değil yüzey hızıyla boyutlandırılır; sessiz çalışma için geniş kesit tercih edilir.',
        'Nemlendirici tipi (buharlı, sulu) seçimi su kalitesi ve hijyen gerekliliklerine göre yapılır.',
    ],
},
'vrf-tasarim': {
    'baslik': 'VRF tasarımı — hesap notları',
    'formuller': [
        {'ad': 'Kombinasyon oranı', 'ifade': 'OR = Σ Q_iç / Q_dış',
         'aciklama': 'İç üniteler toplam kapasitesinin dış ünite kapasitesine oranı; üretici aralığı genellikle %50–130.',
         'ornek': 'Σ Q_iç = 78 kW, Q_dış = 65 kW → OR = %120'},
        {'ad': 'Ek soğutucu şarjı', 'ifade': 'W_ek = Σ (L · g_sıvı) - W_fabrika',
         'aciklama': 'Sıvı hattı uzunluğu ve çapa göre metre başına şarj değeri kullanılır; fabrika şarjı düşülür.',
         'ornek': '95 m · 0,06 kg/m = 5,7 kg - 3,0 kg = 2,7 kg'},
        {'ad': 'Düzeltilmiş kapasite', 'ifade': 'Q_ef = Q_anma · f_T · f_L · f_OR',
         'aciklama': 'Dış sıcaklık, boru uzunluğu/yükseklik farkı ve kombinasyon oranı düzeltme faktörleri katalogdan alınır.',
         'ornek': '65 kW · 0,92 · 0,95 · 0,98 = 55,7 kW'},
    ],
    'notlar': [
        'İlk refnet sonrası çaplar üretici tablosuna göre düşürülür; rastgele çap küçültme kapasite kaybı ve ses yaratır.',
        'Yağ dönüşü için minimum yatay/dikey mesafe, yağ tutucu ve ters sifon kuralları uygulanır.',
        'İç ünite yükseklik farkı ve toplam boru uzunluğu üretici sınırlarını aşarsa sistem çalışmaz; tasarım baştan revize edilir.',
        'Kombinasyon oranı sınır dışına çıkarsa kapasite ve ses değerleri üreticiden doğrulanmalıdır.',
    ],
},
'enerji': {
    'baslik': 'Enerji ve EKB — hesap notları',
    'formuller': [
        {'ad': 'Aylık enerji', 'ifade': 'E_ay = Σ_gün (Q_gün / η_sistem)',
         'aciklama': 'Isıtma/soğutma yükü sistem verimine bölünerek taşıyıcı bazında tüketim bulunur.',
         'ornek': '1.200 kWh / 0,92 = 1.304 kWh'},
        {'ad': 'Enerji kimlik belgesi göstergesi', 'ifade': 'EKB = E_toplam / A_kullanım',
         'aciklama': 'Yıllık tüketimin kullanım alanına oranıdır; sınıf aralıkları yönetmelikte tanımlıdır.',
         'ornek': '96.000 kWh / 1.200 m² = 80 kWh/m²yıl'},
    ],
    'notlar': [
        'Enerji hesabı proje künyesindeki U kütüphanesi ve mahal listesini kullanır; eksik U kategorileri varsayılanla hesaplanır ve arayüzde bildirilir.',
        'Sistem verimleri (SCOP, kazan η, COP) proje künyesinden alınır; değiştirilirse sonuç yeniden üretilmelidir.',
        'Yenilenebilir oran hesabında PV üretimi ve ısı pompası kaynak enerjisi ayrı ayrı raporlanır.',
        'Sonuçlar referans bina karşılaştırmasıyla birlikte sunulur; tek başına tüketim değeri sınıf göstergesi değildir.',
    ],
},
})

MODUL_EK.update({
'enerji-saatlik': {
    'baslik': '8760 saatlik enerji — hesap notları',
    'formuller': [
        {'ad': 'Yıllık toplam', 'ifade': 'E_yıl = Σ_{t=1}^{8760} P_t · Δt',
         'aciklama': 'Saatlik güç serisinin yıllık integralidir; Δt = 1 h alınır, kısmi yük saatleri ayrıca modellenir.',
         'ornek': 'Σ 4.385 kWh ısıtma + 1.960 kWh soğutma'},
        {'ad': 'Pik talep saati', 'ifade': 't_pik = argmax P_t',
         'aciklama': 'Yıl içindeki en yüksek güç saati; cihaz kapasitesi ve elektrik bağlantı gücü bu değere göre doğrulanır.',
         'ornek': 'Ocak 09:00 → 52,4 kW'},
    ],
    'notlar': [
        'Saatlik profil 8760 satır CSV olarak indirilebilir; grafik, tablo ve CSV aynı seriden üretilir.',
        'Pik ısıtma ve pik soğutma saatleri farklıdır; iki rejim için ayrı cihaz kapasitesi doğrulaması yapılır.',
        'Profil iklim verisi ve kullanım senaryosuna bağlıdır; senaryo değiştiğinde önceki sonuç geçersiz sayılır.',
    ],
},
'kesif': {
    'baslik': 'Keşif ve metraj — hesap notları',
    'formuller': [
        {'ad': 'Keşif bedeli', 'ifade': 'T = Σ (miktar_i · birim_fiyat_i)',
         'aciklama': 'Pursantaj ağacındaki her kalem miktar ile birim fiyatın çarpımıyla toplanır; grup toplamları alt kalemlerden gelir.',
         'ornek': '24 m Ø50 boru · 180 TL/m = 4.320 TL'},
        {'ad': 'KDV dahil toplam', 'ifade': 'T_kdv = T · (1 + oran)',
         'aciklama': 'KDV oranı kalem bazında farklı olabilir; toplam, kalem bazlı KDV’lerin toplamıdır.',
         'ornek': '4.320 TL · 1,20 = 5.184 TL'},
    ],
    'notlar': [
        'Metraj hesaplardaki miktarlardan türetilir; miktarlar kullanıcı tarafından doğrulanmadan teklif olarak kullanılmamalıdır.',
        'Pursantaj ağacında üst ID/yol hiyerarşisi korunur ve aynı poz numarası tekrar ettiğinde uyarı üretilir.',
        'Birim fiyat kütüphanesi proje bazında saklanır; fiyat güncellemesi eski teklifleri değiştirmez.',
    ],
},
'sihhi_motoru-hidrofor_hesapla': {
    'baslik': 'Hidrofor — hesap notları',
    'formuller': [
        {'ad': 'Pompa basıncı', 'ifade': 'H = H_st + H_kayıp + H_çıkış',
         'aciklama': 'Statik yükseklik, boru kaybı ve en üstteki armatürün çalışma basıncı toplanır.',
         'ornek': '32 m + 6 m + 5 m = 43 m'},
        {'ad': 'Depolama hacmi', 'ifade': 'V = Q_pik · t_depolama',
         'aciklama': 'Şebeke kesintisi veya pik çekim süresine göre depo hacmi belirlenir; yangın deposu ayrıca eklenir.',
         'ornek': '9 m³/h · 1,5 h = 13,5 m³'},
    ],
    'notlar': [
        'Frekans konvertörlü hidroforda kademe sayısı ve debi aralığı pik debiye göre seçilir; her kademe kendi eğrisinde çalışır.',
        'Temiz su deposu hacmi yangın deposu ile birlikte değerlendirilir; çek valf, seviye kontrolü ve taşma hattı unutulmamalıdır.',
        'Emme tarafında NPSH kontrolü yapılır; uzun emme hattı kavitasyon riskini artırır.',
    ],
},
})

MODUL_EK.update({
'yangin_motoru-sprinkler_hesapla': {
    'baslik': 'Sprinkler hidrolik hesabı — hesap notları',
    'formuller': [
        {'ad': 'Sprinkler debisi', 'ifade': 'q = K · √p',
         'aciklama': 'K sprinkler katsayısıdır (metrik: K=80 için 80 L/dk·bar^-0,5); p memedeki basınçtır (bar).',
         'ornek': 'K = 80, p = 1,2 bar → q = 87,6 L/dk'},
        {'ad': 'Tasarım alanı debisi', 'ifade': 'Q = ρ_d · A_tasarım',
         'aciklama': 'ρ_d tasarım yoğunluğu (mm/dk), A_tasarım aynı anda çalışan sprinkler alanıdır.',
         'ornek': '6 mm/dk · 144 m² = 864 L/dk'},
    ],
    'notlar': [
        'Tehlike sınıfı, tavan yüksekliği ve depolama tipi tasarım yoğunluğunu belirler; sınıf yanlış seçilirse tüm hidrolik hesap geçersiz olur.',
        'Hidrolik hesapta en elverişsiz alan ve en uzak sprinkler esas alınır; boru çapları düğüm noktası basınçlarına göre düşürülür.',
        'Pompa ve su deposu hacmi, yangın süresi (genellikle 60 dk) ile tasarım debisinin çarpımından bulunur.',
    ],
},
'havuz_motoru-havuz_nem_alma_hesapla': {
    'baslik': 'Havuz nem alma — hesap notları',
    'formuller': [
        {'ad': 'Buharlaşma gizli yükü', 'ifade': 'Q_gizli = ṁ_buhar · h_fg',
         'aciklama': 'Buharlaşan su kütlesi ile buharlaşma gizli ısısı (≈ 2.450 kJ/kg) çarpılır.',
         'ornek': '0,004 kg/s · 2.450 = 9,8 kW'},
        {'ad': 'Nem alma hava debisi', 'ifade': 'V̇ = ṁ_buhar / (ρ · (w_iç - w_üfleme))',
         'aciklama': 'Mahal nemi ile üfleme havası nemi arasındaki fark, gerekli hava debisini belirler.',
         'ornek': '0,004 / (1,2 · 0,004) = 0,83 m³/s ≈ 3.000 m³/h'},
    ],
    'notlar': [
        'Buharlaşma debisi yüzey alanı, su ve hava sıcaklığı farkı ile yüzeydeki hava hızına bağlıdır.',
        'Yüzey hava hızı 0,2 m/s üzerine çıktığında gizli yük hızla artar; üfleme menfezleri yüzeye doğrudan yönlendirilmemelidir.',
        'Nem alma cihazı kapasitesi yalnızca gizli yükü değil, mekânın duyulur yükünü de karşılayacak şekilde seçilir.',
        'Havuz suyu sıcaklığı ve mahal sıcaklığı arasındaki fark 2 K’yi aşarsa yoğuşma ve korozyon riski artar.',
    ],
},
'buhar_motoru-kondens_hesapla': {
    'baslik': 'Kondens hattı — hesap notları',
    'formuller': [
        {'ad': 'Flash buhar oranı', 'ifade': 'x = (h_f1 - h_f2) / h_fg2',
         'aciklama': 'Yüksek basınçlı kondensin alt basınca düşürülmesiyle açığa çıkan buhar oranıdır.',
         'ornek': 'h_f1 = 762, h_f2 = 419, h_fg2 = 2.257 → x = %15,2'},
        {'ad': 'Kondenstop kapasitesi', 'ifade': 'ṁ_k = Q / h_fg · k_emniyet',
         'aciklama': 'Kapasite, buhar gizli ısısı ve emniyet katsayısı (1,2–2,0) ile hesaplanır; seçim basınç farkına göre yapılır.',
         'ornek': '300 kW / 2.200 · 1,5 = 205 kg/h'},
    ],
    'notlar': [
        'Kondenstop seçiminde giriş-çıkış basınç farkı kullanılır; ters basınçta kapasite belirgin düşer.',
        'Flash buharı geri kazanım hattına alınarak enerji geri kazanılabilir; atmosfere bırakılması ısı kaybıdır.',
        'Kondens hattı eğimi, hava tahliyesi ve uygun kondens kapanı su darbesini önler.',
    ],
},
'hava-siginak_havalandirma': {
    'baslik': 'Sığınak havalandırma — hesap notları',
    'formuller': [
        {'ad': 'Taze hava debisi', 'ifade': 'V̇ = n · V',
         'aciklama': 'Sığınak tipine göre kişi başına veya hacim değişim sayısına göre hava debisi belirlenir.',
         'ornek': 'n = 0,5 h⁻¹, V = 240 m³ → 120 m³/h'},
        {'ad': 'Fazla basınç', 'ifade': 'Δp = p_iç - p_dış ≥ 50 Pa',
         'aciklama': 'Gaz sızmasını önlemek için sığınak içinde dış ortama göre pozitif basınç korunur.',
         'ornek': '60 Pa ölçüldü → kabul'},
    ],
    'notlar': [
        'Sığınak havalandırmasında filtre, fazla basınç ve duman emişi ayrı senaryolardır; ilgili yönetmelik ve TS EN 12101 birlikte değerlendirilir.',
        'Filtre kirlendikçe basınç kaybı artar; fan seçimi kirlenmiş filtreye göre yapılır.',
        'Havalandırma kesintisinde doğal havalandırma veya el ile çalıştırılabilen yedek sistem öngörülür.',
    ],
},
})

# MODUL_EK sonu


# ---------------------------------------------------------------------------
# Hesap modülü olmayan sekmeler (proje künyesi, raporlama, denetim ...)
# ---------------------------------------------------------------------------
ARACLAR = {}

ARACLAR.update({
0: {
    'baslik': 'Proje künyesi — çalışma yöntemi',
    'yontem': 'Künye, tüm hesapların ortak girdi katmanıdır. Proje tipi, iklim bölgesi, kullanım profili ve U değeri kütüphanesi burada tanımlanır; ısı kaybı, enerji ve denetim ekranları aynı künyeyi okur. Künyede yapılan değişiklik, etkilenen hesapların girdilerini günceller ancak eski sonuçları kendiliğinden yeniden üretmez.',
    'kullanim': [
        'Proje adı, tipi ve iklim bölgesini girin; dış sıcaklık ve tasarım iç sıcaklığı otomatik önerilir.',
        'Yapı elemanı U değerlerini kütüphaneden seçin veya projeye özel değer ekleyin.',
        'Kullanım profilini (konut, ofis, hastane…) belirleyerek iç kazanç ve çalışma saatlerini tanımlayın.',
        'Sistem verimlerini (kazan, ısı pompası, SCOP) girin; enerji hesabı bu değerleri kullanır.',
        'Künyeyi kaydedin ve etkilenen hesapları yeniden çalıştırın.',
    ],
    'ipuclari': [
        'İklim bölgesi dış sıcaklığı değiştirdiğinde tüm ısı kaybı sonuçları değişir; proje tesliminde tek bir künye sürümü kullanılmalıdır.',
        'U kütüphanesinde eksik kategori varsa hesap varsayılanla devam eder ve arayüz uyarı gösterir.',
        'Künye proje bazında saklanır; projeler arasında kopyalama yaparken iklim bölgesini kontrol edin.',
    ],
    'notlar': [
        'İklim bölgesi ve derece-gün değerleri künyeden alınır; değiştirildiğinde kayıtlı hesaplar "güncel değil" olarak işaretlenir.',
        'A/V oranı ve U sınırları TS 825 tablolarına göre denetlenir; bina tipi seçimi sınır değerleri değiştirir.',
        'İç kazanç ve kullanım saatleri enerji hesabında varsayılan profil olarak kullanılır; proje özelinde güncellenmelidir.',
    ],
    'formuller': [
        {'ad': 'Tasarım dış sıcaklığı', 'ifade': 'θ_e = θ_e,il   (TS 825 Ek-2)',
         'aciklama': ('Künyedeki şehir seçimi ilin kış tasarım sıcaklığını ve ısıtma derece-gün '
                      'değerini getirir; ısı kaybı, enerji ve denetim hesapları bu değeri kullanır.'),
         'ornek': 'ADANA: θ_e = 0 °C (1. bölge) · ERZURUM: θ_e = -20 °C (4. bölge)'},
        {'ad': 'Yüzey/hacim oranı', 'ifade': 'A/V = Σ A_i / V   [1/m]',
         'aciklama': ('Bina kompaktlığı. A/V büyüdükçe birim hacim başına ısı kaybı artar; '
                      'enerji performansı ve U sınırları bu oranla birlikte değerlendirilir.'),
         'ornek': 'A = 640 m², V = 1.600 m³ → A/V = 0,40 1/m'},
        {'ad': 'Künye U sınırı', 'ifade': 'U_tasarım ≤ U_sınır(iklim bölgesi, bileşen)',
         'aciklama': ('TS 825 Ek-1 tabloları bölge ve bileşen tipine göre en büyük U değerini verir; '
                      'künyedeki U kütüphanesi bu sınırlara göre denetlenir.'),
         'ornek': 'U = 0,23 W/m²K → tüm iklim bölgelerinde sınırın altında'},
        {'ad': 'İç kazanç yoğunluğu', 'ifade': 'q_iç = (Σ kişi · 80 W + Σ aydınlatma + Σ cihaz) / A',
         'aciklama': 'Kullanım profili (konut, ofis, hastane) kişi yoğunluğunu ve çalışma saatlerini belirler.',
         'ornek': '(10 · 80 + 8 · 120) / 120 = 14,7 W/m²'},
    ],
    'standartlar': [
        {'kod': 'TS EN ISO 13790', 'ad': 'Binaların enerji performansı — ısıtma/soğutma enerjisi', 'kapsam': 'Kullanım profili ve enerji dengesi'},
        {'kod': 'TS 825', 'ad': 'Binalarda ısı yalıtım kuralları', 'kapsam': 'U değeri sınırları, iklim bölgeleri'},
        {'kod': 'TS EN 12831-1', 'ad': 'Isıtma sistemleri - tasarım ısı yükü hesabı', 'kapsam': 'Tasarım dış/iç sıcaklık varsayımları'},
        {'kod': 'TS EN ISO 52000-1', 'ad': 'Binaların enerji performansı - genel çerçeve', 'kapsam': 'Künye parametrelerinin ortak tanımı'},
    ],
    'kaynaklar': [
        {'baslik': 'Binalarda Enerji Performansı Yönetmeliği', 'yayin': 'Resmî Gazete', 'yil': '2008 (güncel değişikliklerle)'},
        {'baslik': 'TS 825 Binalarda Isı Yalıtım Kuralları', 'yayin': 'TSE', 'yil': '2013', 'yazar': 'TSE'},
        {'baslik': 'Contrasting the capabilities of building energy performance simulation programs',
         'yayin': 'Building and Environment 43(4)', 'yil': '2008',
         'yazar': 'D. B. Crawley, J. W. Hand, M. Kummert, B. T. Griffith'},
    ],
},
12: {
    'baslik': 'Raporlama — çalışma yöntemi',
    'yontem': 'Rapor, projedeki tüm hesap sonuçlarını tek bir belgede birleştirir. Her hesap kendi tablo, KPI ve notlarını üretir; rapor motoru bunları sırayla toplar, denetim uyarılarını ekler ve istenen formatta (HTML/PDF) yayımlar. Rapor içeriği kayıtlı sonuçlardan üretilir, hesaplar yeniden çalıştırılmaz.',
    'kullanim': [
        'Rapor kapsamını seçin (tek modül veya tüm proje).',
        'Bölüm sırasını ve dahil edilecek ekleri (tablolar, grafikler, denetim notları) belirleyin.',
        'Kapak bilgileri ve imza bloğunu doldurun.',
        'Önizlemeyi kontrol edip PDF olarak indirin.',
        'Yayımlanan raporun tarih/sürüm bilgisini proje kaydına işleyin.',
    ],
    'ipuclari': [
        'Sonucu güncellenmemiş hesaplar raporda uyarı etiketiyle görünür; teslim öncesi bu uyarılar kapatılmalıdır.',
        'PDF çıktısı yazdırma stilleriyle uyumludur; geniş tablolar yatay sayfaya taşınır.',
        'Rapor metinleri eğitim amaçlıdır; proje tesliminde yetkili mühendis onayı gereklidir.',
    ],
    'formuller': [
        {'ad': 'Alan normalizasyonu', 'ifade': 'q_A = Q_yıl / A_n   [kWh/m²yıl]',
         'aciklama': 'Farklı büyüklükteki projeleri karşılaştırmak için yıllık enerji, ısıtılan net alana bölünür.',
         'ornek': '46.000 kWh / 1.150 m² = 40,0 kWh/m²yıl'},
        {'ad': 'Ağırlıklı ortalama U', 'ifade': 'U_ort = Σ (U_i · A_i) / Σ A_i',
         'aciklama': 'Rapor özetindeki bileşen ortalaması alan ağırlıklı olmalıdır; aritmetik ortalama yanıltıcıdır.',
         'ornek': '(0,23·320 + 1,40·90 + 2,40·40) / 450 = 0,62 W/m²K'},
        {'ad': 'Bileşen ısı kaybı özeti', 'ifade': 'Φ_i = U_i · A_i · (θ_i - θ_e)   [W]',
         'aciklama': 'Rapor tablolarındaki toplam ısı kaybı, bileşen bazındaki bu çarpımların toplamıdır.',
         'ornek': '0,23 · 320 · 23 = 1.693 W'},
        {'ad': 'Belge sürümü', 'ifade': 'Sürüm = ana.minör  (hesap değişti → ana, metin/düzen → minör)',
         'aciklama': 'Yayımlanan her rapor sürüm numarası ve tarihle izlenir; imza bloğu sürümle eşleşmelidir.',
         'ornek': 'v2.1 → v3.0 (ısı kaybı hesabı yenilendi)'},
    ],
    'standartlar': [
        {'kod': 'TS EN ISO 7200', 'ad': 'Teknik ürün belgeleri - başlık bloğu ve belge kimlik alanları', 'kapsam': 'Kapak, imza bloğu, sürüm alanları'},
        {'kod': 'ISO 5457', 'ad': 'Teknik resim - çizim kâğıtlarının boyut ve düzeni', 'kapsam': 'Sayfa düzeni ve kenar boşlukları'},
        {'kod': 'ISO 19005-2', 'ad': 'PDF/A-2 - uzun süreli arşivleme için PDF', 'kapsam': 'PDF çıktısının arşivlenebilirliği'},
        {'kod': 'TS EN 12831-1', 'ad': 'Isıtma sistemleri - ısı yükü hesabı', 'kapsam': 'Hesap raporu bölüm içeriği'},
        {'kod': 'TS 825', 'ad': 'Binalarda ısı yalıtım kuralları', 'kapsam': 'Uygunluk beyanı ve sınır değerler'},
    ],
    'kaynaklar': [
        {'baslik': 'Contrasting the capabilities of building energy performance simulation programs',
         'yayin': 'Building and Environment 43(4)', 'yil': '2008',
         'yazar': 'D. B. Crawley, J. W. Hand, M. Kummert, B. T. Griffith'},
        {'baslik': 'Binalarda Enerji Performansı Yönetmeliği', 'yayin': 'Resmî Gazete',
         'yil': '2008 (güncel değişikliklerle)', 'yazar': 'Çevre, Şehircilik ve İklim Değişikliği Bakanlığı'},
        {'baslik': 'ISO 7200:2004 Technical product documentation - Data fields in title blocks and document headers',
         'yayin': 'ISO', 'yil': '2004', 'yazar': 'ISO/TC 10'},
    ],
    'notlar': [
        'Rapor kayıtlı hesap sonuçlarından üretilir; girdi değişip hesap yenilenmediyse raporda "güncel değil" uyarısı kalır.',
        'Birim tutarlılığı zorunludur: aynı raporda W, kW, kWh ve kWh/m²yıl karışık kullanılmamalıdır.',
        'İmza bloğu; hazırlayan, kontrol eden ve onaylayan mühendis bilgilerini ve tarihi içermelidir.',
    ],
},
14: {
    'baslik': 'PDF denetimi — çalışma yöntemi',
    'yontem': 'Yüklenen proje PDF’i metin katmanı üzerinden okunur ve mimari/mekanik pafta verileri çıkarılmaya çalışılır. Çıkarılan mahaller, alanlar ve sistem bilgileri kayıtlı hesaplarla karşılaştırılır; eksik veya çelişkili bilgiler uyarı listesi olarak raporlanır. Görüntü tabanlı (metin katmanı olmayan) PDF’lerde çıkarım sınırlıdır.',
    'kullanim': [
        'Proje PDF dosyasını yükleyin.',
        'Çıkarımın hangi sayfalarda yapılacağını seçin.',
        'Bulguları (mahal, alan, sistem) inceleyin ve gerekirse düzeltin.',
        'Çelişki listesini ve önerileri okuyun.',
        'Onaylanan verileri proje künyesine aktarın.',
    ],
    'ipuclari': [
        'Taranmış (görüntü) PDF’lerde metin katmanı yoksa çıkarım başarısız olur; OCR uygulanmış dosya tercih edilmelidir.',
        'Denetim sonucu otomatik onay değildir; her bulgu mühendis tarafından doğrulanmalıdır.',
        'Aynı pafta birden fazla kez yüklenirse mükerrer mahal uyarısı üretilir.',
    ],
    'formuller': [
        {'ad': 'Ölçek dönüşümü', 'ifade': 'L_gerçek = L_pafta · (1 / ölçek)',
         'aciklama': ('Pafta üzerinde ölçülen uzunluk, pafta ölçeğine bölünerek gerçek uzunluğa çevrilir; '
                      'ölçek bilgisi pafta künyesinden veya PDF birim kutusundan doğrulanır.'),
         'ornek': '1/50 paftada 240 mm ≈ 12 m'},
        {'ad': 'Alan dönüşümü', 'ifade': 'A [m²] = A [mm²] · 10⁻⁶',
         'aciklama': 'Metin katmanından okunan alan değerleri mm² veya cm² ise m²’ye çevrilerek künyedeki alanlarla karşılaştırılır.',
         'ornek': '24.000.000 mm² = 24 m²'},
        {'ad': 'Çıkarım güveni', 'ifade': 'g = A_eşleşen / A_toplam',
         'aciklama': ('Denetim bulgusunun güven düzeyi: eşleşen mahal alanının paftadaki toplam alana oranı. '
                      'Düşük g değeri bulgunun elle kontrol edilmesi gerektiğini gösterir.'),
         'ornek': 'g = 0,92 → %92 alan eşleşti, %8 elle kontrol edilmeli'},
        {'ad': 'Tolerans kontrolü', 'ifade': '|A_künye - A_pafta| ≤ %2 · A_künye',
         'aciklama': 'Mahal alanı farkı kabul edilen toleransı aşarsa çelişki uyarısı üretilir; tolerans proje tipine göre ayarlanabilir.',
         'ornek': '24,0 m² ile 23,4 m² → %2,5 fark → uyarı'},
    ],
    'standartlar': [
        {'kod': 'ISO 32000-1', 'ad': 'PDF 1.7 belge formatı', 'kapsam': 'Metin katmanı, sayfa geometrisi, birim kutuları'},
        {'kod': 'ISO 19005-2', 'ad': 'PDF/A-2 uzun süreli arşivleme', 'kapsam': 'Arşivlenen paftaların okunabilirliği'},
        {'kod': 'ISO 128-1', 'ad': 'Teknik resim - gösterim ilkeleri', 'kapsam': 'Çizgi, ölçü ve etiket okuma kuralları'},
        {'kod': 'TS EN ISO 7200', 'ad': 'Teknik ürün belgeleri - başlık bloğu veri alanları', 'kapsam': 'Pafta künyesinden proje/pafta bilgisi çıkarımı'},
    ],
    'kaynaklar': [
        {'baslik': 'ISO 32000-1:2008 Document management - Portable document format - Part 1',
         'yayin': 'ISO', 'yil': '2008', 'yazar': 'ISO/TC 171'},
        {'baslik': 'An Overview of the Tesseract OCR Engine',
         'yayin': 'Proc. 9th Int. Conf. on Document Analysis and Recognition (ICDAR)', 'yil': '2007',
         'yazar': 'R. Smith'},
        {'baslik': 'PDF/A in a Nutshell 2.0', 'yayin': 'PDF Association', 'yil': '2013',
         'yazar': 'O. Drümmer, D. Oettler'},
    ],
    'notlar': [
        'Metin katmanı olmayan (taranmış) PDF’lerde OCR gerekir; OCR sonucu her zaman elle doğrulanmalıdır.',
        'Vektör metin katmanı korunmuş PDF’lerde çıkarım doğruluğu belirgin biçimde yüksektir.',
        'Pafta ölçeği belirtilmemişse PDF birim kutusu ve ölçülendirme çizgileri referans alınır.',
    ],
},
15: {
    'baslik': 'DXF denetimi — çalışma yöntemi',
    'yontem': 'DXF dosyasındaki katmanlar, bloklar ve metinler okunarak tesisat elemanları ve mahal sınırları tanınır. Tanınan elemanlar projedeki hesaplarla eşleştirilir; eksik etiket, kapsam dışı katman ve ölçek uyumsuzluğu uyarı olarak listelenir. Görsel önizleme SVG olarak üretilir.',
    'kullanim': [
        'DXF dosyasını yükleyin ve birim/ölçek bilgisini doğrulayın.',
        'Katman eşleme tablosunda tesisat katmanlarını işaretleyin.',
        'Tanınan elemanları ve mahalleri kontrol edin.',
        'Uyarı listesini inceleyip gerekli düzeltmeleri yapın.',
        'Onaylanan verileri hesaplara aktarın.',
    ],
    'ipuclari': [
        'Blok içine gömülü metinler (ATTRIB) okunamazsa etiketler eksik görünür; bloklar patlatılarak yeniden denenebilir.',
        'Birim mm olarak çizilmiş dosyalarda ölçek faktörü 0,001 uygulanmalıdır.',
        '3B katılar (3DSOLID) değil, 2B çizgi/pline geometrisi desteklenir.',
    ],
    'formuller': [
        {'ad': 'Birim/ölçek düzeltmesi', 'ifade': 'L [m] = L_çizim · k',
         'aciklama': ('DXF birim taşımaz; k = 0,001 (mm çizim), 1 (m çizim) veya 0,0254 (inç çizim) olarak seçilir. '
                      'Yanlış k seçimi metrajı 1000 katına çıkarır.'),
         'ornek': 'k = 0,001 → 24.000 çizim birimi = 24 m'},
        {'ad': 'Katman bazlı boru metrajı', 'ifade': 'L_top = Σ L_i · (1 + e_parça)',
         'aciklama': 'Çizgi/polyline uzunlukları katman bazında toplanır; dirsek, vana ve kol payı yüzde olarak eklenir.',
         'ornek': '86 m · 1,15 = 98,9 m'},
        {'ad': 'Blok sayımı', 'ifade': 'N_blok = Σ INSERT(blok_adı)',
         'aciklama': 'Vana, kolon, menfez gibi semboller blok olarak sayılır; patlatılmış (EXPLODE) bloklar sayılamaz.',
         'ornek': 'N_vana = 24 adet'},
        {'ad': 'Kapalı alan (polyline)', 'ifade': 'A = ½ · |Σ (x_i · y_{i+1} - x_{i+1} · y_i)|',
         'aciklama': 'Kapalı LWPOLYLINE için ayakkabı bağı (shoelace) formülü; sonuç ölçek düzeltmesinin karesiyle çarpılır.',
         'ornek': '1.240 birim² · 0,001² = 1,24 m²'},
    ],
    'standartlar': [
        {'kod': 'ISO 13567-1', 'ad': 'Teknik ürün belgeleri - CAD katmanlarının düzenlenmesi ve adlandırılması', 'kapsam': 'Katman eşleme tablosu'},
        {'kod': 'ISO 128-1', 'ad': 'Teknik resim - gösterim ilkeleri', 'kapsam': 'Çizgi tipleri, sembol ve etiket okuma'},
        {'kod': 'ISO 5457', 'ad': 'Teknik resim - çizim kâğıt boyutları ve düzeni', 'kapsam': 'Pafta ölçeği ve çerçeve kontrolü'},
        {'kod': 'TS EN ISO 10628-1', 'ad': 'Proses tesisleri için akış şemaları', 'kapsam': 'Tesisat sembollerinin okunması'},
    ],
    'kaynaklar': [
        {'baslik': 'AutoCAD 2024 DXF Reference', 'yayin': 'Autodesk Developer Documentation', 'yil': '2023',
         'yazar': 'Autodesk'},
        {'baslik': 'ISO 13567-1:2017 Technical product documentation - Organization and naming of layers for CAD',
         'yayin': 'ISO', 'yil': '2017', 'yazar': 'ISO/TC 10'},
        {'baslik': 'BIM Handbook: A Guide to Building Information Modeling (3rd ed.)', 'yayin': 'Wiley',
         'yil': '2018', 'yazar': 'R. Sacks, C. Eastman, G. Lee, P. Teicholz'},
    ],
    'notlar': [
        'DXF dosyası birim taşımaz; ölçek faktörü doğrulanmadan metraj hesaba aktarılmamalıdır.',
        'Blok öznitelikleri (ATTRIB) okunamıyorsa bloklar patlatılarak yeniden denenmelidir.',
        'Yalnızca 2B çizgi/polyline geometrisi desteklenir; 3B katı (3DSOLID) ve yüzey nesneleri metraja girmez.',
    ],
},
})

ARACLAR.update({
16: {
    'baslik': 'Hakediş ve keşif — çalışma yöntemi',
    'yontem': 'Hakediş ekranı, keşif kalemlerini dönem bazında ilerleme yüzdeleriyle çarparak dönem tutarını üretir. Keşif miktarları hesaplardan ve metrajlardan gelir; birim fiyatlar proje fiyat kütüphanesinden okunur. Onaylanan hakediş, keşif toplamından düşülerek kalan bakiye izlenir.',
    'kullanim': [
        'Keşif kalemlerini ve birim fiyatlarını kontrol edin.',
        'Dönem numarası ve tarih aralığını tanımlayın.',
        'Kalem bazında gerçekleşme yüzdesini girin.',
        'Dönem toplamı, KDV ve kesintileri doğrulayın.',
        'Hakedişi onaylayıp rapora ekleyin; kalan bakiye otomatik güncellenir.',
    ],
    'ipuclari': [
        'Yüzde toplamı %100’ü aşarsa uyarı üretilir; aşan kısım sonraki dönemlere taşınmaz.',
        'Birim fiyat değişikliği onaylanmış hakedişleri geriye dönük değiştirmez.',
        'Pursantaj ağacındaki grup kalemleri doğrudan yüzde almaz; toplamları alt kalemlerden gelir.',
    ],
    'formuller': [
        {'ad': 'Dönem hakediş tutarı', 'ifade': 'T_d = Σ (Q_i · BF_i · p_i / 100)',
         'aciklama': 'Q_i keşif miktarı, BF_i birim fiyat, p_i dönem sonuna kadar gerçekleşme yüzdesidir.',
         'ornek': '120 m · 850 TL/m · 0,60 = 61.200 TL'},
        {'ad': 'Kesintiler', 'ifade': 'K = T_d · (r_teminat + r_stopaj + r_avans)',
         'aciklama': 'Teminat, damga/stopaj ve avans mahsubu oranları sözleşmede tanımlıdır; net ödeme T_d - K olur.',
         'ornek': '61.200 · (0,05 + 0,03 + 0,20) = 17.136 TL kesinti'},
        {'ad': 'KDV', 'ifade': 'T_KDV = (T_d - K) · 0,20',
         'aciklama': 'KDV oranı iş türüne göre değişebilir; hesapta güncel oran kullanılmalıdır.',
         'ornek': '(61.200 - 17.136) · 0,20 = 8.813 TL'},
        {'ad': 'Kalan bakiye', 'ifade': 'B = Σ (Q_i · BF_i) - Σ T_d',
         'aciklama': 'Onaylanan hakedişler keşif toplamından düşülür; negatif bakiye aşırı ödeme uyarısıdır.',
         'ornek': '450.000 - 380.000 = 70.000 TL'},
    ],
    'standartlar': [
        {'kod': 'TS EN ISO 10006', 'ad': 'Kalite yönetimi - projelerde kalite yönetimi kılavuzu', 'kapsam': 'Hakediş ve ilerleme izleme süreçleri'},
        {'kod': 'TS EN ISO 12006-2', 'ad': 'İnşaat işlerinin düzenlenmesi - sınıflandırma çerçevesi', 'kapsam': 'Keşif kalemlerinin sınıflandırılması'},
        {'kod': 'ISO 9001', 'ad': 'Kalite yönetim sistemi - gereklilikler', 'kapsam': 'Onay ve kayıt izlenebilirliği'},
    ],
    'kaynaklar': [
        {'baslik': 'Yapım İşleri Genel Şartnamesi (YİGŞ)', 'yayin': 'Resmî Gazete',
         'yil': '2014 (güncel değişikliklerle)', 'yazar': 'Çevre, Şehircilik ve İklim Değişikliği Bakanlığı'},
        {'baslik': 'Conditions of Contract for Construction (Red Book)', 'yayin': 'FIDIC', 'yil': '2017',
         'yazar': 'FIDIC'},
        {'baslik': 'Cost Studies of Buildings (6th ed.)', 'yayin': 'Routledge', 'yil': '2015',
         'yazar': 'A. Ashworth, S. Perera'},
    ],
    'notlar': [
        'Hakediş tutarları KDV hariç hesaplanır; KDV ayrı satırda gösterilir.',
        'Kesinti oranları sözleşmeye göre değişir; varsayılan değerler örnek niteliğindedir.',
        'Onaylanmış hakediş silinmez; düzeltme yeni dönemde ek/eksik kalem olarak işlenir.',
    ],
},
17: {
    'baslik': 'Yapay zeka asistanı — çalışma yöntemi',
    'yontem': 'Asistan, proje bağlamını (künye, mahal listesi, kayıtlı hesap sonuçları) okuyarak soruları yanıtlar ve tasarım önerileri üretir. Hesap motorunu doğrudan değiştirmez; önerdiği değerler kullanıcı onayıyla girdi alanlarına aktarılır. Yanıtlar proje verisine dayandığı için genel bilgi sorularında sınırlı kalabilir.',
    'kullanim': [
        'Soru veya isteği doğal dille yazın (örn. "Bu mahal için kanal kesiti öner").',
        'Asistanın hangi proje verisini kullandığını yanıt altındaki kaynak listesinden kontrol edin.',
        'Öneriyi uygulamadan önce birim ve varsayımları doğrulayın.',
        'Uygun bulduğunuz değerleri onayla düğmesiyle ilgili modüle aktarın.',
        'Aktarımdan sonra hesabı yeniden çalıştırın.',
    ],
    'ipuclari': [
        'Asistan çıktısı mühendislik onayı yerine geçmez; kritik kararlar standart ve katalog verisiyle doğrulanmalıdır.',
        'Proje verisi eksikse asistan varsayım yapar ve bunu yanıtta belirtir.',
        'Uzun bağlamlarda yalnızca seçili modülün sonuçları kullanılır; diğer modüllerin sonuçlarını açıkça belirtin.',
    ],
    'formuller': [
        {'ad': 'Ağırlıklı öneri skoru', 'ifade': 'S = Σ w_k · x_k   (Σ w_k = 1)',
         'aciklama': ('Asistan alternatifleri kapasite, alan ve maliyet gibi ölçütlere göre 0–1 aralığına '
                      'normalize edip ağırlıklı skorla sıralar; ağırlıklar kullanıcı tarafından değiştirilebilir.'),
         'ornek': 'S = 0,5·0,90 + 0,3·0,80 + 0,2·0,60 = 0,81'},
        {'ad': 'Güven göstergesi', 'ifade': 'g = 1 - σ / μ',
         'aciklama': 'Proje verisindeki eksik veya çelişkili alanlar arttıkça σ büyür, g küçülür; düşük g önerinin doğrulanması gerektiğini gösterir.',
         'ornek': 'μ = 850, σ = 170 → g = 0,80'},
        {'ad': 'Öneri → hesap köprüsü', 'ifade': 'A = V̇ / v   (kanal kesiti örneği)',
         'aciklama': 'Asistanın önerdiği değer, ilgili modülün kendi formülüyle hesaplanır ve onay sonrası girdi alanına yazılır.',
         'ornek': '1,2 m³/s / 5 m/s = 0,24 m² → 600 × 400 mm'},
    ],
    'standartlar': [
        {'kod': 'ISO/IEC 22989', 'ad': 'Yapay zeka - kavramlar ve terminoloji', 'kapsam': 'Asistan çıktısında kullanılan AI terimleri'},
        {'kod': 'ISO/IEC 23894', 'ad': 'Yapay zeka - risk yönetimi kılavuzu', 'kapsam': 'Öneri riskleri ve insan gözetimi'},
        {'kod': 'ISO/IEC 42001', 'ad': 'Yapay zeka yönetim sistemi', 'kapsam': 'Model kullanımı ve kayıt izlenebilirliği'},
        {'kod': 'ISO/IEC 25059', 'ad': 'Yazılım kalitesi - AI sistemleri için kalite modeli', 'kapsam': 'Doğruluk, şeffaflık, kullanılabilirlik'},
    ],
    'kaynaklar': [
        {'baslik': 'Artificial Intelligence: A Modern Approach (4th ed.)', 'yayin': 'Pearson', 'yil': '2021',
         'yazar': 'S. Russell, P. Norvig'},
        {'baslik': 'Chain-of-Thought Prompting Elicits Reasoning in Large Language Models',
         'yayin': 'Advances in Neural Information Processing Systems 35 (NeurIPS)', 'yil': '2022',
         'yazar': 'J. Wei vd.'},
        {'baslik': 'ISO/IEC TR 24028:2020 Overview of trustworthiness in artificial intelligence',
         'yayin': 'ISO/IEC', 'yil': '2020', 'yazar': 'ISO/IEC JTC 1/SC 42'},
    ],
    'notlar': [
        'Asistan hiçbir hesabı kendiliğinden çalıştırmaz; öneri onaylandıktan sonra kullanıcı hesabı yeniden çalıştırmalıdır.',
        'Yanıtın dayandığı proje verisi kaynak listesinde gösterilir; kaynak yoksa yanıt genel bilgi düzeyindedir.',
        'Aynı soru farklı bağlamlarda farklı yanıt üretebilir; kritik değerler katalog ve standartla karşılaştırılmalıdır.',
    ],
},
18: {
    'baslik': 'Proje panosu — çalışma yöntemi',
    'yontem': 'Pano, projedeki tüm modüllerin durumunu tek ekranda toplar: tamamlanan, taslak ve eksik girdili hesaplar ile denetim uyarıları. Kartlar kayıtlı sonuçlardan beslenir; pano üzerinden modüle geçiş yapıldığında ilgili sekme açılır. Pano bir özet katmanıdır, hesap üretmez.',
    'kullanim': [
        'Proje seçicisinden çalışmak istediğiniz projeyi seçin.',
        'Kart üzerindeki durum etiketlerini (tamam / taslak / eksik) inceleyin.',
        'Karta tıklayarak ilgili modülü açın ve eksik girdileri tamamlayın.',
        'Uyarı listesini kapatmadan rapor üretmeyin.',
        'Panoyu yenileyerek güncel durumu doğrulayın.',
    ],
    'ipuclari': [
        'Kart durumu, hesabın en son çalıştırıldığı andaki girdilere göre belirlenir; girdi değiştiyse "güncel değil" etiketi görünür.',
        'Kart sırası proje akışına göre sabittir; boş modüller de listede görünür.',
        'Pano yalnızca aktif projenin verisini gösterir; proje değiştirildiğinde kartlar yeniden yüklenir.',
    ],
    'formuller': [
        {'ad': 'Tamamlanma oranı', 'ifade': 'p = N_tamam / N_toplam · 100',
         'aciklama': 'Kart durumu, modülün kayıtlı ve güncel bir sonucu olup olmadığına göre belirlenir.',
         'ornek': '68 / 102 hesap → %66,7'},
        {'ad': 'Ağırlıklı ilerleme', 'ifade': 'P = Σ w_i · p_i   (Σ w_i = 1)',
         'aciklama': 'Kritik modüllere (ısı kaybı, enerji) daha yüksek ağırlık verilerek proje ilerlemesi izlenir.',
         'ornek': '0,4·0,90 + 0,3·0,60 + 0,3·0,20 = 0,60'},
        {'ad': 'Güncellik kontrolü', 'ifade': 'durum = "güncel"   ⇔   hash(girdi_kayıt) = hash(girdi_anlık)',
         'aciklama': 'Girdi değişip hesap yenilenmediyse kart "güncel değil" etiketiyle işaretlenir.',
         'ornek': 'U değeri 0,23 → 0,19 girildi, hesap yenilenmedi → "güncel değil"'},
    ],
    'standartlar': [
        {'kod': 'ISO 21500', 'ad': 'Proje, program ve portföy yönetimi - bağlam ve kavramlar', 'kapsam': 'İlerleme ve durum izleme'},
        {'kod': 'ISO 21502', 'ad': 'Proje yönetimi - kılavuz', 'kapsam': 'İş paketi, kilometre taşı, durum raporu'},
        {'kod': 'ISO 21508', 'ad': 'Proje ve program yönetiminde kazanılmış değer yönetimi', 'kapsam': 'İlerleme ölçümü ve ağırlıklandırma'},
        {'kod': 'TS EN ISO 10006', 'ad': 'Projelerde kalite yönetimi kılavuzu', 'kapsam': 'Kontrol noktaları ve kayıt izlenebilirliği'},
    ],
    'kaynaklar': [
        {'baslik': 'Project Management: A Systems Approach to Planning, Scheduling and Controlling (12th ed.)',
         'yayin': 'Wiley', 'yil': '2017', 'yazar': 'H. Kerzner'},
        {'baslik': 'A Guide to the Project Management Body of Knowledge (PMBOK Guide, 7th ed.)',
         'yayin': 'Project Management Institute', 'yil': '2021', 'yazar': 'PMI'},
        {'baslik': 'Practice Standard for Earned Value Management (2nd ed.)',
         'yayin': 'Project Management Institute', 'yil': '2011', 'yazar': 'PMI'},
    ],
    'notlar': [
        'Kart durumu hesabın son çalıştırıldığı andaki girdilere göre belirlenir; girdi değiştiyse "güncel değil" etiketi çıkar.',
        'Pano hesap üretmez; yalnızca kayıtlı sonuçların özetini gösterir.',
        'Uyarılar kapatılmadan rapor üretilmemelidir.',
    ],
},
19: {
    'baslik': 'BIM modeli ve hesap bağlantısı — çalışma yöntemi',
    'yontem': 'BIM ekranı, projedeki elemanları (duvar, pencere, kolon, mahal) basitleştirilmiş bir 3B sahnede gösterir ve seçilen elemanın ısı kaybı/geometri verilerini hesap modülleriyle eşleştirir. Sahne ölçekli bir CAD görünümü değil, hesap bağlantısını doğrulamaya yarayan şematik bir temsildir.',
    'kullanim': [
        'Model kaynağını seçin (proje elemanları veya içe aktarılan liste).',
        'Sahnede elemanı seçerek özelliklerini inceleyin.',
        'Elemanı ilgili mahal ve hesap kategorisiyle eşleştirin.',
        'Eşleşmeyen veya ölçüsü eksik elemanları uyarı listesinden tamamlayın.',
        'Eşleştirmeyi kaydedip ısı kaybı hesabını yeniden çalıştırın.',
    ],
    'ipuclari': [
        'Sahnedeki görsel konumlar şematiktir; gerçek koordinatlar girilen X/Y/Z değerlerinden gelir.',
        'Bir eleman birden fazla mahalle sınır oluyorsa her mahal için ayrı eşleştirme yapılmalıdır.',
        'Eşleştirme tamamlanmadan yapılan ısı kaybı hesabı, eşleşmeyen elemanları varsayılan U değeriyle hesaplar.',
    ],
    'formuller': [
        {'ad': 'Duvar net alanı', 'ifade': 'A = L · H - Σ A_açıklık',
         'aciklama': 'IFC elemanından gelen uzunluk ve yükseklikten pencere/kapı açıklıkları düşülerek net ısı geçen alan bulunur.',
         'ornek': '6,0 · 3,0 - (1,8 + 2,4) = 13,8 m²'},
        {'ad': 'Mahal hacmi', 'ifade': 'V = A_taban · h_ortalama',
         'aciklama': 'Mahal (IfcSpace) alanı ile kat yüksekliği çarpılarak hacim bulunur; havalandırma debisi bu hacme göre hesaplanır.',
         'ornek': '42 m² · 2,80 m = 117,6 m³'},
        {'ad': 'Hesap köprüsü', 'ifade': 'Φ = U · A · (θ_i - θ_e)   [W]',
         'aciklama': 'BIM elemanından gelen A ve U değerleri ısı kaybı modülünün girdisi olur; eşleşmeyen eleman varsayılan U ile hesaplanır.',
         'ornek': '0,23 · 13,8 · 23 = 73 W'},
        {'ad': 'Yön/azimut etkisi', 'ifade': 'Q_güneş ≈ A_saydam · g · I_yön · F_gölge',
         'aciklama': 'Elemanın yönü (kuzey/güney/doğu/batı) güneş kazancını belirler; soğutma yükü hesabında kullanılır.',
         'ornek': '1,8 m² · 0,55 · 320 W/m² · 0,70 = 222 W'},
    ],
    'standartlar': [
        {'kod': 'ISO 16739-1 (IFC 4.3)', 'ad': 'İnşaat ve tesis yönetiminde veri paylaşımı - IFC', 'kapsam': 'Eleman, mahal ve özellik veri yapısı'},
        {'kod': 'ISO 19650-1', 'ad': 'BIM bilgi yönetimi - kavramlar ve ilkeler', 'kapsam': 'Bilgi konteyneri, roller, teslim planı'},
        {'kod': 'ISO 19650-2', 'ad': 'BIM bilgi yönetimi - varlık teslim aşaması', 'kapsam': 'Model teslim ve doğrulama süreci'},
        {'kod': 'TS EN 17412-1', 'ad': 'BIM - bilgi ihtiyacı düzeyi (LOIN)', 'kapsam': 'Eleman özelliklerinin ayrıntı düzeyi'},
    ],
    'kaynaklar': [
        {'baslik': 'Building Information Modeling (BIM) for existing buildings - Literature review and future needs',
         'yayin': 'Automation in Construction 38', 'yil': '2014',
         'yazar': 'R. Volk, J. Stengel, F. Schultmann'},
        {'baslik': 'BIM Handbook: A Guide to Building Information Modeling (3rd ed.)', 'yayin': 'Wiley',
         'yil': '2018', 'yazar': 'R. Sacks, C. Eastman, G. Lee, P. Teicholz'},
        {'baslik': 'IFC 4.3 Documentation', 'yayin': 'buildingSMART International', 'yil': '2023',
         'yazar': 'buildingSMART'},
    ],
    'notlar': [
        'Sahnedeki görsel konumlar şematiktir; gerçek koordinatlar girilen X/Y/Z değerlerinden gelir.',
        'Bir eleman birden fazla mahalle sınır oluyorsa her mahal için ayrı eşleştirme yapılmalıdır.',
        'Eşleştirme tamamlanmadan çalıştırılan ısı kaybı, eşleşmeyen elemanları varsayılan U değeriyle hesaplar.',
    ],
},
})

# ARACLAR sonu



# Konfor, aydınlatma, kanal ağı ve dinamik enerji modülleri
MODUL_EK.update({
'konfor-pmv_ppd': {
    'baslik': 'PMV/PPD konfor — hesap notları',
    'yontem': (
        'PMV/PPD, ISO 7730 ve ASHRAE 55 uyarınca altı konfor değişkenine (hava '
        'sıcaklığı, ortalama ışınım sıcaklığı, hava hızı, bağıl nem, giysi ve '
        'aktivite düzeyi) bağlı hesaplanır. Mahal ısı dengesi (metabolik ısı '
        'üretimi ile duyulur/gizli kayıplar) çözülerek gerekli cilt sıcaklığı ve '
        'terleme oranı bulunur, ardından PMV ve PPD türetilir. Hedef, -0,5 ile '
        '+0,5 PMV aralığı (kategori B) ve %10 PPD altıdır.'),
    'formuller': [
        {'ad': 'Öngörülen ortalama oy', 'ifade': 'PMV = (0,303·e^(-0,036·M) + 0,028) · (M - W - H - E_c - E_r - E_sw - H_res)',
         'aciklama': 'M metabolizma (W/m²), W dış iş; duyulur, gizli, terleme ve solunum terimleri ISO 7730 Ek A bağıntılarıyla hesaplanır.',
         'ornek': '1,2 met · 0,5 clo · 22 °C · %50 nem · 0,1 m/s → PMV ≈ -0,8'},
        {'ad': 'Giysi yüzey sıcaklığı', 'ifade': 'T_cl = 35,7 - 0,028·(M - W) - I_cl · (R + C)',
         'aciklama': 'I_cl giysi yalıtımı (m²K/W). Radyasyon ve taşınım terimleri T_cl için ikiye bölme ile çözülür.',
         'ornek': 'T_cl ≈ 28,4 °C (22 °C ortam, 0,61 clo)'},
        {'ad': 'Memnuniyetsizlik yüzdesi', 'ifade': 'PPD = 100 - 95 · e^(-(0,03353·PMV⁴ + 0,2179·PMV²))',
         'aciklama': 'PMV = 0 iken PPD %5; |PMV| = 0,5 iken PPD ≈ %10.',
         'ornek': 'PMV = -0,55 → PPD ≈ %11,3'},
        {'ad': 'Hava akımı rahatsızlığı', 'ifade': 'DR = (34 - T_a) · (v - 0,05)^0,62 · (0,37·v·T_u + 3,14)',
         'aciklama': 'T_u türbülans yoğunluğu (0–1). DR yalnızca 20–26 °C aralığında anlamlıdır.',
         'ornek': '24 °C · 0,4 m/s · T_u = 0,4 → DR ≈ %17'},
    ],
    'standartlar': [
        {'kod': 'TS EN ISO 7730', 'ad': 'Isıl çevre ergonomisi — PMV/PPD ve yerel konfor kriterleri',
         'kapsam': 'PMV, PPD, DR, kategori A/B/C değerlendirmesi'},
        {'kod': 'ASHRAE 55', 'ad': 'Thermal environmental conditions for human occupancy',
         'kapsam': 'PMV/PPD grafikleri ve konfor bölgeleri'},
    ],
    'notlar': [
        'Kategori eşikleri ISO 7730 Tablo A.1: A ±0,2 · B ±0,5 · C ±0,7 PMV; PPD ve DR sınırlarıyla birlikte uygulanır.',
        'Ortalama ışınım sıcaklığı verilmezse hava sıcaklığına eşit alınır (üniform ortam kabulü).',
        'Sonuç uygunluk beyanı değildir; giysi ve aktivite kabulleri proje senaryosuna göre seçilir.',
    ],
},
})

MODUL_EK.update({
'aydinlatma-lumen': {
    'baslik': 'Aydınlatma lümen yöntemi — hesap notları',
    'yontem': (
        'Lümen yöntemi, hedef aydınlık düzeyi (E, lx) ile mahal alanından toplam '
        'ışık akısını; bakım faktörü (MF), oda endeksi (K) üzerinden bulunan '
        'kullanma faktörü (KU) ve mahal verimini dikkate alarak armatür sayısını '
        'verir. Yöntem ön boyutlandırma içindir: kesin aydınlık düzeyi, armatür '
        'fotometrik verisi ve yansıtma katsayılarıyla ışık akısı/Dialux hesabında '
        'doğrulanmalıdır. Enerji tarafında TS EN 15193-1 LENI göstergesi ve '
        'TS EN 15232-1 otomasyon sınıfı dikkate alınır.'),
    'formuller': [
        {'ad': 'Oda endeksi', 'ifade': 'k = (L · W) / (h_m · (L + W))',
         'aciklama': 'h_m çalışma düzleminden armatür düzlemine yüksekliktir; k arttıkça ışık dağılımı düzgünleşir, UF büyür.',
         'ornek': '6 × 4 m mahal, h_m = 2,2 m → k = 1,09'},
        {'ad': 'Armatür adedi', 'ifade': 'N = (E_hedef · A) / (Φ · UF · MF)',
         'aciklama': 'Φ armatür ışık akısı (lm), UF kullanma faktörü, MF bakım faktörü. Sonuç yukarı yuvarlanır.',
         'ornek': '500 lx · 24 m² / (3600 lm · 0,47 · 0,80) → N = 9'},
        {'ad': 'Sağlanan aydınlık düzeyi', 'ifade': 'E_s = (N · Φ · UF · MF) / A',
         'aciklama': 'Korunmuş (bakım sonrası) değerdir; EN 12464-1 hedefi ile karşılaştırılır.',
         'ornek': '9 · 3600 · 0,47 · 0,80 / 24 = 507 lx'},
        {'ad': 'Güç yoğunluğu', 'ifade': 'LPD = (N · P_armatür) / A',
         'aciklama': 'TS EN 15193 enerji verimliliği değerlendirmesinde gösterge olarak kullanılır.',
         'ornek': '9 · 36 / 24 = 13,5 W/m²'},
    ],
    'standartlar': [
        {'kod': 'TS EN 12464-1', 'ad': 'Işık ve aydınlatma — İç mekân çalışma yerleri',
         'kapsam': 'Korunmuş aydınlık düzeyi, UGR ve Ra hedefleri'},
        {'kod': 'TS EN 15193-1', 'ad': 'Binaların enerji performansı — Aydınlatma enerjisi (LENI)',
         'kapsam': 'Güç yoğunluğu göstergesi'},
    ],
    'notlar': [
        'UF tablosu tipik prizmatik armatür verisidir; üretici IES/LDT dosyası varsa hesap onunla tekrarlanmalıdır.',
        'UGR ve duvar/tavan aydınlık düzeyleri bu modülde çözülmez; hedef değer olarak raporlanır.',
        'Yerleşim ızgarası, armatür eksenleri arası uzaklık 1,5·h_m sınırını aşmayacak şekilde kurulur.',
    ],
},
})

MODUL_EK.update({
'hava-paralel_dal': {
    'baslik': 'Paralel kanal dalı dengeleme — hesap notları',
    'yontem': (
        'Paralel dal dengelemesinde her dalın basınç kaybı sürtünme (Darcy-Weisbach '
        'veya eşdeğer uzunluk) ve yerel kayıp (fitting, ζ) bileşenleriyle hesaplanır; '
        'debi dağılımı dal iletkenliklerine göre çözülür. Dengesizlik, ayar damperi '
        'kaybı (ζ) eklenerek giderilir ve fan çalışma noktası sistem eğrisi ile fan '
        'eğrisinin kesişiminden (ISO 5801) bulunur. Kanal sızdırmazlığı ve basınç '
        'sınıfı TS EN 12237 / DW-144 sınıflarına göre değerlendirilir.'),
    'formuller': [
        {'ad': 'Sürtünme katsayısı', 'ifade': '1/√λ = -1,8 · log10[(ε/3,7D)^1,11 + 6,9/Re]',
         'aciklama': 'Haaland bağıntısı Colebrook çözümüne yaklaşımdır; ε galvaniz kanal için 0,15 mm alınır.',
         'ornek': 'D = 315 mm, Re = 1,2·10⁵ → λ ≈ 0,017'},
        {'ad': 'Dal direnci', 'ifade': 'Δp = (λ·L/D + Σζ) · ρ·v²/2 = K · Q²',
         'aciklama': 'K direnç katsayısı (Pa/(m³/s)²) olarak toplanır; paralel dallarda Δp eşittir.',
         'ornek': 'Δp = (1,07 + 2,5) · 0,6 · 5,4² ≈ 62 Pa'},
        {'ad': 'Akış dağılımı', 'ifade': 'Σ √(Δp/K_i) = Q_toplam  →  Newton-Raphson',
         'aciklama': 'Ortak basınç düşümü δp için tek bilinmeyenli denklem; her adımda debiler yeniden hesaplanır.',
         'ornek': 'K = 81,7 → Q_toplam = 0,833 m³/s için Δp = 56,8 Pa'},
        {'ad': 'Denge damperi', 'ifade': 'Δp_damper = Δp_ortak - K_i·Q_tasarım² ,  ζ_ek = Δp_damper / (0,5·ρ·v²)',
         'aciklama': 'Tasarım debisini tutturmak için düşük dirençli dala eklenmesi gereken kayıp.',
         'ornek': 'Δp_ortak 56,8 Pa, dal 30 Pa → damper 26,8 Pa (ζ ≈ 0,8)'},
        {'ad': 'Fan çalışma noktası', 'ifade': 'K·Q² = a - b·Q  →  Q = (-b + √(b² + 4·K·a)) / (2K)',
         'aciklama': 'Fan eğrisi iki noktadan (kapalı basınç, anma noktası) doğrusal kabul edilir.',
         'ornek': 'a = 90 Pa, b = 36 Pa/(m³/s), K = 81,7 → Q ≈ 0,86 m³/s (3100 m³/h)'},
    ],
    'standartlar': [
        {'kod': 'TS EN 12237', 'ad': 'Binalarda havalandırma — Kanal dayanımı ve sızdırmazlığı',
         'kapsam': 'Kanal sızdırmazlık sınıfı (hesapta ayrıca modellenmez)'},
        {'kod': 'ASHRAE Fundamentals', 'ad': 'Duct design — eşit sürtünme ve statik geri kazanım',
         'kapsam': 'Sürtünme ve yerel kayıp katsayıları'},
    ],
    'notlar': [
        'Kapalı çevrimli (loop) ağlarda klasik Hardy-Cross çevrim düzeltmesi gerekir; bu modül paralel dallı ağa odaklanır.',
        'Damper ζ değeri üretici kanat açısı tablosuyla eşleştirilmelidir.',
        'Fan eğrisi iki noktadan doğrusallaştırılır; gerçek eğri için üretici verisi kullanılmalıdır.',
    ],
},
})

MODUL_EK.update({
'enerji-saatlik_5r1c': {
    'baslik': 'Saatlik enerji simülasyonu — hesap notları',
    'yontem': (
        'Saatlik enerji hesabı, ISO 52016-1 sadeleştirilmiş 5R1C modeliyle bina ısı '
        'dengesini 8760 saat boyunca adım adım çözer: hava, yüzey ve kütle düğümleri '
        'arasındaki iletim, havalandırma ve kazançlar her saat güncellenir; ısıtma/'
        'soğutma yükü, set noktasını tutturan ideal (sınırsız kapasiteli) yük olarak '
        'doğrusal tersleme ile bulunur. Kütle düğümünün yıl başında kararlı olması '
        'için 20 günlük ısınma turu hesaba katılmadan çözülür. Güneş kazancı saatlik '
        'referans tablodan mevsimsel ölçeklenir; aylık sonuçlar TS EN ISO 52000-1 '
        'göstergelerine göre raporlanır.'),
    'formuller': [
        {'ad': 'Düğüm iletkenlikleri', 'ifade': 'H_tr_is = 3,45·A_tot ,  H_tr_ms = 9,1·A_m ,  H_tr_em = 1/(1/H_tr_op - 1/H_tr_ms)',
         'aciklama': 'A_m termal kütle alanı (varsayılan 2,5·A_taban). H_tr_em pencere varsayımıyla türetilir.',
         'ornek': 'A_m = 250 m² → H_tr_ms = 2275 W/K'},
        {'ad': 'Havalandırma iletkenliği', 'ifade': 'H_ve = ρ·c · n · V = 0,34 · n · V',
         'aciklama': 'n hava değişim sayısı (1/h), V hacim (m³). Sonuç W/K cinsindedir.',
         'ornek': '0,6 · 260 m³ → H_ve = 53 W/K'},
        {'ad': 'Kütle düğümü', 'ifade': 'T_m,t = [T_m,t-1·(C_m/3600 - 0,5·(H_tr_3 + H_tr_em)) + Φ_mtot] / [C_m/3600 + 0,5·(H_tr_3 + H_tr_em)]',
         'aciklama': 'C_m termal kapasite (J/K), Φ_mtot kütle düğümüne etkiyen toplam ısı akısı (ISO 13790 Ek C.4).',
         'ornek': 'C_m = 165 kJ/m²K · A_m, hafif-orta yapı'},
        {'ad': 'Yüzey ve hava düğümü', 'ifade': 'T_s = (H_tr_ms·T_m + Φ_st + H_tr_w·T_e + H_tr_1·(T_sup + Φ_ia/H_ve)) / (H_tr_ms + H_tr_w + H_tr_1)',
         'aciklama': 'Ardından T_air = (H_tr_is·T_s + H_ve·T_sup + Φ_ia)/(H_tr_is + H_ve) ile iç hava sıcaklığı bulunur.',
         'ornek': 'Serbest salınımda T_air = T_s ile dengelenir'},
        {'ad': 'İdeal ısıtma/soğutma yükü', 'ifade': 'Φ_HC = (T_set - T_air,serbest) · (H_tr_is + H_ve)',
         'aciklama': 'Sınırsız kapasiteli ideal sistem kabulü; yıllık enerji bu yükün saatlik toplamıdır.',
         'ornek': 'T_air = 18 °C, T_set = 21 °C → Φ = 3 · 553 ≈ 1,66 kW'},
    ],
    'standartlar': [
        {'kod': 'TS EN ISO 52016-1', 'ad': 'Binaların enerji performansı — Isıtma/soğutma ihtiyacı, saatlik yöntem',
         'kapsam': '5R1C direnç-kapasite ağı ve saatlik çözüm'},
        {'kod': 'TS EN ISO 13790', 'ad': 'Binaların enerji performansı — Aylık ve saatlik hesap yöntemleri',
         'kapsam': 'Düğüm dağılımı ve katsayılar (Ek C)'},
    ],
    'notlar': [
        'İklim verisi tasarım sıcaklıklarından türetilir; gerçek TMY/EPW dosyası kullanılmaz, sonuç karşılaştırma amaçlıdır.',
        'Güneş kazancı, yön bazlı saatlik ışınım tablosunun mevsimsel ölçeklenmesiyle bulunur.',
        'Hava değişim sayısı infiltrasyon ve mekanik havalandırmayı birlikte temsil eder; ısı geri kazanımı ayrıca modellenmez.',
        'Isıtma/soğutma enerjisi ideal sistem kabulüyle hesaplanır; sistem verimi (COP, kazan verimi) uygulanmaz.',
    ],
},
})

