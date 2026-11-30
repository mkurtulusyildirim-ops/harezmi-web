# services/bom_generator.py
class BOMGenerator:
    def __init__(self, ana_uygulama):
        self.ana_uygulama = ana_uygulama
        self.malzeme_listesi = []

    def rapor_olustur(self):
        """Tüm sekmelerdeki mevcut verileri tarar ve genel bir malzeme özeti çıkarır."""
        
        # 1. Isıtma Yükü Özeti (Sekme 2 & 5)
        toplam_yuk = 0
        mahal_adi_listesi = []
        for adi, mahal in self.ana_uygulama.mahaller.items():
            q = getattr(mahal, 'isitma_yuku', 0)
            toplam_yuk += q
            mahal_adi_listesi.append(f"{adi}: {q:.1f} W")
            
        self.malzeme_listesi.append({
            "kategori": "ISITMA TESİSATI",
            "urun": "Toplam Isıtma Yükü",
            "ozellik": f"{toplam_yuk:.1f} W",
            "adet": 1
        })
        self.malzeme_listesi.append({
            "kategori": "ISITMA TESİSATI",
            "urun": "Hesaplanan Mahaller",
            "ozellik": ", ".join(mahal_adi_listesi[:5]) + (" ..." if len(mahal_adi_listesi)>5 else ""),
            "adet": len(mahal_adi_listesi)
        })

        # 2. Havalandırma Debi Özeti (Sekme 4)
        toplam_taze = 0
        toplam_egzoz = 0
        for veri in self.ana_uygulama.havalandirma_verileri:
            toplam_taze += veri.get("toplam_taze", 0)
            toplam_egzoz += veri.get("toplam_egzoz", 0)
            
        self.malzeme_listesi.append({
            "kategori": "HAVALANDIRMA TESİSATI",
            "urun": "Toplam Taze Hava Debisi",
            "ozellik": f"{toplam_taze:.1f} m³/h",
            "adet": 1
        })
        self.malzeme_listesi.append({
            "kategori": "HAVALANDIRMA TESİSATI",
            "urun": "Toplam Egzoz Debisi",
            "ozellik": f"{toplam_egzoz:.1f} m³/h",
            "adet": 1
        })

        # 3. Sıhhi Tesisat Özeti (Sekme 8)
        su_deposu_verileri = getattr(self.ana_uygulama, 'su_deposu_verileri', {})
        if su_deposu_verileri:
            self.malzeme_listesi.append({
                "kategori": "SIHHİ TESİSAT",
                "urun": f"{su_deposu_verileri.get('tip', 'Su Deposu')}",
                "ozellik": f"{su_deposu_verileri.get('hacim_m3', 0):.2f} m³ ({su_deposu_verileri.get('malzeme', '')})",
                "adet": 1
            })

        # 4. YENİ: Klima Santrali Özeti (Sekme 13)
        klima_verileri = getattr(self.ana_uygulama, 'klima_santrali_verileri', [])
        if klima_verileri:
            for idx, kv in enumerate(klima_verileri, 1):
                self.malzeme_listesi.append({
                    "kategori": "KLİMA SANTRALİ",
                    "urun": f"{kv.get('TAG', 'AHU')} ({kv.get('Mahal', '')})",
                    "ozellik": f"Debi: {kv.get('Debi_m3h', 0):.0f} m³/h | Soğutma: {kv.get('Sogutma_kcal', 0):.0f} kcal/h",
                    "adet": 1
                })

        return self.malzeme_listesi