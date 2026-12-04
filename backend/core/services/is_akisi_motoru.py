# core/services/is_akisi_motoru.py
# -*- coding: utf-8 -*-
"""
Harezmi MEP - Modüller Arası İş Akışı Motoru
Bir modül tamamlandığında, sıradaki mantıklı adımı önerir.
"""


class IsAkisiMotoru:
    """
    Her modülün tamamlanmasından sonra önerilecek adımlar.
    
    Format:
        "modul_anahtari": {
            "sonraki_adim": "bir_sonraki_modul",
            "mesaj": "Kullanıcıya gösterilecek sesli mesaj",
            "sebep": "Neden bu adım? (Harezmi MEP sohbetine yazılır)"
        }
    """

    IS_AKISI = {

        # =================================================================
        # ANA PROJE AKIŞI
        # =================================================================
        "proje_tanimi": {
            "sonraki_adim": "u_hesabi",
            "mesaj": "Proje künyesi tamamlandı. Şimdi yapı bileşenlerinin U-Değerlerini hesaplayalım mı?",
            "sebep": "Isı kaybı hesabı için U-Değerleri zorunludur."
        },
        "u_hesabi": {
            "sonraki_adim": "mahal_isi_kaybi",
            "mesaj": "U-Değeri hesaplandı ve kaydedildi. Şimdi mahallerin ısı kaybını hesaplayalım mı?",
            "sebep": "Mahal ısı kaybı, seçtiğiniz yapı bileşenlerini kullanacak."
        },
        "mahal_isi_kaybi": {
            "sonraki_adim": "radyator_secimi",
            "mesaj": "Mahal ısı kayıpları hesaplandı. Şimdi radyatör seçimine geçelim mi?",
            "sebep": "Isı kayıpları, radyatör kapasitelerini belirler."
        },

        # =================================================================
        # 6. ISIТМА ALT MODÜLLERİ
        # =================================================================
        "kazan_secimi": {
            "sonraki_adim": "baca_hesabi",
            "mesaj": "Kazan seçimi tamamlandı. Şimdi baca hesabını yapalım mı?",
            "sebep": "Baca çapı ve yüksekliği, kazan gücüne göre hesaplanır."
        },
        "baca_hesabi": {
            "sonraki_adim": "dogalgaz_boru_capi",
            "mesaj": "Baca hesabı tamamlandı. Şimdi doğalgaz boru çapını hesaplayalım mı?",
            "sebep": "Doğalgaz hattı, kazan debisine göre boyutlandırılır."
        },
        "dogalgaz_boru_capi": {
            "sonraki_adim": "genlesme_tanki",
            "mesaj": "Doğalgaz hattı hesaplandı. Şimdi genleşme tankını boyutlandıralım mı?",
            "sebep": "Genleşme tankı, sistem su hacmine göre hesaplanır."
        },
        "radyator_secimi": {
            "sonraki_adim": "isitma_boru_capi",
            "mesaj": "Radyatör seçimi tamamlandı. Şimdi ısıtma boru çaplarını hesaplayalım mı?",
            "sebep": "Boru çapları, radyatör debilerine göre hesaplanır."
        },
        "yerden_isitma": {
            "sonraki_adim": "isitma_boru_capi",
            "mesaj": "Yerden ısıtma hesabı tamamlandı. Şimdi ısıtma boru çaplarını hesaplayalım mı?",
            "sebep": "Boru çapları, yerden ısıtma devrelerine göre hesaplanır."
        },
        "isitma_boru_capi": {
            "sonraki_adim": "sirkulasyon_pompasi",
            "mesaj": "Isıtma boru çapları hesaplandı. Şimdi sirkülasyon pompasını seçelim mi?",
            "sebep": "Pompa seçimi, boru debilerine ve basınç kaybına göre yapılır."
        },
        "sirkulasyon_pompasi": {
            "sonraki_adim": "hidrolik_denge",
            "mesaj": "Sirkülasyon pompası seçildi. Şimdi hidrolik dengeyi kontrol edelim mi?",
            "sebep": "Hidrolik denge, pompa ve kolon basınçlarının eşitlenmesi için gereklidir."
        },
        "hidrolik_denge": {
            "sonraki_adim": "genlesme_tanki",
            "mesaj": "Hidrolik denge tamamlandı. Şimdi genleşme tankını hesaplayalım mı?",
            "sebep": "Genleşme tankı, sistem su hacmine göre hesaplanır."
        },
        "genlesme_tanki": {
            "sonraki_adim": "isi_pompasi",
            "mesaj": "Genleşme tankı hesaplandı. Isı pompası alternatifini de değerlendirelim mi?",
            "sebep": "Isı pompası, kazan sistemine enerji verimli bir alternatiftir."
        },
        "isi_pompasi": {
            "sonraki_adim": "substation",
            "mesaj": "Isı pompası seçildi. Şimdi substation (borulama & serpantin) hesabına geçelim mi?",
            "sebep": "Substation, ısı pompası ile sistem bağlantısını düzenler."
        },
        "substation": {
            "sonraki_adim": "akumulasyon",
            "mesaj": "Substation hesaplandı. Şimdi akümülasyon ve boyler hesabına geçelim mi?",
            "sebep": "Boyler, kullanım sıcak suyu ihtiyacını karşılar."
        },
        "akumulasyon": {
            "sonraki_adim": "isi_degistirici",
            "mesaj": "Boyler hesabı tamamlandı. Şimdi ısı değiştirici serpantini hesaplayalım mı?",
            "sebep": "Isı değiştirici, boyler ile ana sistem arasındaki transferi sağlar."
        },
        "isi_degistirici": {
            "sonraki_adim": "radyator_baglanti",
            "mesaj": "Isı değiştirici tamamlandı. Şimdi radyatör bağlantı detaylarına geçelim mi?",
            "sebep": "Bağlantı detayları, montaj metrajını belirler."
        },
        "radyator_baglanti": {
            "sonraki_adim": "hidrolik_denge",
            "mesaj": "Radyatör bağlantıları tamamlandı. Şimdi hidrolik denge hesabına geçelim mi?",
            "sebep": "Hidrolik denge, tüm sistemin düzgün çalışması için son adımdır."
        },
        "hidrolik_denge": {
            "sonraki_adim": "hakedis",
            "mesaj": "Isıtma sisteminin tüm hesapları tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, artık metraj ve hakediş hazırlanabilir."
        },

        # =================================================================
        # 7. SOĞUTMA ALT MODÜLLERİ
        # =================================================================
        "vrf_sistemleri": {
            "sonraki_adim": "chiller_hesabi",
            "mesaj": "VRF sistemleri tamamlandı. Chiller alternatifini de değerlendirelim mi?",
            "sebep": "Chiller, büyük kapasiteli soğutma için alternatif çözümdür."
        },
        "chiller_hesabi": {
            "sonraki_adim": "sogutma_kulesi",
            "mesaj": "Chiller seçildi. Şimdi soğutma kulesini boyutlandıralım mı?",
            "sebep": "Soğutma kulesi, chiller'in atık ısısını atar."
        },
        "sogutma_kulesi": {
            "sonraki_adim": "soguk_hava_deposu",
            "mesaj": "Soğutma kulesi hesaplandı. Şimdi soğuk hava deposunu boyutlandıralım mı?",
            "sebep": "Soğuk hava deposu, gıda/ilaç saklama için gerekir."
        },
        "soguk_hava_deposu": {
            "sonraki_adim": "hidronik_dengeleme",
            "mesaj": "Soğuk hava deposu tamamlandı. Şimdi hidronik dengelemeye geçelim mi?",
            "sebep": "Hidronik dengeleme, sistem basınç dengesini sağlar."
        },
        "hidronik_dengeleme": {
            "sonraki_adim": "hvac_otomasyonu",
            "mesaj": "Hidronik dengeleme tamamlandı. HVAC otomasyonuna geçelim mi?",
            "sebep": "Otomasyon, tüm soğutma sisteminin kontrolünü sağlar."
        },
        "hvac_otomasyonu": {
            "sonraki_adim": "hakedis",
            "mesaj": "Soğutma sistemi tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, metraj ve hakediş hazırlanabilir."
        },

        # =================================================================
        # 4. HAVALANDIRMA ALT MODÜLLERİ
        # =================================================================
        "otopark_havalandirma": {
            "sonraki_adim": "siginak_havalandirma",
            "mesaj": "Otopark havalandırması tamamlandı. Şimdi sığınak havalandırmasına geçelim mi?",
            "sebep": "Her iki mahal tipi de zorunlu havalandırma gerektirir."
        },
        "siginak_havalandirma": {
            "sonraki_adim": "asansor_basinclandirma",
            "mesaj": "Sığınak havalandırması tamamlandı. Asansör basınçlandırmasına geçelim mi?",
            "sebep": "Asansör kuyusu, yangın anında basınçlandırılmalıdır."
        },
        "asansor_basinclandirma": {
            "sonraki_adim": "merdiven_basinclandirma",
            "mesaj": "Asansör basınçlandırması tamamlandı. Merdiven basınçlandırmasına geçelim mi?",
            "sebep": "Merdiven boşluğu, kaçış yolu olarak basınçlandırılmalıdır."
        },
        "merdiven_basinclandirma": {
            "sonraki_adim": "siginak_taze_hava",
            "mesaj": "Merdiven basınçlandırması tamamlandı. Sığınak taze hava hesabına geçelim mi?",
            "sebep": "Sığınakta temiz hava girişi zorunludur."
        },
        "siginak_taze_hava": {
            "sonraki_adim": "kanal_hesabi",
            "mesaj": "Sığınak taze hava hesabı tamamlandı. Şimdi kanal boyutlandırmasına geçelim mi?",
            "sebep": "Kanal boyutları, tüm hava debilerine göre hesaplanır."
        },
        "kanal_hesabi": {
            "sonraki_adim": "klima_santrali_hesabi",
            "mesaj": "Kanal boyutları belirlendi. Şimdi klima santrali seçimine geçelim mi?",
            "sebep": "Klima santrali debisi, kanal boyutlarına bağlıdır."
        },
        "klima_santrali_hesabi": {
            "sonraki_adim": "hakedis",
            "mesaj": "Havalandırma sistemi tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, metraj ve hakediş hazırlanabilir."
        },

        # =================================================================
        # 8. HAVUZ ALT MODÜLLERİ
        # =================================================================
        "havuz_hacmi": {
            "sonraki_adim": "havuz_isi_kaybi",
            "mesaj": "Havuz hacmi hesaplandı. Şimdi ısı kaybı hesabına geçelim mi?",
            "sebep": "Isı kaybı, havuzun yüzey alanına ve sıcaklık farkına bağlıdır."
        },
        "havuz_isi_kaybi": {
            "sonraki_adim": "havuz_isitma",
            "mesaj": "Isı kaybı hesaplandı. Şimdi havuz ısıtma sistemini boyutlandıralım mı?",
            "sebep": "Isıtma kapasitesi, ısı kaybına göre belirlenir."
        },
        "havuz_isitma": {
            "sonraki_adim": "havuz_filtrasyon",
            "mesaj": "Isıtma sistemi seçildi. Şimdi filtrasyon sistemine geçelim mi?",
            "sebep": "Filtrasyon, havuz suyunun hijyeni için zorunludur."
        },
        "havuz_filtrasyon": {
            "sonraki_adim": "havuz_pompa",
            "mesaj": "Filtrasyon hesaplandı. Şimdi havuz pompasını seçelim mi?",
            "sebep": "Pompa debisi, filtrasyon debisine göre belirlenir."
        },
        "havuz_pompa": {
            "sonraki_adim": "havuz_sirkulasyon",
            "mesaj": "Havuz pompası seçildi. Şimdi sirkülasyon hesabına geçelim mi?",
            "sebep": "Sirkülasyon, suyun havuzda homojen dağılımını sağlar."
        },
        "havuz_sirkulasyon": {
            "sonraki_adim": "havuz_boru",
            "mesaj": "Sirkülasyon hesaplandı. Şimdi boru çaplarını belirleyelim mi?",
            "sebep": "Boru çapları, sirkülasyon debisine göre hesaplanır."
        },
        "havuz_boru": {
            "sonraki_adim": "havuz_kimyasal",
            "mesaj": "Boru çapları belirlendi. Şimdi kimyasal dozaj sistemine geçelim mi?",
            "sebep": "Kimyasal dozaj, su kalitesi için zorunludur."
        },
        "havuz_kimyasal": {
            "sonraki_adim": "havuz_nem_alma",
            "mesaj": "Kimyasal dozaj tamamlandı. Şimdi nem alma hesabına geçelim mi?",
            "sebep": "Kapalı havuzlarda nem kontrolü zorunludur."
        },
        "havuz_nem_alma": {
            "sonraki_adim": "havuz_buhar",
            "mesaj": "Nem alma hesaplandı. Şimdi buhar entegrasyonuna geçelim mi?",
            "sebep": "Havuz buharı, ısıtma sistemiyle entegre edilmelidir."
        },
        "havuz_buhar": {
            "sonraki_adim": "havuz_su_dengesi",
            "mesaj": "Buhar entegrasyonu tamamlandı. Şimdi su dengesi hesabına geçelim mi?",
            "sebep": "Su dengesi, buharlaşma ve taze su ihtiyacını belirler."
        },
        "havuz_su_dengesi": {
            "sonraki_adim": "sus_fiskiye",
            "mesaj": "Su dengesi tamamlandı. Şimdi süs fıskiyesi hesabına geçelim mi?",
            "sebep": "Süs fıskiyeleri, dekoratif amaçlı su sistemleridir."
        },
        "sus_fiskiye": {
            "sonraki_adim": "hakedis",
            "mesaj": "Havuz sistemi tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, metraj ve hakediş hazırlanabilir."
        },

        # =================================================================
        # 9. SIHHİ TESİSAT ALT MODÜLLERİ
        # =================================================================
        "hidrofor_hesabi": {
            "sonraki_adim": "su_deposu",
            "mesaj": "Hidrofor seçildi. Şimdi su deposu hacmini hesaplayalım mı?",
            "sebep": "Su deposu, hidrofor debisine ve rezerv süresine bağlıdır."
        },
        "su_deposu": {
            "sonraki_adim": "temiz_su_boru_capi",
            "mesaj": "Su deposu hesaplandı. Şimdi temiz su boru çaplarını hesaplayalım mı?",
            "sebep": "Boru çapları, hidrofor debisine göre hesaplanır."
        },
        "temiz_su_boru_capi": {
            "sonraki_adim": "sicak_su_sirkulasyon",
            "mesaj": "Temiz su boruları boyutlandırıldı. Şimdi sıcak su sirkülasyonuna geçelim mi?",
            "sebep": "Sıcak su sirkülasyonu, kullanım noktalarına anlık sıcak su sağlar."
        },
        "sicak_su_sirkulasyon": {
            "sonraki_adim": "pis_su_tesistati",
            "mesaj": "Sıcak su sirkülasyonu tamamlandı. Şimdi pis su tesisatına geçelim mi?",
            "sebep": "Pis su, sıhhi tesisatın ayrılmaz bir parçasıdır."
        },
        "pis_su_tesistati": {
            "sonraki_adim": "yagmur_inis_borulari",
            "mesaj": "Pis su tesisatı tamamlandı. Şimdi yağmur iniş borularına geçelim mi?",
            "sebep": "Yağmur suyu, çatı drenajı için gereklidir."
        },
        "yagmur_inis_borulari": {
            "sonraki_adim": "yagmur_suyu_toplama",
            "mesaj": "Yağmur iniş boruları tamamlandı. Şimdi yağmur suyu toplama hesabına geçelim mi?",
            "sebep": "Yağmur suyu geri kazanımı, sürdürülebilirlik için önemlidir."
        },
        "yagmur_suyu_toplama": {
            "sonraki_adim": "gri_su_hesabi",
            "mesaj": "Yağmur suyu toplama tamamlandı. Şimdi gri su geri kazanımına geçelim mi?",
            "sebep": "Gri su, rezervuar ve sulama için kullanılabilir."
        },
        "gri_su_hesabi": {
            "sonraki_adim": "bahce_sulama_hidroforu",
            "mesaj": "Gri su sistemi tamamlandı. Bahçe sulama hidroforuna geçelim mi?",
            "sebep": "Peyzaj sulama, gri su ile beslenebilir."
        },
        "bahce_sulama_hidroforu": {
            "sonraki_adim": "peyzaj_hidrofor",
            "mesaj": "Bahçe sulama hesabı tamamlandı. Peyzaj hidroforuna geçelim mi?",
            "sebep": "Peyzaj hidroforu, yeşil alanların sulanması için gerekir."
        },
        "peyzaj_hidrofor": {
            "sonraki_adim": "hakedis",
            "mesaj": "Sıhhi tesisat tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, metraj ve hakediş hazırlanabilir."
        },

        # =================================================================
        # 10. YANGIN ALT MODÜLLERİ
        # =================================================================
        "sprinkler_tipi_yerlesimi": {
            "sonraki_adim": "yangin_boru_capi",
            "mesaj": "Sprinkler yerleşimi tamamlandı. Şimdi yangın boru çaplarını hesaplayalım mı?",
            "sebep": "Boru çapları, sprinkler debilerine göre hesaplanır."
        },
        "yangin_boru_capi": {
            "sonraki_adim": "yangin_pompasi",
            "mesaj": "Yangın boru çapları hesaplandı. Şimdi yangın pompasını seçelim mi?",
            "sebep": "Pompa debisi, boru debilerine göre belirlenir."
        },
        "yangin_pompasi": {
            "sonraki_adim": "yangin_su_deposu",
            "mesaj": "Yangın pompası seçildi. Şimdi yangın su deposu hesabını yapalım mı?",
            "sebep": "Depo hacmi, pompa debisine ve yangın süresine bağlıdır."
        },
        "yangin_su_deposu": {
            "sonraki_adim": "yangin_hidrolik",
            "mesaj": "Yangın su deposu hesaplandı. Şimdi hidrolik hesabı yapalım mı?",
            "sebep": "Hidrolik hesap, pompa basıncını ve boru çaplarını belirler."
        },
        "yangin_hidrolik": {
            "sonraki_adim": "yangin_dolabi",
            "mesaj": "Hidrolik hesap tamamlandı. Yangın dolabı seçimine geçelim mi?",
            "sebep": "Dolap tipi ve sayısı, hidrolik hesaba göre belirlenir."
        },
        "yangin_dolabi": {
            "sonraki_adim": "hidrant",
            "mesaj": "Yangın dolabı seçildi. Şimdi hidrant seçimine geçelim mi?",
            "sebep": "Hidrant, dış yangın müdahalesi için gereklidir."
        },
        "hidrant": {
            "sonraki_adim": "yangin_damperi",
            "mesaj": "Hidrant seçildi. Şimdi yangın damperi hesabına geçelim mi?",
            "sebep": "Damper, kanal geçişlerinde yangın yayılımını önler."
        },
        "yangin_damperi": {
            "sonraki_adim": "yangin_algilama",
            "mesaj": "Yangın damperi tamamlandı. Şimdi yangın algılama sistemine geçelim mi?",
            "sebep": "Algılama sistemi, erken uyarı için zorunludur."
        },
        "yangin_algilama": {
            "sonraki_adim": "sondurme_gazli",
            "mesaj": "Yangın algılama tamamlandı. Söndürme gazlı sistemine geçelim mi?",
            "sebep": "Gazlı söndürme, veri merkezleri gibi özel alanlar için gereklidir."
        },
        "sondurme_gazli": {
            "sonraki_adim": "hakedis",
            "mesaj": "Yangın sistemi tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, metraj ve hakediş hazırlanabilir."
        },

        # =================================================================
        # 11. BUHAR ALT MODÜLLERİ
        # =================================================================
        "buhar_kazani": {
            "sonraki_adim": "buhar_hatti_boru_capi",
            "mesaj": "Buhar kazanı seçildi. Şimdi buhar hattı boru çapını hesaplayalım mı?",
            "sebep": "Boru çapı, buhar debisine bağlıdır."
        },
        "buhar_hatti_boru_capi": {
            "sonraki_adim": "buhar_boru_yalitim",
            "mesaj": "Buhar hattı boru çapı hesaplandı. Şimdi yalıtım hesabına geçelim mi?",
            "sebep": "Yalıtım, buhar kaybını önler ve enerji tasarrufu sağlar."
        },
        "buhar_boru_yalitim": {
            "sonraki_adim": "kondens_tanki",
            "mesaj": "Buhar yalıtımı hesaplandı. Şimdi kondens tankı ve pompasına geçelim mi?",
            "sebep": "Kondens geri kazanımı, enerji verimliliği için önemlidir."
        },
        "kondens_tanki": {
            "sonraki_adim": "buhar_kullanim",
            "mesaj": "Kondens sistemi tamamlandı. Buhar kullanım ekipmanlarına geçelim mi?",
            "sebep": "Kullanım ekipmanları, buhar dağıtım noktalarıdır."
        },
        "buhar_kullanim": {
            "sonraki_adim": "hakedis",
            "mesaj": "Buhar sistemi tamamlandı! Hakediş & Keşif modülüne geçelim mi?",
            "sebep": "Tüm hesaplar bitti, metraj ve hakediş hazırlanabilir."
        },
    }

    # =====================================================================
    # MODÜL GÖRÜNTÜLEME İSİMLERİ (Sekme geçişi için)
    # =====================================================================
    MODUL_GOSTERIM = {
        # Ana proje
        "proje_tanimi": "proje tanımı",
        "u_hesabi": "u değeri",
        "mahal_isi_kaybi": "ısı kaybı",
        # Isıtma
        "kazan_secimi": "ısıtma",
        "baca_hesabi": "ısıtma",
        "dogalgaz_boru_capi": "ısıtma",
        "radyator_secimi": "ısıtma",
        "yerden_isitma": "ısıtma",
        "isitma_boru_capi": "ısıtma",
        "sirkulasyon_pompasi": "ısıtma",
        "hidrolik_denge": "ısıtma",
        "genlesme_tanki": "ısıtma",
        "isi_pompasi": "ısıtma",
        "substation": "ısıtma",
        "akumulasyon": "ısıtma",
        "isi_degistirici": "ısıtma",
        "radyator_baglanti": "ısıtma",
        "hidrolik_denge": "ısıtma",
        # Soğutma
        "vrf_sistemleri": "soğutma",
        "chiller_hesabi": "soğutma",
        "sogutma_kulesi": "soğutma",
        "soguk_hava_deposu": "soğutma",
        "hidronik_dengeleme": "soğutma",
        "hvac_otomasyonu": "soğutma",
        # Havalandırma
        "otopark_havalandirma": "havalandırma",
        "siginak_havalandirma": "havalandırma",
        "asansor_basinclandirma": "havalandırma",
        "merdiven_basinclandirma": "havalandırma",
        "siginak_taze_hava": "havalandırma",
        "kanal_hesabi": "havalandırma",
        "klima_santrali_hesabi": "klima santrali",
        # Havuz
        "havuz_hacmi": "havuz",
        "havuz_isi_kaybi": "havuz",
        "havuz_isitma": "havuz",
        "havuz_filtrasyon": "havuz",
        "havuz_pompa": "havuz",
        "havuz_sirkulasyon": "havuz",
        "havuz_boru": "havuz",
        "havuz_kimyasal": "havuz",
        "havuz_nem_alma": "havuz",
        "havuz_buhar": "havuz",
        "havuz_su_dengesi": "havuz",
        "sus_fiskiye": "havuz",
        # Sıhhi
        "hidrofor_hesabi": "sıhhi tesisat",
        "su_deposu": "sıhhi tesisat",
        "temiz_su_boru_capi": "sıhhi tesisat",
        "sicak_su_sirkulasyon": "sıhhi tesisat",
        "pis_su_tesistati": "sıhhi tesisat",
        "yagmur_inis_borulari": "sıhhi tesisat",
        "yagmur_suyu_toplama": "sıhhi tesisat",
        "gri_su_hesabi": "sıhhi tesisat",
        "bahce_sulama_hidroforu": "sıhhi tesisat",
        "peyzaj_hidrofor": "sıhhi tesisat",
        # Yangın
        "sprinkler_tipi_yerlesimi": "yangın",
        "yangin_boru_capi": "yangın",
        "yangin_pompasi": "yangın",
        "yangin_su_deposu": "yangın",
        "yangin_hidrolik": "yangın",
        "yangin_dolabi": "yangın",
        "hidrant": "yangın",
        "yangin_damperi": "yangın",
        "yangin_algilama": "yangın",
        "sondurme_gazli": "yangın",
        # Buhar
        "buhar_kazani": "buhar",
        "buhar_hatti_boru_capi": "buhar",
        "buhar_boru_yalitim": "buhar",
        "kondens_tanki": "buhar",
        "buhar_kullanim": "buhar",
        # Hakediş
        "hakedis": "hakediş",
    }

    @classmethod
    def sonraki_adim_oner(cls, mevcut_modul):
        """
        Mevcut modül tamamlandığında, sıradaki mantıklı adımı önerir.
        
        Args:
            mevcut_modul: str - Tamamlanan modül anahtarı
        
        Returns:
            tuple: (sonraki_modul, mesaj, sebep) veya None
        """
        akis = cls.IS_AKISI.get(mevcut_modul)
        if akis:
            return akis.get("sonraki_adim"), akis.get("mesaj"), akis.get("sebep")
        return None

    @classmethod
    def akis_listesi(cls):
        """Tüm iş akışını listeler (debug için)."""
        return cls.IS_AKISI

    @classmethod
    def modul_gosterim_adi(cls, modul_kodu):
        """Modül kodunu sekme geçişi için görünen isme çevirir."""
        return cls.MODUL_GOSTERIM.get(modul_kodu, modul_kodu)