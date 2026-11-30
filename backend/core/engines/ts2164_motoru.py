# hesaplama_motoru.py
from typing import Dict, Optional, List
from config import Config

class TS2164HesaplamaMotoru:
    """TS 2164 standardına göre ısı kaybı hesaplama motoru (Güncellenmiş)"""

    # ------------------------------------------------------------------
    # D Değeri ve ZD Oranı (Mevcut, korundu)
    # ------------------------------------------------------------------
    @staticmethod
    def d_degeri_hesapla(q0_toplam: float, alan_toplam: float, dt: float) -> float:
        if alan_toplam > 0 and dt > 0:
            return q0_toplam / (alan_toplam * dt)
        return 0.0

    @staticmethod
    def d_araligi_bul(d_degeri: float) -> str:
        if d_degeri <= 0.34:
            return "0,11-0,34"
        elif 0.35 <= d_degeri <= 0.80:
            return "0,35-0,8"
        elif 0.81 <= d_degeri <= 1.73:
            return "0,81-1,73"
        else:
            return "1,74>"

    @staticmethod
    def zd_orani_bul(isletme_id: int, d_araligi: str) -> float:
        zd_tablosu = {
            1: {"0,11-0,34": 7, "0,35-0,8": 7, "0,81-1,73": 7, "1,74>": 7},
            2: {"0,11-0,34": 20, "0,35-0,8": 15, "0,81-1,73": 15, "1,74>": 15},
            3: {"0,11-0,34": 30, "0,35-0,8": 25, "0,81-1,73": 20, "1,74>": 15}
        }
        return zd_tablosu.get(isletme_id, {}).get(d_araligi, 7)

    # ------------------------------------------------------------------
    # Yeni: Kat ve Yükseklik Zammı (ZH) - TS 2164 Tablo 2
    # ------------------------------------------------------------------
    @staticmethod
    def zh_hesapla(toplam_kat: int, bulundugu_kat: int, mahal_yukseklik: float) -> float:
        """
        TS 2164 Tablo 2'ye göre yükseklik zammı (ZH) hesaplar.
        Dönüş: yüzde (%) olarak
        """
        # Temel kural: her 3 metrede %5 zam (kabul edilen yaklaşım)
        # Ancak standart tablosu daha detaylı, burada basitleştirilmiş versiyon
        if toplam_kat <= 1:
            return 0.0

        # Çatı katı veya en üst kat özel
        if bulundugu_kat == toplam_kat:
            return 10.0 if toplam_kat >= 4 else 5.0

        # Yüksek katlı binalarda alt katlar
        if toplam_kat >= 6 and bulundugu_kat <= 2:
            return 0.0

        # Genel yaklaşım: yükseklik arttıkça artar
        if mahal_yukseklik <= 3.0:
            return 0.0
        elif mahal_yukseklik <= 4.0:
            return 5.0
        elif mahal_yukseklik <= 5.0:
            return 10.0
        elif mahal_yukseklik <= 6.0:
            return 15.0
        else:
            return 20.0

    # ------------------------------------------------------------------
    # Kat Zammı (Zw) - Mevcut, korundu
    # ------------------------------------------------------------------
    @staticmethod
    def kat_zam_orani_bul(toplam_kat: int, bulundugu_kat: int) -> int:
        if toplam_kat <= 0 or bulundugu_kat <= 0:
            return 0
        if toplam_kat <= 3:
            return 0
        elif 4 <= toplam_kat <= 5:
            if bulundugu_kat <= toplam_kat - 2:
                return 0
            elif bulundugu_kat == toplam_kat - 1:
                return 5
            else:
                return 10
        elif 6 <= toplam_kat <= 9:
            if bulundugu_kat <= toplam_kat - 4:
                return 0
            elif bulundugu_kat <= toplam_kat - 2:
                return 5
            elif bulundugu_kat == toplam_kat - 1:
                return 7
            else:
                return 10
        else:  # 10+
            if bulundugu_kat <= toplam_kat - 5:
                return 0
            elif bulundugu_kat <= toplam_kat - 3:
                return 5
            elif bulundugu_kat <= toplam_kat - 2:
                return 7
            elif bulundugu_kat == toplam_kat - 1:
                return 12
            else:
                return 15

    # ------------------------------------------------------------------
    # Yön Zammı - Mevcut, korundu
    # ------------------------------------------------------------------
    @staticmethod
    def yon_zami_bul(yon: str) -> int:
        return Config.YON_ZAMLARI.get(yon, 0)

    # ------------------------------------------------------------------
    # Yeni: Isı Köprüsü Hesabı (ψ, χ)
    # ------------------------------------------------------------------
    @staticmethod
    def isi_koprusu_ekle(
        psi: float,          # W/mK
        chi: float,          # W/K
        psi_uzunluk: float,  # metre
        chi_adet: int        # adet
    ) -> float:
        """
        TS EN ISO 13789 uyumlu doğrusal ve noktasal ısı köprüsü ek yükünü hesaplar.
        Dönüş: Ek ısı kaybı (W) (referans alan 1 m² için)
        """
        return (psi * psi_uzunluk) + (chi * chi_adet)

    # ------------------------------------------------------------------
    # Yeni: Komşu Hacim Isı Kaybı
    # ------------------------------------------------------------------
    @staticmethod
    def komşu_isi_kaybi(
        a_komşu: float,      # m²
        u_değeri: float,     # W/m²K
        ti: float,           # mahal iç sıcaklık
        t_komşu: float       # komşu hacim sıcaklığı
    ) -> float:
        """Komşu hacimden geçen ısı kaybı (W)"""
        dt = ti - t_komşu
        return a_komşu * u_değeri * max(dt, 0.0)

    # ------------------------------------------------------------------
    # Yeni: Zemin Temaslı Döşeme Düzeltmesi (D_zem)
    # ------------------------------------------------------------------
    @staticmethod
    def zemin_düzeltmesi(
        alan: float,
        u_değeri: float,
        dt: float,
        d_değeri: float,
        zemin_katsayısı: float = 0.85   # TS 2164 önerilen yaklaşım
    ) -> float:
        """Zemin temaslı elemanlar için ek düzeltme"""
        return alan * u_değeri * dt * (1 - zemin_katsayısı)

    # ------------------------------------------------------------------
    # Yeni: Mekanik Havalandırma Isı Kaybı
    # ------------------------------------------------------------------
    @staticmethod
    def mekanik_havalandirma_isi(
        debi: float,         # m³/h
        ti: float,
        td: float,
        verim: float = 0.0   # ısı geri kazanım verimi (0-1)
    ) -> float:
        """
        Mekanik havalandırma besleme/egzoz ısı kaybı.
        cp = 1200 J/m³K (varsayılan)
        """
        dt = ti - td
        if dt <= 0:
            return 0.0
        q = (1200 * debi * dt) / 3600.0
        if verim > 0:
            q = q * (1 - verim)
        return q

    # ------------------------------------------------------------------
    # Yeni: Isıtılmayan Hacim Sıcaklık Düzeltmesi
    # ------------------------------------------------------------------
    @staticmethod
    def isitilmayan_hacim_dt(ti: float, td: float, fark: float = 5.0) -> float:
        """
        Isıtılmayan hacimler için ΔT düzeltmesi.
        fark: dış sıcaklığa göre artış (varsayılan 5°C)
        """
        return ti - (td + fark)

    # ------------------------------------------------------------------
    # Ana Eleman Isı Kaybı (Güncellendi: ψ, χ, ZH yeni)
    # ------------------------------------------------------------------
    @staticmethod
    def eleman_isi_kaybi_hesapla(
        net_alan: float,
        u_degeri: float,
        dt: float,
        yon: str = "-",
        zd_orani: float = 7.0,
        zw_orani: float = 0.0,
        zh_orani: float = 0.0,        # artık ZH buraya gelir (yeni hesaplanmış)
        eleman_tipi: str = "",
        psi: float = 0.0,             # YENİ
        chi: float = 0.0,             # YENİ
        psi_uzunluk: float = 0.0,     # YENİ
        chi_adet: int = 0,            # YENİ
        zemin_temasli: bool = False,  # YENİ
        d_degeri: float = 0.0         # YENİ (zemin düzeltmesi için)
    ) -> Dict[str, float]:
        q0 = net_alan * u_degeri * dt

        # Dış cephe kontrolü
        is_dis_cephe = yon != "-" and "İD" not in eleman_tipi and "DÖ" not in eleman_tipi and "İK" not in eleman_tipi

        # Yön zammı (sadece dış cephe)
        zh = TS2164HesaplamaMotoru.yon_zami_bul(yon) if is_dis_cephe else 0
        zw = zw_orani if is_dis_cephe else 0
        zd = zd_orani if is_dis_cephe else 0

        # Zemin temaslı ise ayrı düzeltme
        zemin_ek = 0.0
        if zemin_temasli and is_dis_cephe:
            zemin_ek = TS2164HesaplamaMotoru.zemin_düzeltmesi(
                net_alan, u_degeri, dt, d_degeri
            )

        # Isı köprüsü ek yükü
        kopru_ek = TS2164HesaplamaMotoru.isi_koprusu_ekle(psi, chi, psi_uzunluk, chi_adet) * dt  # W/K × K = W

        # Toplam zam (yüzdeler)
        z_toplam = zh + zw + zd + zh_orani
        q_zamli = q0 * (1 + (z_toplam / 100.0))

        # Nihai: zamlı + köprü + zemin ek
        q_nihai = q_zamli + kopru_ek + zemin_ek

        return {
            'q_zamsiz': q0,
            'zh': zh,
            'zw': zw,
            'zh_hacimsel': zh_orani,
            'zd': zd,
            'z_toplam': z_toplam,
            'kopru_ek': kopru_ek,
            'zemin_ek': zemin_ek,
            'q_nihai': q_nihai
        }

    # ------------------------------------------------------------------
    # DT Hesabı (Güncellendi: ısıtılmayan hacim desteği)
    # ------------------------------------------------------------------
    @staticmethod
    def dt_hesapla(
        ti: float,
        td: float,
        dt_manuel: Optional[float] = None,
        isitilmayan_hacim: bool = False,
        hacim_sicaklik_farki: float = 5.0
    ) -> float:
        if dt_manuel is not None:
            return dt_manuel
        if isitilmayan_hacim:
            return ti - (td + hacim_sicaklik_farki)
        return ti - td

    # ------------------------------------------------------------------
    # Sızıntı Isı Kaybı (Qe) - Mevcut, korundu
    # ------------------------------------------------------------------
    @staticmethod
    def sizinti_isi_kaybi_hesapla(
        fuga_toplam: float,
        a_katsayisi: float,
        R_katsayisi: float,
        dt: float,
        ze: float = 1.0,
        em: float = 1.0
    ) -> float:
        return fuga_toplam * a_katsayisi * R_katsayisi * dt * ze * em