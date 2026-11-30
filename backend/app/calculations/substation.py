# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)

class SubStationBorulamaFrame:
    DN_LISTESI = [15, 20, 25, 32, 40, 50, 65, 80, 100, 125, 150, 200, 250, 300]

    def harici_borulama_hesapla(self, devre: str='Primer (Birincil)', Q_kw: float=100.0, dt: float=20.0, malzeme: str='Çelik (S235)', les: float=50.0, v_max: float=2.0, epsilon_mm: float=0.045, emniyet_yuzde: float=10.0) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve otomasyon motorları için programatik hesaplama ve dict çıktı API metodu.
        """
        try:
            Q = Q_kw * 1000.0
            epsilon = epsilon_mm / 1000.0
            emniyet = emniyet_yuzde / 100.0
            if any((x <= 0 for x in (Q, dt, les, v_max))):
                return {'basarili': False, 'hata': 'Tüm değerler pozitif olmalıdır.'}
            rho, cp, nu = (1000.0, 4180.0, 1e-06)
            m_dot = Q / (cp * dt)
            V_dot = m_dot / rho
            V_dot_m3h = V_dot * 3600.0
            A = V_dot / v_max
            D_hesap = math.sqrt(4 * A / math.pi)
            dn_mm = min([dn for dn in self.DN_LISTESI if dn / 1000 >= D_hesap], default=self.DN_LISTESI[-1])
            D = dn_mm / 1000.0
            A_gercek = math.pi * D ** 2 / 4.0
            v_gercek = V_dot / A_gercek
            Re = v_gercek * D / nu if D > 0 else 0
            if Re < 2300:
                f = 64 / Re if Re > 0 else 0
            else:
                f = (-1.8 * math.log10((epsilon / D / 3.7) ** 1.11 + 6.9 / Re)) ** (-2)
            h_f = f * (les / D) * v_gercek ** 2 / (2 * 9.81) if D > 0 else 0
            h_yerel = h_f * 0.3
            h_toplam = h_f + h_yerel
            h_toplam_em = h_toplam * (1 + emniyet)
            delta_p_bar = h_toplam_em * 0.0981
            if v_gercek < 0.5:
                hiz_durum = 'Düşük (boru çapı büyük, maliyetli)'
            elif v_gercek < 1.5:
                hiz_durum = 'Optimal (ekonomik ve düşük gürültü)'
            elif v_gercek < 2.5:
                hiz_durum = 'Kabul edilebilir (biraz gürültülü)'
            else:
                hiz_durum = 'Yüksek (aşındırıcı, gürültülü, revize edilmeli)'
            malzeme_oneri = 'Çelik (S235) veya Sıcak Daldız Galvaniz' if devre == 'Primer (Birincil)' and dn_mm >= 50 else 'Bakır veya PEX (esnek)' if devre == 'Primer (Birincil)' else 'PEX veya PP-R (plastik)'
            rapor_metni = f'\n╔══════════════════════════════════════════════════════════════════════╗\n║               SUB-STATION BORULAMA HESAP RAPORU                     ║\n╚══════════════════════════════════════════════════════════════════════╝\n\n📌 SİSTEM BİLGİLERİ\n  Devre Tipi           : {devre}\n  Isı Yükü             : {Q_kw:.2f} kW\n  ΔT                   : {dt:.1f} K\n  Debi                 : {V_dot_m3h:.3f} m³/h\n\n🔧 BORU HATTI\n  Malzeme              : {malzeme}\n  Eşdeğer Uzunluk      : {les:.1f} m\n  Pürüzlülük           : {epsilon_mm:.3f} mm\n\n📐 BORU ÇAPI\n  Hesaplanan           : {D_hesap * 1000:.1f} mm\n  Seçilen DN           : DN {dn_mm}\n  Gerçek Hız           : {v_gercek:.2f} m/s  →  {hiz_durum}\n  Reynolds             : {Re:.0f}\n\n📊 BASINÇ KAYBI\n  Sürtünme             : {h_f:.3f} mSS\n  Yerel                : {h_yerel:.3f} mSS\n  Toplam               : {h_toplam:.3f} mSS\n  Emniyetli            : {h_toplam_em:.3f} mSS\n  Pompa Basıncı        : {delta_p_bar:.2f} bar\n\n🏷️  MALZEME ÖNERİSİ\n  {malzeme_oneri}\n'
            return {'basarili': True, 'devre': devre, 'q_kw': Q_kw, 'dt': dt, 'debi_m3h': round(V_dot_m3h, 3), 'dn_mm': dn_mm, 'v_gercek': round(v_gercek, 2), 'h_toplam_em': round(h_toplam_em, 3), 'delta_p_bar': round(delta_p_bar, 2), 'rapor_metni': rapor_metni.strip()}
        except Exception as e:
            logger.error(f'Headless borulama hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}

class SubStationSerpantinFrame:

    def harici_serpantin_hesapla(self, tip: str='Plakalı Eşanjör', Q_kw: float=80.0, T_p1: float=110.0, T_p2: float=70.0, T_s1: float=50.0, T_s2: float=90.0) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için programatik serpantin hesaplama API metodu.
        """
        try:
            if Q_kw <= 0:
                return {'basarili': False, 'hata': 'Isı yükü sıfırdan büyük olmalıdır.'}
            if T_p1 <= T_p2 or T_s2 <= T_s1:
                return {'basarili': False, 'hata': 'Sıcaklık farkları pozitif olmalıdır.'}
            dT1 = T_p1 - T_s2
            dT2 = T_p2 - T_s1
            if dT1 <= 0 or dT2 <= 0:
                return {'basarili': False, 'hata': f'Geçersiz sıcaklık farkları: dT1={dT1:.1f}, dT2={dT2:.1f} pozitif olmalıdır.'}
            LMTD = (dT1 - dT2) / math.log(dT1 / dT2) if dT1 != dT2 else dT1
            U = 5000.0 if tip == 'Plakalı Eşanjör' else 1500.0
            A_m2 = Q_kw * 1000.0 / (U * LMTD)
            cp = 4.18
            primer_debi = Q_kw * 3600.0 / (cp * (T_p1 - T_p2) * 1000.0) if T_p1 - T_p2 > 0 else 0
            sekonder_debi = Q_kw * 3600.0 / (cp * (T_s2 - T_s1) * 1000.0) if T_s2 - T_s1 > 0 else 0
            rapor_metni = f'\n╔══════════════════════════════════════════════════════════════════════╗\n║               SUB-STATION SERPANTİN HESAP RAPORU                    ║\n╚══════════════════════════════════════════════════════════════════════╝\n\n📌 GİRİŞ VERİLERİ\n  Eşanjör Tipi         : {tip}\n  Isı Yükü             : {Q_kw:.1f} kW\n  Primer Giriş/Çıkış   : {T_p1:.1f} / {T_p2:.1f} °C\n  Sekonder Giriş/Çıkış : {T_s1:.1f} / {T_s2:.1f} °C\n\n📊 HESAP SONUÇLARI\n  LMTD                 : {LMTD:.2f} °C\n  Isı Transfer Alanı   : {A_m2:.2f} m²\n  Primer Debi          : {primer_debi:.1f} m³/h\n  Sekonder Debi        : {sekonder_debi:.1f} m³/h\n  U Değeri             : {U:.0f} W/m²K\n'
            return {'basarili': True, 'tip': tip, 'q_kw': Q_kw, 'LMTD': round(LMTD, 2), 'A_m2': round(A_m2, 2), 'primer_debi': round(primer_debi, 2), 'sekonder_debi': round(sekonder_debi, 2), 'rapor_metni': rapor_metni.strip()}
        except Exception as e:
            logger.error(f'Headless serpantin hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
