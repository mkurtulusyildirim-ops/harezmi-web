from __future__ import annotations
import math, logging
logger = logging.getLogger(__name__)

class FizikselSabitler:
    g = 9.81
    R_hava = 287.05
    atmosfer_basinc = 101325

    @staticmethod
    def hava_yogunluk(T_K, P=atmosfer_basinc):
        return P / (FizikselSabitler.R_hava * T_K)

    @staticmethod
    def baca_gazi_yogunluk(T_K, M_baca=29.0, P=atmosfer_basinc):
        R_baca = 8314.0 / M_baca
        return P / (R_baca * T_K)

    @staticmethod
    def cp_baca_gazi(T_K):
        T_C = T_K - 273.15
        if T_C < 100:
            return 1.005
        elif T_C < 300:
            return 1.045
        elif T_C < 500:
            return 1.08
        else:
            return 1.12

    @staticmethod
    def viskozite_baca_gazi(T_K):
        mu0 = 1.716e-05
        T0 = 273.15
        S = 111.0
        return mu0 * (T_K / T0) ** 1.5 * (T0 + S) / (T_K + S)

    @staticmethod
    def isi_iletim_baca_gazi(T_K):
        T_C = T_K - 273.15
        return 0.024 + 7e-05 * T_C

class BacaWeb:

    def hesapla(self, yakit: str='Doğalgaz', guc: float=100.0, t_giris: float=160.0, t_dis: float=15.0, ruzgar: float=2.0, h: float=10.0, l_yatay: float=2.0, d: float=150.0, cidar: float=1.0, yalitim: float=50.0, puruz: float=0.045, dirsek: int=2, t_bag: int=0, zeta_giris: float=0.5, zeta_cikis: float=1.0, malzeme: str='AISI 316L', egim: float=3.0, cati: float=1.0, coklu: float=1.0):
        try:
            yakit = str(yakit)
            Q = float(str(guc))
            T_giris_C = float(str(t_giris))
            T_dis_C = float(str(t_dis))
            ruzgar = float(str(ruzgar))
            H = float(str(h))
            L_yatay = float(str(l_yatay))
            D = float(str(d)) / 1000.0
            cidar = float(str(cidar)) / 1000.0
            yalitim = float(str(yalitim)) / 1000.0
            puruz = float(str(puruz)) / 1000.0
            dirsek = int(str(dirsek))
            t_bag = int(str(t_bag))
            zeta_giris = float(str(zeta_giris))
            zeta_cikis = float(str(zeta_cikis))
            malzeme = str(malzeme)
            egim = float(str(egim))
            cati_mahya = float(str(cati))
            coklu_cihaz = float(str(coklu))
            yakit_veri = {'Doğalgaz': {'Hu': 34.6, 'V0': 9.5, 'lambda': 1.2, 'ciy': 55}, 'LPG': {'Hu': 46.0, 'V0': 11.5, 'lambda': 1.25, 'ciy': 50}, 'Fuel-Oil': {'Hu': 40.0, 'V0': 10.5, 'lambda': 1.3, 'ciy': 60}, 'Kömür': {'Hu': 28.0, 'V0': 8.0, 'lambda': 1.4, 'ciy': 65}, 'Biyokütle': {'Hu': 18.0, 'V0': 5.5, 'lambda': 1.5, 'ciy': 60}}
            veri = yakit_veri.get(yakit, yakit_veri['Doğalgaz'])
            verim = 0.9
            m_yakit = Q / (veri['Hu'] * 1000.0 * verim)
            m_hava = veri['V0'] * veri['lambda'] * m_yakit
            m_baca = m_yakit + m_hava
            T_giris = T_giris_C + 273.15
            T_dis = T_dis_C + 273.15
            T_cikis_tahmin = T_giris - 20.0
            T_ortalama = (T_giris + T_cikis_tahmin) / 2.0
            rho_baca = FizikselSabitler.baca_gazi_yogunluk(T_ortalama)
            cp = FizikselSabitler.cp_baca_gazi(T_ortalama) * 1000.0
            mu = FizikselSabitler.viskozite_baca_gazi(T_ortalama)
            k = FizikselSabitler.isi_iletim_baca_gazi(T_ortalama)
            A = math.pi * D ** 2 / 4.0
            if A <= 0:
                raise ValueError('Baca çapı sıfırdan büyük olmalıdır.')
                return
            v = m_baca / (rho_baca * A)
            Re = rho_baca * v * D / mu if mu > 0 else 0.0
            epsilon = puruz
            if Re < 2300:
                f = 64.0 / Re if Re > 0 else 0.0
            else:
                f = 0.02
                for _ in range(10):
                    f_new = (1.0 / (-2.0 * math.log10(epsilon / (3.7 * D) + 2.51 / (Re * math.sqrt(f))))) ** 2
                    if abs(f_new - f) < 1e-06:
                        f = f_new
                        break
                    f = f_new
            zeta_dirsek = 0.7 if dirsek > 0 else 0.0
            zeta_T = 1.0 if t_bag > 0 else 0.0
            zeta_toplam = zeta_giris + zeta_cikis + zeta_dirsek * dirsek + zeta_T * t_bag
            P_surtunme = f * ((H + L_yatay) / D) * (rho_baca * v ** 2 / 2.0) if D > 0 else 0.0
            P_yerel = zeta_toplam * (rho_baca * v ** 2 / 2.0)
            if coklu_cihaz > 1:
                P_yerel *= 1.0 + 0.2 * (coklu_cihaz - 1.0)
            P_toplam = P_surtunme + P_yerel
            rho_dis = FizikselSabitler.hava_yogunluk(T_dis)
            delta_rho = rho_dis - rho_baca
            P_cekis = 9.81 * H * delta_rho
            P_ruzgar = 0.5 * rho_dis * ruzgar ** 2 * 0.8
            P_cekis_efektif = P_cekis - P_ruzgar
            h_ic = self._ic_tasinim_katsayisi(T_giris, T_ortalama, D, v, mu, k)
            h_dis = self._dis_tasinim_katsayisi(T_dis, D, H, ruzgar)
            r1 = D / 2.0
            r2 = r1 + cidar
            r3 = r2 + yalitim
            R_ic = 1.0 / (h_ic * 2.0 * math.pi * r1 * H) if r1 > 0 and H > 0 else 0.0
            k_celik = 50.0
            R_duvar = math.log(r2 / r1) / (2.0 * math.pi * k_celik * H) if cidar > 0 and r1 > 0 else 0.0
            k_yalitim = 0.04
            R_yalitim = math.log(r3 / r2) / (2.0 * math.pi * k_yalitim * H) if yalitim > 0 and r2 > 0 else 0.0
            R_dis = 1.0 / (h_dis * 2.0 * math.pi * r3 * H) if r3 > 0 and H > 0 else 0.0
            R_toplam = R_ic + R_duvar + R_yalitim + R_dis
            Q_heat = (T_giris - T_dis) / R_toplam if R_toplam > 0 else 0.0
            dT = Q_heat / (m_baca * cp) if m_baca > 0 and cp > 0 else 0.0
            T_cikis = T_giris - dT
            T_cikis_C = T_cikis - 273.15
            ciy_noktasi = veri['ciy'] + 273.15
            yogusma = 'YOK' if T_giris > ciy_noktasi + 20.0 else 'VAR (asidik yoğuşma riski)'
            T_ic_yuzey = T_giris - Q_heat * R_ic if R_ic > 0 else T_giris
            T_ic_yuzey_C = T_ic_yuzey - 273.15
            emniyet_pay = 10.0
            fark = P_cekis_efektif - P_toplam
            durum = 'YETERLİ' if fark > emniyet_pay else 'YETERSİZ (çekiş yetersiz)'
            malzeme_oneri = {'Doğalgaz': 'AISI 316L veya PP', 'LPG': 'AISI 316L veya Alüminyum', 'Fuel-Oil': 'AISI 316L', 'Kömür': 'AISI 316L + astar', 'Biyokütle': 'AISI 316L veya seramik'}
            onerilen = malzeme_oneri.get(yakit, 'AISI 316L')
            malzeme_uygun = 'Uygun' if malzeme in onerilen else f'Önerilen: {onerilen}'
            egim_uygun = '(>=3 derece)' if egim >= 3 else '(>=3 derece gerekli)'
            cati_uygun = 'Uygun' if cati_mahya >= 0.8 else '(>=0.8 m gerekli)'
            temizlik = 'Zorunlu (baca dibinde temizleme kapağı)'
            sonuc_text = f'==============================================================\n     BACA HESAP RAPORU  (TS EN 13384-1, TS EN 15287-1)\n==============================================================\n\n[1] KAZAN VE YAKIT BİLGİLERİ\n--------------------------------------------------------------\n Yakıt               : {yakit}\n Isıl Güç            : {Q:.1f} kW\n Verim               : {verim * 100:.0f} %\n Yakıt Debisi        : {m_yakit * 3600:.2f} kg/h\n Baca Gazı Debisi    : {m_baca * 3600:.2f} kg/h\n Giriş Sıcaklığı     : {T_giris_C:.1f} °C\n Çıkış Sıcaklığı     : {T_cikis_C:.1f} °C\n Dış Hava            : {T_dis_C:.1f} °C\n Rüzgar Hızı         : {ruzgar:.1f} m/s\n\n[2] AKIŞ VE GEOMETRİ\n--------------------------------------------------------------\n Baca Yüksekliği     : {H:.1f} m\n Yatay Baca Uzunluğu : {L_yatay:.1f} m\n İç Çap              : {D * 1000:.0f} mm\n Cidar Kalınlığı     : {cidar * 1000:.1f} mm\n Yalıtım             : {yalitim * 1000:.1f} mm\n Pürüzlülük          : {puruz * 1000:.3f} mm\n Hız                 : {v:.2f} m/s\n Reynolds Sayısı     : {Re:.0f}\n Sürtünme Faktörü    : {f:.4f}\n\n[3] TERMAL ANALİZ (TS EN 13384-1 Madde 6.2.2)\n--------------------------------------------------------------\n Isı Kaybı           : {Q_heat:.0f} W\n İç Yüzey Sıcaklığı  : {T_ic_yuzey_C:.1f} °C\n Dış Yüzey Sıcaklığı : {T_dis + Q_heat * R_dis - 273.15:.1f} °C (tahmini)\n Yoğuşma Riski       : {yogusma}\n Çiğ Noktası         : {ciy_noktasi - 273.15:.1f} °C\n\n[4] BASINÇ ANALİZİ (Pa)  (TS EN 13384-1 Madde 6.2.1 ve 6.3)\n--------------------------------------------------------------\n Doğal Çekiş         : {P_cekis:.1f} Pa\n Rüzgar Etkisi       : {-P_ruzgar:.1f} Pa (azaltıcı)\n Efektif Çekiş       : {P_cekis_efektif:.1f} Pa\n Sürtünme Kaybı      : {P_surtunme:.1f} Pa\n Yerel Kayıp         : {P_yerel:.1f} Pa\n Toplam Kayıp        : {P_toplam:.1f} Pa\n Fark (Çekiş-Kayıp)  : {fark:.1f} Pa\n Sonuç               : {durum}\n\n[5] TASARIM KRİTERLERİ (TS EN 15287)\n--------------------------------------------------------------\n Malzeme             : {malzeme} -> {malzeme_uygun}\n Baca Eğimi          : {egim:.1f} derece -> {egim_uygun}\n Çatı Mahyası        : {cati_mahya:.2f} m -> {cati_uygun}\n Temizleme Menfezi   : {temizlik}\n Çoklu Cihaz         : {coklu_cihaz:.0f} adet\n\n[6] STANDART REFERANSLARI\n--------------------------------------------------------------\n TS EN 13384-1       : Boyutlandırma ve hesaplama yöntemleri\n TS EN 13384-2       : Çoklu bağlantılar için özel kurallar\n TS EN 15287-1       : Tasarım, kurulum ve işletme\n Yangın Yönetmeliği  : Baca güvenliği ve temizlik kuralları\n--------------------------------------------------------------'
            return {'guc_kw': Q, 'baca_yuksekligi_m': H, 'yatay_uzunluk_m': L_yatay, 'cap_mm': D * 1000.0, 'gaz_hizi_ms': v, 'efektif_cekis_pa': P_cekis_efektif, 'toplam_kayip_pa': P_toplam, 'fark_pa': fark, 'durum': durum, 'yogusma': yogusma, 'cikis_sicakligi_c': T_cikis_C}
        except ValueError as e:
            raise ValueError(f'Geçersiz sayısal değer: {e}')
        except Exception as e:
            logger.error(f'Baca hesabı hatası: {e}', exc_info=True)
            raise ValueError(f'Hesap hatası: {e}')

    def _ic_tasinim_katsayisi(self, T_g, T_f, D, v, mu, k):
        if D <= 0 or mu <= 0 or k <= 0:
            return 10.0
        Re = v * D / (mu / 1.3)
        Pr = 0.71
        if Re < 2300:
            Nu = 3.66
        else:
            Nu = 0.023 * Re ** 0.8 * Pr ** 0.4
        return Nu * k / D

    def _dis_tasinim_katsayisi(self, T_dis, D, H, ruzgar):
        h_nat = 5.0
        if ruzgar > 0:
            h_forced = 7.0 * ruzgar ** 0.8 / D ** 0.2 if D > 0 else 0.0
        else:
            h_forced = 0.0
        return h_nat + h_forced