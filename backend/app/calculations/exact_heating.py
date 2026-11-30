from __future__ import annotations
import math, logging, re
from typing import *
logger = logging.getLogger(__name__)

def _trace(out, name, formula, value, scope):
    if isinstance(value, (float, int)) and (not isinstance(value, bool)) and math.isfinite(value):
        operands = {k: v for k, v in scope.items() if k in formula and isinstance(v, (int, float)) and (not isinstance(v, bool))}
        out.append(dict(adim=name, formul=formula, girdiler=operands, sonuc=value))
KAZAN_KATALOG_KUTUPHANESI: List[Dict[str, Any]] = [{'kw': 24, 'elektrik_w': 120, 'su_hacmi_l': 3.5, 'agirlik_kg': 35, 'baca_cap_mm': 80}, {'kw': 30, 'elektrik_w': 140, 'su_hacmi_l': 4.2, 'agirlik_kg': 38, 'baca_cap_mm': 80}, {'kw': 35, 'elektrik_w': 155, 'su_hacmi_l': 5.0, 'agirlik_kg': 42, 'baca_cap_mm': 80}, {'kw': 45, 'elektrik_w': 180, 'su_hacmi_l': 7.5, 'agirlik_kg': 55, 'baca_cap_mm': 100}, {'kw': 65, 'elektrik_w': 220, 'su_hacmi_l': 10.0, 'agirlik_kg': 72, 'baca_cap_mm': 100}, {'kw': 80, 'elektrik_w': 280, 'su_hacmi_l': 14.0, 'agirlik_kg': 85, 'baca_cap_mm': 125}, {'kw': 100, 'elektrik_w': 350, 'su_hacmi_l': 18.0, 'agirlik_kg': 110, 'baca_cap_mm': 125}, {'kw': 125, 'elektrik_w': 420, 'su_hacmi_l': 22.0, 'agirlik_kg': 135, 'baca_cap_mm': 150}, {'kw': 150, 'elektrik_w': 510, 'su_hacmi_l': 35.0, 'agirlik_kg': 180, 'baca_cap_mm': 150}, {'kw': 200, 'elektrik_w': 680, 'su_hacmi_l': 55.0, 'agirlik_kg': 240, 'baca_cap_mm': 200}, {'kw': 250, 'elektrik_w': 850, 'su_hacmi_l': 75.0, 'agirlik_kg': 310, 'baca_cap_mm': 200}, {'kw': 300, 'elektrik_w': 1100, 'su_hacmi_l': 120.0, 'agirlik_kg': 450, 'baca_cap_mm': 250}, {'kw': 400, 'elektrik_w': 1450, 'su_hacmi_l': 180.0, 'agirlik_kg': 580, 'baca_cap_mm': 250}, {'kw': 500, 'elektrik_w': 1900, 'su_hacmi_l': 240.0, 'agirlik_kg': 720, 'baca_cap_mm': 300}, {'kw': 600, 'elektrik_w': 2400, 'su_hacmi_l': 310.0, 'agirlik_kg': 890, 'baca_cap_mm': 300}, {'kw': 800, 'elektrik_w': 3200, 'su_hacmi_l': 450.0, 'agirlik_kg': 1200, 'baca_cap_mm': 350}, {'kw': 1000, 'elektrik_w': 4100, 'su_hacmi_l': 620.0, 'agirlik_kg': 1650, 'baca_cap_mm': 400}]

class KazanSecimiFrameWeb:

    def hesapla(self, isi_yuku_w: float=20000.0, adet: int=1, emniyet_yuzde: float=10.0, kazan_tipi: str='Yoğuşmalı', basinc: str='3 bar', yakit: str='Doğalgaz'):
        hesap_adimlari = []
        'Kapasite, brülör, gaz debisi, basınç sınıfı ve elektrik güçlerini eşleştirerek şartname üretir.'
        toplam_watt = isi_yuku_w
        if toplam_watt <= 0:
            toplam_watt = 20000.0
        adet = int(str(adet) if str(adet).isdigit() else 1)
        if adet <= 0:
            adet = 1
        emniyet = float(str(emniyet_yuzde).replace(',', '.')) / 100.0
        kazan_tipi = str(kazan_tipi)
        basinc_sinifi = str(basinc)
        yakit_tipi = str(yakit)
        if 'Yoğuşmalı' in kazan_tipi:
            verim = 1.05
            yanma_verimi = 0.98
        elif 'Üç Geçişli' in kazan_tipi:
            verim = 0.91
            yanma_verimi = 0.92
        else:
            verim = 0.88
            yanma_verimi = 0.9
        net_toplam_kw = toplam_watt * (1 + emniyet) / verim / 1000.0
        _trace(hesap_adimlari, 'net_toplam_kw', 'toplam_watt * (1 + emniyet) / verim / 1000.0', net_toplam_kw, locals())
        cihaz_basi_net_kw = net_toplam_kw / adet
        _trace(hesap_adimlari, 'cihaz_basi_net_kw', 'net_toplam_kw / adet', cihaz_basi_net_kw, locals())
        secilen_cihaz = KAZAN_KATALOG_KUTUPHANESI[-1]
        for cihaz in KAZAN_KATALOG_KUTUPHANESI:
            if cihaz['kw'] >= cihaz_basi_net_kw:
                secilen_cihaz = cihaz
                break
        katalog_kw = secilen_cihaz['kw']
        katalog_kcal = katalog_kw * 860
        _trace(hesap_adimlari, 'katalog_kcal', 'katalog_kw * 860', katalog_kcal, locals())
        elek_w = secilen_cihaz['elektrik_w']
        su_h = secilen_cihaz['su_hacmi_l']
        agirlik = secilen_cihaz['agirlik_kg']
        baca = secilen_cihaz['baca_cap_mm']
        brulor_kapasite_kw = katalog_kw / yanma_verimi
        _trace(hesap_adimlari, 'brulor_kapasite_kw', 'katalog_kw / yanma_verimi', brulor_kapasite_kw, locals())
        brulor_kapasite_kcal = brulor_kapasite_kw * 860
        _trace(hesap_adimlari, 'brulor_kapasite_kcal', 'brulor_kapasite_kw * 860', brulor_kapasite_kcal, locals())
        gaz_debisi_m3h = brulor_kapasite_kcal / 8250.0
        _trace(hesap_adimlari, 'gaz_debisi_m3h', 'brulor_kapasite_kcal / 8250.0', gaz_debisi_m3h, locals())
        if katalog_kw < 50:
            brulor_motor_w = 0
        elif katalog_kw < 200:
            brulor_motor_w = 180
        elif katalog_kw < 500:
            brulor_motor_w = 370
        else:
            brulor_motor_w = 750
        toplam_cihaz_elektrik_w = elek_w + brulor_motor_w
        _trace(hesap_adimlari, 'toplam_cihaz_elektrik_w', 'elek_w + brulor_motor_w', toplam_cihaz_elektrik_w, locals())
        akım_a = toplam_cihaz_elektrik_w / (230 * 0.85) if katalog_kw < 50 else toplam_cihaz_elektrik_w / (400 * 1.73 * 0.85)
        _trace(hesap_adimlari, 'akım_a', 'toplam_cihaz_elektrik_w / (230 * 0.85) if katalog_kw < 50 else toplam_cihaz_elektrik_w / (400 * 1.73 * 0.85)', akım_a, locals())
        gerilim = '230V / 1 Faz / 50Hz' if katalog_kw < 50 else '400V / 3 Faz / 50Hz'
        report = []
        report.append('=' * 73)
        report.append('          🏢 MEKANİK TESİSAT KAZAN DAİRESİ TEKNİK ŞARTNAMESİ')
        report.append('=' * 73)
        report.append(f'• Proje Isı Yükü İhtiyacı  : {toplam_watt / 1000:.2f} kW ({toplam_watt * 0.86:,.0f} kcal/h)'.replace(',', '.'))
        report.append(f'• Hesap Emniyet Faktörü    : %{emniyet * 100:.0f} | Hesaplanan Cihaz Verimi: %{verim * 100:.0f}')
        report.append(f'• Gerekli Net Cihaz Gücü   : {cihaz_basi_net_kw:.2f} kW / Cihaz\n')
        report.append('-' * 73)
        report.append('🛠️ SEÇİLEN TİCARİ CİHAZ VE İMALAT ÖLÇÜLERİ')
        report.append('-' * 73)
        report.append(f'• Önerilen İmalat Modeli   : {adet} Adet × {katalog_kw} kW Standart Katalog Serisi')
        report.append(f'• Cihaz Başı Isıl Kapasite : {katalog_kw} kW ({katalog_kcal:,} kcal/h)'.replace(',', '.'))
        if adet > 1:
            report.append(f'• Toplam Kaskad Kapasitesi : {katalog_kw * adet} kW ({katalog_kcal * adet:,} kcal/h)'.replace(',', '.'))
        report.append(f'• Kazan Gövde Yapısı / Tipi: {kazan_tipi}')
        report.append(f'• Nominal İşletme Basıncı  : {basinc_sinifi}')
        report.append(f'• Kazan Boş Ağırlığı       : {agirlik} kg | Su Hacmi: {su_h:.1f} Litre/Cihaz')
        report.append(f'• Duman Gazı Baca Çıkışı   : Ø{baca} mm\n')
        report.append('-' * 73)
        report.append('🔥 ENTEGRE BRÜLÖR KAPASİTE VE GAZ TÜKETİM VERİLERİ')
        report.append('-' * 73)
        report.append(f'• Brülör Seçim Tipi        : {yakit_tipi}')
        report.append(f'• Gerekli Brülör Isıl Gücü : {brulor_kapasite_kw:.1f} kW ({brulor_kapasite_kcal:,.1f} kcal/h)'.replace(',', '.'))
        report.append(f'• Maksimum Doğalgaz Debisi : {gaz_debisi_m3h:.2f} m³/h (Cihaz Başı Tüketim)')
        if adet > 1:
            report.append(f'• Toplam İstasyon Gaz Debisi: {gaz_debisi_m3h * adet:.2f} m³/h (Sayaç Seçimine Esas)')
        if 'Yoğuşmalı' in kazan_tipi:
            report.append('• Yanma Teknolojisi        : Mikro alevli paslanmaz çelik brülör, NOx Sınıfı 6 (< 56 mg/kWh)')
            report.append('• Gaz Giriş Basıncı        : 21 mbar Standart Doğalgaz Şebeke Hattı')
        else:
            report.append('• Yanma Teknolojisi        : Üflemeli monoblok gövdeli brülör, TS EN 676 Uyumlu')
            report.append(f'• Brülör Fan Motor Gücü    : {brulor_motor_w} Watt')
            report.append('• Gaz Rampası Grubu        : Minimum PN1 emniyet kapatmalı, gaz filtresi ve presostatlı\n')
        report.append('-' * 73)
        report.append('⚡ ELEKTRİKSEL KARAKTERİSTİK VE BESLEME VERİLERİ')
        report.append('-' * 73)
        report.append(f'• Toplam Cihaz Çekilen Güç : {toplam_cihaz_elektrik_w} Watt (Kazan + Brülör)')
        report.append(f'• Şebeke Besleme Gerilimi  : {gerilim}')
        report.append(f'• Hesaplanan Nominal Akım  : {akım_a:.2f} Amper (Önerilen Sigorta: {math.ceil(akım_a * 1.4)}A C Tipi)')
        report.append('• Otomasyon Haberleşmesi   : Modbus RTU / 0-10V Kaskad Kontrol Uyumlu\n')
        rapor_metni = '\n'.join(report)
        if adet == 1:
            pass
        return {**{'toplam_watt': toplam_watt, 'kazan_tipi': kazan_tipi, 'yakit': yakit_tipi, 'basinc': basinc_sinifi, 'adet': adet, 'katalog_kw': katalog_kw, 'brulor_kw': brulor_kapasite_kw, 'gaz_debisi': gaz_debisi_m3h, 'elektrik_w': toplam_cihaz_elektrik_w}, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}
RADYATOR_MENDISLIK_DATA = {'Tip 22 (Çift Panel, Çift Konvektör)': {'birim': 'metre', 'n': 1.33, 'watt_m': 1600, 'olculer': ['300', '400', '500', '600', '900']}, 'Tip 33 (Üç Panel, Üç Konvektör)': {'birim': 'metre', 'n': 1.33, 'watt_m': 2400, 'olculer': ['300', '400', '500', '600', '900']}, 'Döküm Petek (Klasik)': {'birim': 'dilim', 'n': 1.2, 'watt_m': 130, 'olculer': ['350', '500', '600', '800']}, 'Alüminyum Radyatör': {'birim': 'dilim', 'n': 1.3, 'watt_m': 145, 'olculer': ['350', '500', '600', '800']}, 'Havlupan (Banyo)': {'birim': 'adet', 'n': 1.1, 'watt_m': 450, 'olculer': ['400x700', '500x700', '500x1000', '600x1200', '600x1400']}, 'Dekoratif Panel Radyatör': {'birim': 'metre', 'n': 1.3, 'watt_m': 1400, 'olculer': ['500', '600', '1800', '2000']}}

class RadyatorSecimiFrameWeb:

    def hesapla(self, isi_yuku_w: float=1500.0, mahal_adi: str='Oturma Odası', t_gidis_c: float=75.0, t_donus_c: float=65.0, t_oda_c: float=20.0, emniyet_yuzde: float=10.0, adet: int=1, tip: str='', yukseklik_mm: str='600'):
        hesap_adimlari = []
        'Mühendislik hesaplamalarını gerçekleştirir.'
        mahal_adi = mahal_adi
        Q_ihtiyac = isi_yuku_w
        if not tip:
            tip = next(iter(RADYATOR_MENDISLIK_DATA))
        t_gidis = float(str(t_gidis_c).replace(',', '.'))
        t_donus = float(str(t_donus_c).replace(',', '.'))
        t_oda = float(str(t_oda_c).replace(',', '.'))
        emniyet = float(str(emniyet_yuzde).replace(',', '.')) / 100.0
        adet = int(str(adet) or 1)
        if adet <= 0:
            raise ValueError('Radyatör adedi en az 1 olmalıdır.')
            return
        tip = str(tip)
        if tip not in RADYATOR_MENDISLIK_DATA:
            return
        data = RADYATOR_MENDISLIK_DATA[tip]
        n = data['n']
        q_nom = data['watt_m']
        birim = data['birim']
        olcu_metni = str(yukseklik_mm)
        delta_t1 = t_gidis - t_oda
        _trace(hesap_adimlari, 'delta_t1', 't_gidis - t_oda', delta_t1, locals())
        delta_t2 = t_donus - t_oda
        _trace(hesap_adimlari, 'delta_t2', 't_donus - t_oda', delta_t2, locals())
        if delta_t1 <= 0 or delta_t2 <= 0:
            raise ValueError('Su sıcaklıkları oda sıcaklığından büyük olmalıdır.')
            return
        if delta_t1 == delta_t2:
            delta_t_ln = delta_t1
        else:
            delta_t_ln = (delta_t1 - delta_t2) / math.log(delta_t1 / delta_t2)
            _trace(hesap_adimlari, 'delta_t_ln', '(delta_t1 - delta_t2) / math.log(delta_t1 / delta_t2)', delta_t_ln, locals())
        q_gercek = q_nom * (delta_t_ln / 50.0) ** n
        _trace(hesap_adimlari, 'q_gercek', 'q_nom * (delta_t_ln / 50.0) ** n', q_gercek, locals())
        Q_toplam_ihtiyac = Q_ihtiyac * (1.0 + emniyet)
        _trace(hesap_adimlari, 'Q_toplam_ihtiyac', 'Q_ihtiyac * (1.0 + emniyet)', Q_toplam_ihtiyac, locals())
        if birim == 'metre':
            L_toplam = Q_toplam_ihtiyac / q_gercek if q_gercek > 0 else 0
            _trace(hesap_adimlari, 'L_toplam', 'Q_toplam_ihtiyac / q_gercek if q_gercek > 0 else 0', L_toplam, locals())
            L_birim = L_toplam / adet
            _trace(hesap_adimlari, 'L_birim', 'L_toplam / adet', L_birim, locals())
            gosterim_metni = f'Gerekli Toplam Uzunluk: {L_toplam:.2f} m | Radyatör Başı: {L_birim:.2f} m'
            tablo_boyut = f'H: {olcu_metni} mm / L: {L_birim:.2f} m'
        elif birim == 'dilim':
            toplam_dilim = math.ceil(Q_toplam_ihtiyac / q_gercek) if q_gercek > 0 else 0
            _trace(hesap_adimlari, 'toplam_dilim', 'math.ceil(Q_toplam_ihtiyac / q_gercek) if q_gercek > 0 else 0', toplam_dilim, locals())
            dilim_basi = math.ceil(toplam_dilim / adet)
            _trace(hesap_adimlari, 'dilim_basi', 'math.ceil(toplam_dilim / adet)', dilim_basi, locals())
            gosterim_metni = f'Gerekli Toplam: {toplam_dilim} Dilim | Radyatör Başı: {dilim_basi} Dilim'
            tablo_boyut = f'H: {olcu_metni} mm / {dilim_basi} Dilim'
            L_birim = dilim_basi
        elif birim == 'adet':
            gerekli_adet = math.ceil(Q_toplam_ihtiyac / q_gercek) if q_gercek > 0 else 1
            _trace(hesap_adimlari, 'gerekli_adet', 'math.ceil(Q_toplam_ihtiyac / q_gercek) if q_gercek > 0 else 1', gerekli_adet, locals())
            gosterim_metni = f'Seçilen Boyuttan Gerekli Havlupan Miktarı: {gerekli_adet} Adet'
            tablo_boyut = f'Boyut: {olcu_metni} mm ({gerekli_adet} Adet)'
            L_birim = gerekli_adet
        return {**{'mahal_adi': mahal_adi, 'tip': tip, 'yukseklik': olcu_metni, 'boyut_format': tablo_boyut, 'adet': adet, 'L_toplam': Q_toplam_ihtiyac, 'L_birim': L_birim, 'q_gercek': q_gercek, 'delta_t_ln': delta_t_ln, 'Q_ihtiyac': Q_ihtiyac, 'emniyet': emniyet}, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}

class IsiDegistiriciFrameWeb:
    U_DEGERLERI: Dict[str, float] = {'Plakalı Eşanjör': 5000.0, 'Borulu Eşanjör': 1500.0}

    def hesapla(self, t_h_in: float=90.0, t_h_out: float=70.0, t_c_in: float=50.0, t_c_out: float=70.0, debi_sicak_m3h: float=5.0, debi_soguk_m3h: float=4.0, u_w_m2k: float=5000.0, kirlilik_rf: float=0.0001, tip: str='Plakalı Eşanjör'):
        hesap_adimlari = []
        t_h_in = float(str(t_h_in).replace(',', '.'))
        t_h_out = float(str(t_h_out).replace(',', '.'))
        t_c_in = float(str(t_c_in).replace(',', '.'))
        t_c_out = float(str(t_c_out).replace(',', '.'))
        v_h = float(str(debi_sicak_m3h).replace(',', '.')) / 3600.0
        v_c = float(str(debi_soguk_m3h).replace(',', '.')) / 3600.0
        u_text = str(u_w_m2k)
        U = float(u_text.split()[0]) if u_text else 5000.0
        Rf = float(str(kirlilik_rf).replace(',', '.')) if str(kirlilik_rf).strip() else 0.0001
        if t_h_in <= t_h_out:
            raise ValueError('Sıcak taraf giriş sıcaklığı çıkıştan büyük olmalıdır.')
            return
        if t_c_out <= t_c_in:
            raise ValueError('Soğuk taraf çıkış sıcaklığı girişten büyük olmalıdır.')
            return
        if v_h <= 0 or v_c <= 0:
            raise ValueError('Debiler pozitif olmalıdır.')
            return
        if U <= 0:
            raise ValueError('U değeri sıfırdan büyük olmalıdır.')
            return
        if Rf < 0:
            raise ValueError('Kirlilik faktörü negatif olamaz.')
            return
        cp = 4180.0
        rho = 1000.0
        m_h = v_h * rho
        _trace(hesap_adimlari, 'm_h', 'v_h * rho', m_h, locals())
        Q = m_h * cp * (t_h_in - t_h_out) / 1000.0
        _trace(hesap_adimlari, 'Q', 'm_h * cp * (t_h_in - t_h_out) / 1000.0', Q, locals())
        dT1 = t_h_in - t_c_out
        _trace(hesap_adimlari, 'dT1', 't_h_in - t_c_out', dT1, locals())
        dT2 = t_h_out - t_c_in
        _trace(hesap_adimlari, 'dT2', 't_h_out - t_c_in', dT2, locals())
        if dT1 <= 0 or dT2 <= 0:
            raise ValueError(f'Sıcaklık farkları pozitif olmalıdır.\ndT1 = {dT1:.1f}°C, dT2 = {dT2:.1f}°C')
            return
        if abs(dT1 - dT2) < 0.0001:
            LMTD = dT1
        else:
            LMTD = (dT1 - dT2) / math.log(dT1 / dT2)
            _trace(hesap_adimlari, 'LMTD', '(dT1 - dT2) / math.log(dT1 / dT2)', LMTD, locals())
        U_clean = 1.0 / (1.0 / U + Rf)
        _trace(hesap_adimlari, 'U_clean', '1.0 / (1.0 / U + Rf)', U_clean, locals())
        A = Q * 1000.0 / (U_clean * LMTD)
        _trace(hesap_adimlari, 'A', 'Q * 1000.0 / (U_clean * LMTD)', A, locals())
        rapor_text = f'--------------------------------------------------------------\n       ISI DEĞİŞTİRİCİ (EŞANJÖR) TERMAL DİZAYN RAPORU\n--------------------------------------------------------------\n📌 TASARIM VE TİP PARAMETRELERİ\n  Seçilen Eşanjör Tipi  : {str(tip)}\n  Katalog U Katsayısı   : {U:.0f} W/m²K\n  Tasarım Kirlilik Faktörü (Rf): {Rf:.5f} m²K/W\n  Düzeltilmiş Temiz U Değeri  : {U_clean:.1f} W/m²K\n\n🌡️ AKIŞKAN SICAKLIK REJİMLERİ\n--------------------------------------------------------------\n  Sıcak Taraf (Primer)  : {t_h_in:.1f} °C  ==>  {t_h_out:.1f} °C\n  Soğuk Taraf (Sekonder): {t_c_in:.1f} °C  ==>  {t_c_out:.1f} °C\n  \n📐 LOGARİTMİK SICAKLIK FARKI (LMTD) ANALİZİ\n--------------------------------------------------------------\n  Giriş Ekstrem Farkı (ΔT₁)   : {dT1:.1f} °C\n  Çıkış Ekstrem Farkı (ΔT₂)   : {dT2:.1f} °C\n  Logaritmik Ortalama (LMTD)  : {LMTD:.2f} °C\n\n📈 TRANSFER KAPASİTESİ VE GEREKLİ ALAN SONUÇLARI\n--------------------------------------------------------------\n  Hesaplanan Termal Güç (Q)   : {Q:.1f} kW\n  Gerekli Isı Transfer Alanı  : {A:.2f} m²\n\n⚠️ MÜHENDİSLİK UYGULAMA NOTU:\n  Eşanjör serpantin plaka/boru yüzey alanı hesabı logaritmik \n  sıcaklık farkı (LMTD) yöntemine göre yapılmıştır. İmalat ve \n  satın alma aşamasında kirlilik faktörü dahil edilmiş olan minimum \n  {A:.2f} m² net transfer yüzey alanı yasal alt sınır olarak \n  tedarikçi kataloglarından kontrol edilmelidir.'
        rapor_metni = rapor_text
        return {**{'tip': str(tip), 'Q_kW': Q, 'LMTD': LMTD, 'A_m2': A, 'U_clean': U_clean, 'dT1': dT1, 'dT2': dT2, 'm_h': m_h}, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}

class RadyatorBaglantiDetaylariFrameWeb:
    BAGLANTI_CAPLARI: List[str] = ['DN15', 'DN20', 'DN25']
    BAGLANTI_TIPLERI: List[str] = ['Çapraz Bağlantı', 'Aynı Taraf Bağlantı', 'Alttan Bağlantı (Yerden)']
    KOLON_MALZEMELERI: Dict[str, float] = {'Çelik (S235)': 0.045, 'Bakır': 0.0015, 'PEX': 0.007, 'PP-R': 0.007}
    ELEMANLAR: Dict[str, Dict[str, float]] = {'Radyatör Vana (Termostatik)': {'esdeger_uzunluk': 1.5, 'kayip_katsayisi': 1.0}, 'Dönüş Vana (Denge)': {'esdeger_uzunluk': 1.0, 'kayip_katsayisi': 0.8}, 'Dirsek 90°': {'esdeger_uzunluk': 0.8, 'kayip_katsayisi': 0.5}, 'T-Bağlantı': {'esdeger_uzunluk': 1.2, 'kayip_katsayisi': 0.3}, 'Radyatör Bağlantı Adaptörü': {'esdeger_uzunluk': 0.5, 'kayip_katsayisi': 0.2}}
    DN_IC_CAP: Dict[str, float] = {'DN15': 15.8, 'DN20': 21.0, 'DN25': 26.6, 'DN32': 35.1, 'DN40': 40.9, 'DN50': 52.5}

    def hesapla(self, proje: str='Radyatör bağlantı', malzeme: str='Siyah Çelik', t_gidis_c: float=75.0, t_donus_c: float=65.0, yuk_w: float=1500.0, radyator_uzunluk_m: float=1.0, baglanti_tip: str='Çapraz Bağlantı', baglanti_dn: str='DN15', kolon_dn: str='DN20', kat_yukseklik_m: float=3.0, kat_adedi: int=5, emniyet_yuzde: float=10.0):
        hesap_adimlari = []
        proje = str(proje).strip() or 'Radyatör Bağlantı Detayları'
        malzeme = str(malzeme)
        T_gidis = float(str(t_gidis_c).replace(',', '.'))
        T_donus = float(str(t_donus_c).replace(',', '.'))
        Q = float(str(yuk_w).replace(',', '.'))
        rad_uzunluk = float(str(radyator_uzunluk_m).replace(',', '.'))
        baglanti_tip = str(baglanti_tip)
        baglanti_dn = str(baglanti_dn)
        kolon_dn = str(kolon_dn)
        kolon_uzunluk = float(str(kat_yukseklik_m).replace(',', '.'))
        kolon_adet = int(str(kat_adedi))
        emniyet = float(str(emniyet_yuzde).replace(',', '.')) / 100.0
        if Q <= 0:
            raise ValueError('Isı yükü pozitif olmalıdır.')
            return
        if T_gidis <= T_donus:
            raise ValueError('Gidiş sıcaklığı dönüşten büyük olmalıdır.')
            return
        if kolon_adet <= 0:
            raise ValueError('Kat sayısı pozitif olmalıdır.')
            return
        D_baglanti_mm = self.DN_IC_CAP.get(baglanti_dn, 15.8)
        D_kolon_mm = self.DN_IC_CAP.get(kolon_dn, 21.0)
        D_baglanti_m = D_baglanti_mm / 1000.0
        _trace(hesap_adimlari, 'D_baglanti_m', 'D_baglanti_mm / 1000.0', D_baglanti_m, locals())
        D_kolon_m = D_kolon_mm / 1000.0
        _trace(hesap_adimlari, 'D_kolon_m', 'D_kolon_mm / 1000.0', D_kolon_m, locals())
        cp = 4.18
        delta_T = T_gidis - T_donus
        _trace(hesap_adimlari, 'delta_T', 'T_gidis - T_donus', delta_T, locals())
        m_dot = Q / (cp * 1000.0 * delta_T)
        _trace(hesap_adimlari, 'm_dot', 'Q / (cp * 1000.0 * delta_T)', m_dot, locals())
        debi_ls = m_dot
        _trace(hesap_adimlari, 'debi_ls', 'm_dot * 1000.0', debi_ls, locals())
        debi_m3h = debi_ls * 3.6
        _trace(hesap_adimlari, 'debi_m3h', 'debi_ls * 3.6', debi_m3h, locals())
        A_baglanti = math.pi * D_baglanti_m ** 2 / 4.0
        _trace(hesap_adimlari, 'A_baglanti', 'math.pi * D_baglanti_m ** 2 / 4.0', A_baglanti, locals())
        v_baglanti = debi_ls / 1000.0 / A_baglanti if A_baglanti > 0 else 0.0
        _trace(hesap_adimlari, 'v_baglanti', 'debi_ls / 1000.0 / A_baglanti if A_baglanti > 0 else 0.0', v_baglanti, locals())
        rho = 1000.0
        nu = 1e-06
        Re_baglanti = v_baglanti * D_baglanti_m / nu if D_baglanti_m > 0 else 0.0
        _trace(hesap_adimlari, 'Re_baglanti', 'v_baglanti * D_baglanti_m / nu if D_baglanti_m > 0 else 0.0', Re_baglanti, locals())
        if Re_baglanti < 2300:
            f_baglanti = 64.0 / Re_baglanti if Re_baglanti > 0 else 0.0
            _trace(hesap_adimlari, 'f_baglanti', '64.0 / Re_baglanti if Re_baglanti > 0 else 0.0', f_baglanti, locals())
        else:
            f_baglanti = 0.3164 / Re_baglanti ** 0.25 if Re_baglanti > 0 else 0.0
            _trace(hesap_adimlari, 'f_baglanti', '0.3164 / Re_baglanti ** 0.25 if Re_baglanti > 0 else 0.0', f_baglanti, locals())
        if baglanti_tip == 'Çapraz Bağlantı':
            elemanlar = {'Radyatör Vana (Termostatik)': 1, 'Dönüş Vana (Denge)': 1, 'Dirsek 90°': 2, 'Radyatör Bağlantı Adaptörü': 2}
        elif baglanti_tip == 'Aynı Taraf Bağlantı':
            elemanlar = {'Radyatör Vana (Termostatik)': 1, 'Dönüş Vana (Denge)': 1, 'Dirsek 90°': 4, 'Radyatör Bağlantı Adaptörü': 2}
        else:
            elemanlar = {'Radyatör Vana (Termostatik)': 1, 'Dönüş Vana (Denge)': 1, 'Dirsek 90°': 2, 'T-Bağlantı': 1, 'Radyatör Bağlantı Adaptörü': 1}
        L_ek_baglanti = 0.0
        for eleman, adet in elemanlar.items():
            if eleman in self.ELEMANLAR:
                L_ek_baglanti += self.ELEMANLAR[eleman]['esdeger_uzunluk'] * adet * D_baglanti_m
        L_baglanti = 0.5
        L_toplam_baglanti = L_baglanti + L_ek_baglanti
        _trace(hesap_adimlari, 'L_toplam_baglanti', 'L_baglanti + L_ek_baglanti', L_toplam_baglanti, locals())
        h_f_baglanti = f_baglanti * (L_toplam_baglanti / D_baglanti_m) * v_baglanti ** 2 / (2.0 * 9.81) if D_baglanti_m > 0 else 0.0
        _trace(hesap_adimlari, 'h_f_baglanti', 'f_baglanti * (L_toplam_baglanti / D_baglanti_m) * v_baglanti ** 2 / (2.0 * 9.81) if D_baglanti_m > 0 else 0.0', h_f_baglanti, locals())
        deltaP_baglanti_mbar = h_f_baglanti * 98.1
        _trace(hesap_adimlari, 'deltaP_baglanti_mbar', 'h_f_baglanti * 98.1', deltaP_baglanti_mbar, locals())
        Q_kolon = Q * kolon_adet
        _trace(hesap_adimlari, 'Q_kolon', 'Q * kolon_adet', Q_kolon, locals())
        m_dot_kolon = Q_kolon / (cp * 1000.0 * delta_T)
        _trace(hesap_adimlari, 'm_dot_kolon', 'Q_kolon / (cp * 1000.0 * delta_T)', m_dot_kolon, locals())
        debi_kolon_ls = m_dot_kolon
        _trace(hesap_adimlari, 'debi_kolon_ls', 'm_dot_kolon * 1000.0', debi_kolon_ls, locals())
        A_kolon = math.pi * D_kolon_m ** 2 / 4.0
        _trace(hesap_adimlari, 'A_kolon', 'math.pi * D_kolon_m ** 2 / 4.0', A_kolon, locals())
        v_kolon = debi_kolon_ls / 1000.0 / A_kolon if A_kolon > 0 else 0.0
        _trace(hesap_adimlari, 'v_kolon', 'debi_kolon_ls / 1000.0 / A_kolon if A_kolon > 0 else 0.0', v_kolon, locals())
        Re_kolon = v_kolon * D_kolon_m / nu if D_kolon_m > 0 else 0.0
        _trace(hesap_adimlari, 'Re_kolon', 'v_kolon * D_kolon_m / nu if D_kolon_m > 0 else 0.0', Re_kolon, locals())
        if Re_kolon < 2300:
            f_kolon = 64.0 / Re_kolon if Re_kolon > 0 else 0.0
            _trace(hesap_adimlari, 'f_kolon', '64.0 / Re_kolon if Re_kolon > 0 else 0.0', f_kolon, locals())
        else:
            f_kolon = 0.3164 / Re_kolon ** 0.25 if Re_kolon > 0 else 0.0
            _trace(hesap_adimlari, 'f_kolon', '0.3164 / Re_kolon ** 0.25 if Re_kolon > 0 else 0.0', f_kolon, locals())
        L_kolon = kolon_uzunluk * kolon_adet
        _trace(hesap_adimlari, 'L_kolon', 'kolon_uzunluk * kolon_adet', L_kolon, locals())
        L_ek_kolon = (0.8 + 0.5) * kolon_adet * D_kolon_m
        _trace(hesap_adimlari, 'L_ek_kolon', '(0.8 + 0.5) * kolon_adet * D_kolon_m', L_ek_kolon, locals())
        L_toplam_kolon = L_kolon + L_ek_kolon
        _trace(hesap_adimlari, 'L_toplam_kolon', 'L_kolon + L_ek_kolon', L_toplam_kolon, locals())
        h_f_kolon = f_kolon * (L_toplam_kolon / D_kolon_m) * v_kolon ** 2 / (2.0 * 9.81) if D_kolon_m > 0 else 0.0
        _trace(hesap_adimlari, 'h_f_kolon', 'f_kolon * (L_toplam_kolon / D_kolon_m) * v_kolon ** 2 / (2.0 * 9.81) if D_kolon_m > 0 else 0.0', h_f_kolon, locals())
        deltaP_kolon_mbar = h_f_kolon * 98.1
        _trace(hesap_adimlari, 'deltaP_kolon_mbar', 'h_f_kolon * 98.1', deltaP_kolon_mbar, locals())
        deltaP_toplam = deltaP_baglanti_mbar + deltaP_kolon_mbar
        _trace(hesap_adimlari, 'deltaP_toplam', 'deltaP_baglanti_mbar + deltaP_kolon_mbar', deltaP_toplam, locals())
        deltaP_em = deltaP_toplam * (1.0 + emniyet)
        _trace(hesap_adimlari, 'deltaP_em', 'deltaP_toplam * (1.0 + emniyet)', deltaP_em, locals())
        kv_tahmini = debi_m3h / math.sqrt(deltaP_baglanti_mbar / 1000.0) if deltaP_baglanti_mbar > 0 else 0.0
        _trace(hesap_adimlari, 'kv_tahmini', 'debi_m3h / math.sqrt(deltaP_baglanti_mbar / 1000.0) if deltaP_baglanti_mbar > 0 else 0.0', kv_tahmini, locals())
        sonuc_lines = []
        sonuc_lines.append('=' * 100)
        sonuc_lines.append(f"{'RADYATÖR BAĞLANTI DETAYLARI RAPORU (TS 1252 / EN 442 / VDI 2073)':^100}")
        sonuc_lines.append('=' * 100)
        sonuc_lines.append(f'Proje: {proje}  |  Malzeme: {malzeme}  |  Bağlantı Tipi: {baglanti_tip}')
        sonuc_lines.append('-' * 100)
        sonuc_lines.append(f"{'PARAMETRE':<35} {'DEĞER':<20} {'BİRİM':<15} {'AÇIKLAMA':<30}")
        sonuc_lines.append('-' * 100)
        satirlar = [('Radyatör Isı Yükü', f'{Q:.0f}', 'W', ''), ('Sistem Sıcaklıkları', f'{T_gidis:.0f}/{T_donus:.0f}', '°C', f'ΔT: {delta_T:.1f} K'), ('Radyatör Debi', f'{debi_ls:.3f}', 'l/s', f'{debi_m3h:.3f} m³/h'), ('', '', '', ''), ('BAĞLANTI HATTI', '', '', ''), ('Bağlantı Çapı', f'{baglanti_dn}', '-', f'{D_baglanti_mm:.1f} mm'), ('Bağlantı Hızı', f'{v_baglanti:.2f}', 'm/s', ''), ('Eşdeğer Uzunluk', f'{L_ek_baglanti:.3f}', 'm', ''), ('Toplam Uzunluk', f'{L_toplam_baglanti:.3f}', 'm', ''), ('Bağlantı Kaybı', f'{deltaP_baglanti_mbar:.1f}', 'mbar', ''), ('', '', '', ''), ('KOLON HATTI', '', '', ''), ('Kolon Çapı', f'{kolon_dn}', '-', f'{D_kolon_mm:.1f} mm'), ('Kat Sayısı', f'{kolon_adet}', 'adet', ''), ('Kolon Debi', f'{debi_kolon_ls:.3f}', 'l/s', ''), ('Kolon Hızı', f'{v_kolon:.2f}', 'm/s', ''), ('Kolon Uzunluğu', f'{L_kolon:.1f}', 'm', ''), ('Kolon Kaybı', f'{deltaP_kolon_mbar:.1f}', 'mbar', ''), ('', '', '', ''), ('TOPLAM', '', '', ''), ('Toplam Basınç Kaybı', f'{deltaP_toplam:.1f}', 'mbar', ''), ('Emniyetli Kayıp', f'{deltaP_em:.1f}', 'mbar', f'%{emniyet * 100:.0f} emniyet'), ('', '', '', ''), ('VANA SEÇİMİ', '', '', ''), ('Tahmini KV Değeri', f'{kv_tahmini:.3f}', 'm³/h', 'Vana seçiminde kullanılacak')]
        _trace(hesap_adimlari, 'satirlar', "[('Radyatör Isı Yükü', f'{Q:.0f}', 'W', ''), ('Sistem Sıcaklıkları', f'{T_gidis:.0f}/{T_donus:.0f}', '°C', f'ΔT: {delta_T:.1f} K'), ('Radyatör Debi', f'{debi_ls:.3f}', 'l/s', f'{debi_m3h:.3f} m³/h'), ('', '', '', ''), ('BAĞLANTI HATTI', '', '', ''), ('Bağlantı Çapı', f'{baglanti_dn}', '-', f'{D_baglanti_mm:.1f} mm'), ('Bağlantı Hızı', f'{v_baglanti:.2f}', 'm/s', ''), ('Eşdeğer Uzunluk', f'{L_ek_baglanti:.3f}', 'm', ''), ('Toplam Uzunluk', f'{L_toplam_baglanti:.3f}', 'm', ''), ('Bağlantı Kaybı', f'{deltaP_baglanti_mbar:.1f}', 'mbar', ''), ('', '', '', ''), ('KOLON HATTI', '', '', ''), ('Kolon Çapı', f'{kolon_dn}', '-', f'{D_kolon_mm:.1f} mm'), ('Kat Sayısı', f'{kolon_adet}', 'adet', ''), ('Kolon Debi', f'{debi_kolon_ls:.3f}', 'l/s', ''), ('Kolon Hızı', f'{v_kolon:.2f}', 'm/s', ''), ('Kolon Uzunluğu', f'{L_kolon:.1f}', 'm', ''), ('Kolon Kaybı', f'{deltaP_kolon_mbar:.1f}', 'mbar', ''), ('', '', '', ''), ('TOPLAM', '', '', ''), ('Toplam Basınç Kaybı', f'{deltaP_toplam:.1f}', 'mbar', ''), ('Emniyetli Kayıp', f'{deltaP_em:.1f}', 'mbar', f'%{emniyet * 100:.0f} emniyet'), ('', '', '', ''), ('VANA SEÇİMİ', '', '', ''), ('Tahmini KV Değeri', f'{kv_tahmini:.3f}', 'm³/h', 'Vana seçiminde kullanılacak')]", satirlar, locals())
        for satir in satirlar:
            sonuc_lines.append(f'{satir[0]:<35} {satir[1]:<20} {satir[2]:<15} {satir[3]:<30}')
        sonuc_lines.append('-' * 100)
        sonuc_lines.append('📌 TASARIM ÖNERİLERİ')
        sonuc_lines.append(f'  • Bağlantı Çapı: {baglanti_dn} (tavsiye edilir)')
        sonuc_lines.append(f'  • Radyatör Vana Seçimi: Termostatik vana (KV≈{kv_tahmini:.2f} m³/h)')
        sonuc_lines.append(f'  • Dönüş Vana Seçimi: Denge vanası (KV≈{kv_tahmini:.2f} m³/h)')
        sonuc_lines.append('  • Montaj: Radyatör vanaları gidiş hattına, denge vanaları dönüş hattına monte edilir.')
        sonuc_lines.append('  • Bağlantı tipine göre fittings adetleri belirlenmiştir.')
        sonuc_lines.append('=' * 100)
        rapor_metni = '\n'.join(sonuc_lines)
        return {**{'debi_ls': debi_ls, 'debi_m3h': debi_m3h, 'baglanti_kayip_mbar': deltaP_baglanti_mbar, 'kolon_kayip_mbar': deltaP_kolon_mbar, 'toplam_kayip_mbar': deltaP_em, 'baglanti_tip': baglanti_tip, 'baglanti_dn': baglanti_dn, 'kolon_dn': kolon_dn, 'kv_tahmini': kv_tahmini}, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}
ISI_POMPASI_KATALOGU: List[Dict[str, Any]] = [{'model_kw': 8}, {'model_kw': 12}, {'model_kw': 16}, {'model_kw': 22}, {'model_kw': 32}, {'model_kw': 45}, {'model_kw': 60}, {'model_kw': 90}, {'model_kw': 120}, {'model_kw': 160}, {'model_kw': 200}, {'model_kw': 250}]
YAPI_TURU_STANDARTLARI = {'Müstakil Konut / Villa': {'es_zamanlilik': 1.0, 'eta_hava': 0.42, 'yillik_saat': 1800, 'bilgi': 'Kesintisiz villa konfor rejimi'}, 'Apartman / Toplu Konut (Merkezi)': {'es_zamanlilik': 0.85, 'eta_hava': 0.41, 'yillik_saat': 2000, 'bilgi': 'Çoklu daire eşzamanlı yük dağılımı'}, 'Ticari Ofis / Plaza / İş Merkezi': {'es_zamanlilik': 0.8, 'eta_hava': 0.44, 'yillik_saat': 1400, 'bilgi': 'Mesai saatleri odaklı dinamik rejim'}, 'Otel / Turizm Tesisi': {'es_zamanlilik': 0.75, 'eta_hava': 0.4, 'yillik_saat': 2400, 'bilgi': '7/24 kesintisiz yüksek banyo/kullanım suyu yükü'}, 'Okul / Eğitim Binası': {'es_zamanlilik': 0.85, 'eta_hava': 0.43, 'yillik_saat': 1200, 'bilgi': 'Gündüz periyotlu ısıtma rejimi'}, 'Hastane / Sağlık Kompleksi': {'es_zamanlilik': 0.9, 'eta_hava': 0.42, 'yillik_saat': 3000, 'bilgi': 'Kritik ve kesintisiz yüksek sterilizasyon/konfor yükü'}, 'Endüstriyel Fabrika / Atölye / Depo': {'es_zamanlilik': 0.95, 'eta_hava': 0.38, 'yillik_saat': 2200, 'bilgi': 'Yüksek tavan ve proses entegrasyon yükü'}}
SEHIR_VERILERI = {'Ankara (Rakım: 850m, Bölge 3)': {'rakim': 850, 'dis_sicaklik': -12}, 'İstanbul (Rakım: 40m, Bölge 2)': {'rakim': 40, 'dis_sicaklik': -3}, 'İzmir (Rakım: 30m, Bölge 1)': {'rakim': 30, 'dis_sicaklik': 0}, 'Erzurum (Rakım: 1850m, Bölge 4)': {'rakim': 1850, 'dis_sicaklik': -20}, 'Bursa (Rakım: 150m, Bölge 2)': {'rakim': 150, 'dis_sicaklik': -6}, 'Antalya (Rakım: 35m, Bölge 1)': {'rakim': 35, 'dis_sicaklik': 3}, 'Konya (Rakım: 1016m, Bölge 3)': {'rakim': 1016, 'dis_sicaklik': -10}, 'Trabzon (Rakım: 20m, Bölge 2)': {'rakim': 20, 'dis_sicaklik': -3}, 'Kayseri (Rakım: 1054m, Bölge 4)': {'rakim': 1054, 'dis_sicaklik': -12}, 'Van (Rakım: 1725m, Bölge 4)': {'rakim': 1725, 'dis_sicaklik': -15}, 'Özel / Manuel Giriş': {'rakim': 100, 'dis_sicaklik': -5}}

class IsiPompasiHesabiFrameWeb:

    def hesapla(self, isi_yuku_kw: float=25.0, kapsam: str='TÜM PROJE', yapi_turu: str='Apartman / Toplu Konut (Merkezi)', kaynak_tipi: str='Hava-Su (Dış Hava Kaynaklı)', rakim_m: float=40.0, dis_hava_c: float=-3.0, gidis_sicaklik_c: float=40.0, emniyet_yuzde: float=10.0, calisma_saati: float=2000.0, bivalan_c: float=-5.0, kritik_basinc_mss: float=15.0, sehir: str='İstanbul'):
        hesap_adimlari = []
        'Hidrolik yükleri ve boru basınç kaybını hesaba katan motor.'
        kapsam = str(kapsam)
        yapi_turu = str(yapi_turu)
        tip_tam_metin = str(kaynak_tipi)
        ham_watt = isi_yuku_kw * 1000
        kapsam_metni = kapsam
        yapi_data = YAPI_TURU_STANDARTLARI.get(yapi_turu, {'es_zamanlilik': 0.85, 'eta_hava': 0.41})
        f_es_zamanli = yapi_data['es_zamanlilik']
        es_zamanli_yuk_kw = ham_watt * f_es_zamanli / 1000.0
        _trace(hesap_adimlari, 'es_zamanli_yuk_kw', 'ham_watt * f_es_zamanli / 1000.0', es_zamanli_yuk_kw, locals())
        rakim = float(str(rakim_m).replace(',', '.'))
        dis_hava_sicaklik = float(str(dis_hava_c).replace(',', '.'))
        gidis_sicaklik = float(str(gidis_sicaklik_c).replace(',', '.'))
        emniyet = float(str(emniyet_yuzde).replace(',', '.')) / 100.0
        calisma_saati = float(str(calisma_saati).replace(',', '.'))
        bivalan_t = float(str(bivalan_c).replace(',', '.'))
        kritik_basinc_mss = float(str(kritik_basinc_mss).replace(',', '.'))
        if 'Hava-Su' in tip_tam_metin and dis_hava_sicaklik <= -15 and (gidis_sicaklik >= 55):
            raise ValueError(f'❌ KRİTİK LİMİT UYARISI:\nStandart Hava-Su ısı pompaları dış hava {dis_hava_sicaklik}°C iken {gidis_sicaklik}°C sıcak su üretemez.\n\nÇözüm: Düşük sıcaklık rejimine (yerden ısıtma 35-40°C) uygun tasarım yapınız.')
            return
        f_kapasite_su = 1.0 - max(0.0, gidis_sicaklik - 35.0) * 0.012
        _trace(hesap_adimlari, 'f_kapasite_su', '1.0 - max(0.0, gidis_sicaklik - 35.0) * 0.012', f_kapasite_su, locals())
        f_defrost = 0.88 if 'Hava-Su' in tip_tam_metin and -5 <= dis_hava_sicaklik <= 5 else 1.0
        rakim_faktor = 1.0 + max(0.0, rakim) / 1000.0 * 0.045
        _trace(hesap_adimlari, 'rakim_faktor', '1.0 + max(0.0, rakim) / 1000.0 * 0.045', rakim_faktor, locals())
        toplam_duzeltme_faktoru = rakim_faktor / (f_kapasite_su * f_defrost)
        _trace(hesap_adimlari, 'toplam_duzeltme_faktoru', 'rakim_faktor / (f_kapasite_su * f_defrost)', toplam_duzeltme_faktoru, locals())
        payda = gidis_sicaklik - dis_hava_sicaklik
        _trace(hesap_adimlari, 'payda', 'gidis_sicaklik - dis_hava_sicaklik', payda, locals())
        if payda <= 0:
            payda = 1.0
        f_bivalan_yuk_orani = min(1.0, max(0.4, (gidis_sicaklik - bivalan_t) / payda))
        _trace(hesap_adimlari, 'f_bivalan_yuk_orani', 'min(1.0, max(0.4, (gidis_sicaklik - bivalan_t) / payda))', f_bivalan_yuk_orani, locals())
        kompresor_tasarim_yuku_kw = es_zamanli_yuk_kw * f_bivalan_yuk_orani
        _trace(hesap_adimlari, 'kompresor_tasarim_yuku_kw', 'es_zamanli_yuk_kw * f_bivalan_yuk_orani', kompresor_tasarim_yuku_kw, locals())
        rezistans_gucu_kw = math.ceil(es_zamanli_yuk_kw * (1.0 + emniyet) - kompresor_tasarim_yuku_kw)
        _trace(hesap_adimlari, 'rezistans_gucu_kw', 'math.ceil(es_zamanli_yuk_kw * (1.0 + emniyet) - kompresor_tasarim_yuku_kw)', rezistans_gucu_kw, locals())
        if 'Su-Su' in tip_tam_metin or 'Toprak-Su' in tip_tam_metin or rezistans_gucu_kw < 0:
            rezistans_gucu_kw = 0
        t_gidis_k = gidis_sicaklik + 273.15
        _trace(hesap_adimlari, 't_gidis_k', 'gidis_sicaklik + 273.15', t_gidis_k, locals())
        t_fark = gidis_sicaklik - dis_hava_sicaklik
        _trace(hesap_adimlari, 't_fark', 'gidis_sicaklik - dis_hava_sicaklik', t_fark, locals())
        if t_fark <= 3:
            t_fark = 5.0
        eta_base = yapi_data['eta_hava']
        if 'Su-Su' in tip_tam_metin:
            eta_base += 0.1
        elif 'Toprak-Su' in tip_tam_metin:
            eta_base += 0.06
        cop = t_gidis_k / t_fark * eta_base * f_defrost
        _trace(hesap_adimlari, 'cop', 't_gidis_k / t_fark * eta_base * f_defrost', cop, locals())
        cop = max(1.9, min(5.8, cop - (gidis_sicaklik - 35.0) * 0.035))
        _trace(hesap_adimlari, 'cop', 'max(1.9, min(5.8, cop - (gidis_sicaklik - 35.0) * 0.035))', cop, locals())
        net_dizayn_kapasite_kw = kompresor_tasarim_yuku_kw * toplam_duzeltme_faktoru
        _trace(hesap_adimlari, 'net_dizayn_kapasite_kw', 'kompresor_tasarim_yuku_kw * toplam_duzeltme_faktoru', net_dizayn_kapasite_kw, locals())
        secilen_model = ISI_POMPASI_KATALOGU[-1]
        for model in ISI_POMPASI_KATALOGU:
            if model['model_kw'] >= net_dizayn_kapasite_kw:
                secilen_model = model
                break
        katalog_kw = secilen_model['model_kw']
        debi_m3h = es_zamanli_yuk_kw * 860.0 / (1000.0 * 5.0)
        _trace(hesap_adimlari, 'debi_m3h', 'es_zamanli_yuk_kw * 860.0 / (1000.0 * 5.0)', debi_m3h, locals())
        cihaz_ici_direnc_mss = 3.0
        toplam_basinc_mss = (kritik_basinc_mss + cihaz_ici_direnc_mss) * (1.0 + emniyet)
        _trace(hesap_adimlari, 'toplam_basinc_mss', '(kritik_basinc_mss + cihaz_ici_direnc_mss) * (1.0 + emniyet)', toplam_basinc_mss, locals())
        gerekli_minimum_su_hacmi_l = math.ceil(katalog_kw * 8.5)
        _trace(hesap_adimlari, 'gerekli_minimum_su_hacmi_l', 'math.ceil(katalog_kw * 8.5)', gerekli_minimum_su_hacmi_l, locals())
        buffer_tank_hacmi_l = 100 if gerekli_minimum_su_hacmi_l <= 100 else math.ceil(gerekli_minimum_su_hacmi_l / 50.0) * 50
        _trace(hesap_adimlari, 'buffer_tank_hacmi_l', '100 if gerekli_minimum_su_hacmi_l <= 100 else math.ceil(gerekli_minimum_su_hacmi_l / 50.0) * 50', buffer_tank_hacmi_l, locals())
        P_elektrik_kW = kompresor_tasarim_yuku_kw * rakim_faktor / cop
        _trace(hesap_adimlari, 'P_elektrik_kW', 'kompresor_tasarim_yuku_kw * rakim_faktor / cop', P_elektrik_kW, locals())
        yillik_enerji_kWh = P_elektrik_kW * calisma_saati
        _trace(hesap_adimlari, 'yillik_enerji_kWh', 'P_elektrik_kW * calisma_saati', yillik_enerji_kWh, locals())
        co2_salinim = yillik_enerji_kWh * 0.45 / 1000.0
        _trace(hesap_adimlari, 'co2_salinim', 'yillik_enerji_kWh * 0.45 / 1000.0', co2_salinim, locals())
        report = []
        report.append('=========================================================================')
        report.append('          ISI POMPASI UYGULAMA VE TEKNİK ŞARTNAME RAPORU')
        report.append('=========================================================================')
        report.append(f'• Proje Kapsamı ve Sınıfı  : {kapsam_metni} | {yapi_turu}')
        report.append(f'• Eşzamanlı Pik Isı Yükü   : {es_zamanli_yuk_kw:.2f} kW (Eşzamanlılık: {f_es_zamanli:.2f})')
        report.append(f"• Coğrafi Lokasyon / Rakım : {str(sehir).split('(')[0].strip()} / {rakim:.0f} m")
        report.append(f'• Dış / Gidiş Sıcaklığı    : {dis_hava_sicaklik:.1f} °C / {gidis_sicaklik:.1f} °C')
        report.append(f'• Boru Basınç Kaybı (Kritik): {kritik_basinc_mss:.2f} mSS\n')
        report.append('-------------------------------------------------------------------------')
        report.append('🛠️ SEÇİLEN ISI POMPASI VE HİBRİT REZİSTANS KRİTERLERİ')
        report.append('-------------------------------------------------------------------------')
        report.append(f'• Onaylı Isı Pompası Modeli: 1 Adet × {katalog_kw} kW Inverter Ticari Seri')
        report.append(f'• Kompresör Isıl Kapasitesi: {katalog_kw}.00 kW (35°C EN 14511 Normu)')
        report.append(f'• Bivalan Denge Sıcaklığı  : {bivalan_t:.1f} °C')
        report.append(f'• Takviye Elektrik Rezistansı: {rezistans_gucu_kw} kW (Pik yük ve defrost yedeklemesi)')
        report.append(f'• Toplam Sistem Kapasitesi : {katalog_kw + rezistans_gucu_kw} kW Maksimum Isıtma Gücü\n')
        report.append('-------------------------------------------------------------------------')
        report.append('🚰 HİDROLİK TESİSAT VE SİRKÜLASYON POMPASI SEÇİM KRİTERLERİ')
        report.append('-------------------------------------------------------------------------')
        report.append(f'• Tesisat Sirkülasyon Debisi: {debi_m3h:.2f} m³/h')
        report.append(f'• Kritik Hat Boru Kaybı    : {kritik_basinc_mss:.2f} mSS')
        report.append(f'• Cihaz İçi Eşanjör Direnci : {cihaz_ici_direnc_mss:.1f} mSS')
        report.append(f'• Pompaya Esas Toplam Basınç: {toplam_basinc_mss:.2f} mSS (Tesisat Güvenlikli)')
        report.append(f'• Önerilen Buffer Tank Hacmi: {buffer_tank_hacmi_l} Litre Akümülasyon Tankı\n')
        report.append('-------------------------------------------------------------------------')
        report.append('📈 ENERJİ VERİMLİLİĞİ VE ÇEVRESEL PERFORMANS')
        report.append('-------------------------------------------------------------------------')
        report.append(f'• Net Sezonluk / Çevrim COP: {cop:.2f} (EN 14511 & Defrost Düzeltmeli)')
        report.append(f'• Şebeke Elektrik Çekiş Gücü: {P_elektrik_kW:.2f} kW')
        report.append(f'• Yıllık Enerji Tüketimi   : {yillik_enerji_kWh:,.1f} kWh / Yıl'.replace(',', '.'))
        report.append(f'• Yıllık CO2 Karbon Salınımı: {co2_salinim:.2f} Ton CO2 / Yıl (Yeşil Sertifika Uyumlu)')
        rapor_metni = '\n'.join(report)
        return {**{'kapsam': kapsam, 'yapi_turu': yapi_turu, 'ham_watt': ham_watt, 'cop': cop, 'elektrik_kw': P_elektrik_kW, 'yillik_kwh': yillik_enerji_kWh, 'katalog_kw': katalog_kw, 'rezistans_kw': rezistans_gucu_kw, 'buffer_l': buffer_tank_hacmi_l, 'debi_m3h': debi_m3h, 'kritik_basinc_mss': kritik_basinc_mss, 'toplam_basinc_mss': toplam_basinc_mss}, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}
AKUMULASYON_KATALOG: List[Tuple[int, int, int, int]] = [(500, 700, 1500, 120), (750, 800, 1700, 160), (1000, 900, 1900, 210), (1250, 950, 2000, 250), (1500, 1000, 2100, 290), (2000, 1100, 2300, 360), (2500, 1200, 2500, 430), (3000, 1300, 2700, 510), (4000, 1450, 2900, 650), (5000, 1600, 3100, 800)]

def katalogdan_sec_akumulasyon(hacim: float) -> Tuple[int, int, int, int]:
    for h, c, y, a in sorted(AKUMULASYON_KATALOG, key=lambda x: x[0]):
        if h >= hacim:
            return (h, c, y, a)
    return AKUMULASYON_KATALOG[-1]
BOYLER_KATALOG: List[Tuple[int, int, int, int]] = [(200, 550, 1200, 85), (300, 550, 1500, 110), (500, 650, 1700, 160), (750, 750, 1900, 220), (1000, 850, 2100, 290), (1500, 1000, 2300, 380), (2000, 1100, 2500, 480), (2500, 1200, 2700, 580), (3000, 1300, 2900, 680)]

def katalogdan_sec_boyler(hacim: float) -> Tuple[int, int, int, int]:
    for h, c, y, a in sorted(BOYLER_KATALOG, key=lambda x: x[0]):
        if h >= hacim:
            return (h, c, y, a)
    return BOYLER_KATALOG[-1]

class AkumulasyonTankiAltFrameWeb:

    def _din_4708_eszaman_bul(self, kisi_sayisi: int) -> float:
        if kisi_sayisi <= 10:
            return 1.0
        elif kisi_sayisi <= 20:
            return 0.85
        elif kisi_sayisi <= 50:
            return 0.7
        elif kisi_sayisi <= 100:
            return 0.55
        elif kisi_sayisi <= 200:
            return 0.45
        else:
            return 0.35

    def hesapla(self, kss_modu: bool=True, kisi: int=50, t_gidis_c: float=60.0, t_soguk_c: float=7.0, emniyet_yuzde: float=10.0, sure_saat: float=2.0, tank_sayisi: int=1, yalitim_mm: float=50.0, ortam_c: float=20.0, tuketim_l_kisi_gun: float=60.0, yapi_tipi: str='Konut (Apartman)', kazan_kw: float=25.0):
        hesap_adimlari = []
        kisi = int(str(kisi).replace(',', '.') or 0)
        eszaman = self._din_4708_eszaman_bul(kisi)
        t_gidis = float(str(t_gidis_c).replace(',', '.') or 0)
        t_donus = float(str(t_soguk_c).replace(',', '.') or 0)
        emniyet = float(str(emniyet_yuzde).replace(',', '.') or 10) / 100.0
        sure = float(str(sure_saat).replace(',', '.') or 2)
        tank_sayisi = int(str(tank_sayisi))
        yalitim = float(str(yalitim_mm).replace(',', '.') or 50)
        ortam = float(str(ortam_c).replace(',', '.') or 20)
        delta_t = t_gidis - t_donus
        _trace(hesap_adimlari, 'delta_t', 't_gidis - t_donus', delta_t, locals())
        if delta_t <= 0:
            raise ValueError('Gidiş sıcaklığı dönüşten büyük olmalı.')
            return
        rapor = {'mod': 'KSS' if kss_modu else 'ISITMA', 'girdiler': {}, 'ara': {}, 'sonuc': {}, 'metod': ''}
        if kss_modu:
            if kisi <= 0:
                raise ValueError('Kişi sayısı pozitif olmalı.')
                return
            lt_kisi_text = str(tuketim_l_kisi_gun)
            match = re.search('[\\d.]+', lt_kisi_text)
            lt_kisi = float(match.group()) if match else 60.0
            rapor['girdiler'] = {'Yapı': str(yapi_tipi), 'Kişi': kisi, 'Tüketim': f'{lt_kisi} L/gün', 'Eş Zamanlı': eszaman, 'Tgidiş': t_gidis, 'Tdönüş': t_donus, 'Süre': sure, 'Emniyet': f'%{emniyet * 100:.0f}', 'Tank Sayısı': tank_sayisi, 'Yalıtım': f'{yalitim} mm', 'Ortam': ortam}
            gunluk = kisi * lt_kisi
            _trace(hesap_adimlari, 'gunluk', 'kisi * lt_kisi', gunluk, locals())
            pik = gunluk * 0.3
            _trace(hesap_adimlari, 'pik', 'gunluk * 0.3', pik, locals())
            hacim = pik * 0.8
            _trace(hesap_adimlari, 'hacim', 'pik * 0.8', hacim, locals())
            enerji = hacim * 4.18 * delta_t
            _trace(hesap_adimlari, 'enerji', 'hacim * 4.18 * delta_t', enerji, locals())
            guc = enerji / (sure * 3600.0) * (1.0 + emniyet)
            _trace(hesap_adimlari, 'guc', 'enerji / (sure * 3600.0) * (1.0 + emniyet)', guc, locals())
            V_m3 = hacim / 1000.0
            _trace(hesap_adimlari, 'V_m3', 'hacim / 1000.0', V_m3, locals())
            D = (4.0 * V_m3 / (math.pi * 2.0)) ** (1.0 / 3.0)
            _trace(hesap_adimlari, 'D', '(4.0 * V_m3 / (math.pi * 2.0)) ** (1.0 / 3.0)', D, locals())
            H = 2.0 * D
            _trace(hesap_adimlari, 'H', '2.0 * D', H, locals())
            A = math.pi * D * H + 2.0 * math.pi * (D / 2.0) ** 2
            _trace(hesap_adimlari, 'A', 'math.pi * D * H + 2.0 * math.pi * (D / 2.0) ** 2', A, locals())
            R = yalitim / 1000.0 / 0.04
            _trace(hesap_adimlari, 'R', 'yalitim / 1000.0 / 0.04', R, locals())
            kayip = A * (t_gidis - ortam) / R / 1000.0
            _trace(hesap_adimlari, 'kayip', 'A * (t_gidis - ortam) / R / 1000.0', kayip, locals())
            rapor['ara'] = {'Günlük İhtiyaç': f'{gunluk:.0f} L', 'Pik Saatlik': f'{pik:.0f} L/saat', 'Depolama Faktörü': '0.80 (DIN 4708)', 'Enerji': f'{enerji:.0f} kJ', 'Tank Yüzey Alanı': f'{A:.2f} m²', 'Yalıtım Direnci': f'{R:.2f} m²K/W'}
            rapor['sonuc'] = {'Toplam Hacim': f'{hacim:.0f} L', 'Tank Başı Hacim': f'{hacim / tank_sayisi:.0f} L', 'Toplam Güç': f'{guc:.1f} kW', 'Serpantin Başı Güç': f'{guc / tank_sayisi:.1f} kW', 'Isı Kaybı': f'{kayip:.2f} kW'}
            rapor['metod'] = 'DIN 4708 / TS EN 12831'
        else:
            kazan = float(str(kazan_kw).replace(',', '.') or 0)
            if kazan <= 0:
                raise ValueError('Kazan kapasitesi pozitif olmalı.')
                return
            rapor['girdiler'] = {'Kazan': f'{kazan:.1f} kW', 'Tgidiş': t_gidis, 'Tdönüş': t_donus, 'Süre': sure, 'Emniyet': f'%{emniyet * 100:.0f}', 'Tank Sayısı': tank_sayisi, 'Yalıtım': f'{yalitim} mm', 'Ortam': ortam}
            V_min = kazan * 10.0 * 60.0 / (4.18 * delta_t)
            _trace(hesap_adimlari, 'V_min', 'kazan * 10.0 * 60.0 / (4.18 * delta_t)', V_min, locals())
            V_pratik = kazan * 30.0
            _trace(hesap_adimlari, 'V_pratik', 'kazan * 30.0', V_pratik, locals())
            hacim = max(V_min, V_pratik) * (1.0 + emniyet)
            _trace(hesap_adimlari, 'hacim', 'max(V_min, V_pratik) * (1.0 + emniyet)', hacim, locals())
            guc = kazan * (1.0 + emniyet)
            _trace(hesap_adimlari, 'guc', 'kazan * (1.0 + emniyet)', guc, locals())
            V_m3 = hacim / 1000.0
            _trace(hesap_adimlari, 'V_m3', 'hacim / 1000.0', V_m3, locals())
            D = (4.0 * V_m3 / (math.pi * 2.0)) ** (1.0 / 3.0)
            _trace(hesap_adimlari, 'D', '(4.0 * V_m3 / (math.pi * 2.0)) ** (1.0 / 3.0)', D, locals())
            H = 2.0 * D
            _trace(hesap_adimlari, 'H', '2.0 * D', H, locals())
            A = math.pi * D * H + 2.0 * math.pi * (D / 2.0) ** 2
            _trace(hesap_adimlari, 'A', 'math.pi * D * H + 2.0 * math.pi * (D / 2.0) ** 2', A, locals())
            R = yalitim / 1000.0 / 0.04
            _trace(hesap_adimlari, 'R', 'yalitim / 1000.0 / 0.04', R, locals())
            kayip = A * (t_gidis - ortam) / R / 1000.0
            _trace(hesap_adimlari, 'kayip', 'A * (t_gidis - ortam) / R / 1000.0', kayip, locals())
            rapor['ara'] = {'Min Hacim (10dk)': f'{V_min:.0f} L', 'Pratik Hacim (30L/kW)': f'{V_pratik:.0f} L', 'Seçilen Baz': f'{max(V_min, V_pratik):.0f} L', 'Tank Yüzey Alanı': f'{A:.2f} m²', 'Yalıtım Direnci': f'{R:.2f} m²K/W'}
            rapor['sonuc'] = {'Toplam Hacim': f'{hacim:.0f} L', 'Tank Başı Hacim': f'{hacim / tank_sayisi:.0f} L', 'Toplam Güç': f'{guc:.1f} kW', 'Serpantin Başı Güç': f'{guc / tank_sayisi:.1f} kW', 'Isı Kaybı': f'{kayip:.2f} kW'}
            rapor['metod'] = 'Pratik (max 10dk modülasyon, 30L/kW)'
        genlesme_hacmi = hacim * 0.04 * (1.0 + emniyet)
        _trace(hesap_adimlari, 'genlesme_hacmi', 'hacim * 0.04 * (1.0 + emniyet)', genlesme_hacmi, locals())
        standart_tanklar = [8, 12, 19, 24, 35, 50, 80, 100, 150, 200, 300, 500]
        secilen_tank = min([t for t in standart_tanklar if t >= genlesme_hacmi], default=standart_tanklar[-1])
        rapor['sonuc']['Genleşme Tankı Seçimi'] = f'{secilen_tank} L Kapalı Genleşme'
        sec_h, cap_mm, yuk_mm, agir_kg = katalogdan_sec_akumulasyon(hacim)
        rapor['sonuc']['Standart Model'] = f'{sec_h} L'
        rapor['sonuc']['Çap'] = f'{cap_mm} mm'
        rapor['sonuc']['Yükseklik'] = f'{yuk_mm} mm'
        rapor['sonuc']['Boş Ağırlık'] = f'{agir_kg} kg'
        return {**rapor, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}
AKUMULASYON_KATALOG: List[Tuple[int, int, int, int]] = [(500, 700, 1500, 120), (750, 800, 1700, 160), (1000, 900, 1900, 210), (1250, 950, 2000, 250), (1500, 1000, 2100, 290), (2000, 1100, 2300, 360), (2500, 1200, 2500, 430), (3000, 1300, 2700, 510), (4000, 1450, 2900, 650), (5000, 1600, 3100, 800)]

def katalogdan_sec_akumulasyon(hacim: float) -> Tuple[int, int, int, int]:
    for h, c, y, a in sorted(AKUMULASYON_KATALOG, key=lambda x: x[0]):
        if h >= hacim:
            return (h, c, y, a)
    return AKUMULASYON_KATALOG[-1]
BOYLER_KATALOG: List[Tuple[int, int, int, int]] = [(200, 550, 1200, 85), (300, 550, 1500, 110), (500, 650, 1700, 160), (750, 750, 1900, 220), (1000, 850, 2100, 290), (1500, 1000, 2300, 380), (2000, 1100, 2500, 480), (2500, 1200, 2700, 580), (3000, 1300, 2900, 680)]

def katalogdan_sec_boyler(hacim: float) -> Tuple[int, int, int, int]:
    for h, c, y, a in sorted(BOYLER_KATALOG, key=lambda x: x[0]):
        if h >= hacim:
            return (h, c, y, a)
    return BOYLER_KATALOG[-1]

class BoylerSecimiAltFrameWeb:

    def _din_4708_eszaman_bul(self, kisi_sayisi: int) -> float:
        if kisi_sayisi <= 10:
            return 1.0
        elif kisi_sayisi <= 20:
            return 0.85
        elif kisi_sayisi <= 50:
            return 0.7
        elif kisi_sayisi <= 100:
            return 0.55
        elif kisi_sayisi <= 200:
            return 0.45
        else:
            return 0.35

    def hesapla(self, kisi: int=50, tuketim_l_kisi_gun: float=60.0, t_boyler_c: float=60.0, t_soguk_c: float=7.0, sure_saat: float=2.0, emniyet_yuzde: float=10.0, u_w_m2k: float=1000.0, yapi_tipi: str='Konut (Apartman)'):
        hesap_adimlari = []
        kisi = int(str(kisi).replace(',', '.') or 0)
        eszaman = self._din_4708_eszaman_bul(kisi)
        if kisi <= 0:
            raise ValueError('Kişi sayısı pozitif olmalı.')
            return
        lt_kisi_text = str(tuketim_l_kisi_gun)
        lt_kisi = float(lt_kisi_text)
        t_boyler = float(str(t_boyler_c).replace(',', '.') or 60)
        t_soguk = float(str(t_soguk_c).replace(',', '.') or 7)
        sure = float(str(sure_saat).replace(',', '.') or 2)
        emniyet = float(str(emniyet_yuzde).replace(',', '.') or 10) / 100.0
        U = float(str(u_w_m2k).replace(',', '.') or 1000)
        delta_t = t_boyler - t_soguk
        _trace(hesap_adimlari, 'delta_t', 't_boyler - t_soguk', delta_t, locals())
        if delta_t <= 0:
            raise ValueError('Boyler sıcaklığı soğuk sudan büyük olmalı.')
            return
        gunluk = kisi * lt_kisi
        _trace(hesap_adimlari, 'gunluk', 'kisi * lt_kisi', gunluk, locals())
        pik = gunluk * eszaman
        _trace(hesap_adimlari, 'pik', 'gunluk * eszaman', pik, locals())
        hacim = pik * 0.75
        _trace(hesap_adimlari, 'hacim', 'pik * 0.75', hacim, locals())
        enerji = hacim * 4.18 * delta_t
        _trace(hesap_adimlari, 'enerji', 'hacim * 4.18 * delta_t', enerji, locals())
        guc = enerji / (sure * 3600.0) * (1.0 + emniyet)
        _trace(hesap_adimlari, 'guc', 'enerji / (sure * 3600.0) * (1.0 + emniyet)', guc, locals())
        t_kazan_giris = 80.0
        t_kazan_cikis = 60.0
        dt1 = t_kazan_giris - t_boyler
        _trace(hesap_adimlari, 'dt1', 't_kazan_giris - t_boyler', dt1, locals())
        dt2 = t_kazan_cikis - t_soguk
        _trace(hesap_adimlari, 'dt2', 't_kazan_cikis - t_soguk', dt2, locals())
        if dt1 > 0 and dt2 > 0 and (dt1 != dt2):
            lmtd = (dt1 - dt2) / math.log(dt1 / dt2)
            _trace(hesap_adimlari, 'lmtd', '(dt1 - dt2) / math.log(dt1 / dt2)', lmtd, locals())
        else:
            lmtd = (dt1 + dt2) / 2.0
            _trace(hesap_adimlari, 'lmtd', '(dt1 + dt2) / 2.0', lmtd, locals())
        alan = guc * 1000.0 / (U * lmtd) if lmtd > 0 else 0.0
        _trace(hesap_adimlari, 'alan', 'guc * 1000.0 / (U * lmtd) if lmtd > 0 else 0.0', alan, locals())
        debi = guc * 0.86 / delta_t if delta_t > 0 else 0
        _trace(hesap_adimlari, 'debi', 'guc * 0.86 / delta_t if delta_t > 0 else 0', debi, locals())
        if debi <= 1.5:
            cap = 'DN25 (1")'
        elif debi <= 3.0:
            cap = 'DN32 (1¼")'
        elif debi <= 6.0:
            cap = 'DN40 (1½")'
        else:
            cap = 'DN50 (2")'
        genlesme_hacmi = hacim * 0.04 * (1.0 + emniyet)
        _trace(hesap_adimlari, 'genlesme_hacmi', 'hacim * 0.04 * (1.0 + emniyet)', genlesme_hacmi, locals())
        standart_tanklar = [8, 12, 19, 24, 35, 50, 80, 100, 150, 200, 300, 500]
        secilen_tank = min([t for t in standart_tanklar if t >= genlesme_hacmi], default=standart_tanklar[-1])
        sec_h, cap_mm, yuk_mm, agir_kg = katalogdan_sec_boyler(hacim)
        return {**{'mod': 'BOYLER', 'girdiler': {'Yapı': str(yapi_tipi), 'Kişi': kisi, 'Tüketim': f'{lt_kisi} L/gün', 'Eş Zamanlı': eszaman, 'Tboyler': t_boyler, 'Tsoguk': t_soguk, 'Süre': sure, 'Emniyet': f'%{emniyet * 100:.0f}', 'U': f'{U} W/m²K'}, 'ara': {'Günlük İhtiyaç': f'{gunluk:.0f} L', 'Pik Hacim': f'{pik:.0f} L', 'Depolama Faktörü': '0.75', 'Enerji': f'{enerji:.0f} kJ', 'Debi': f'{debi:.2f} m³/h', 'LMTD Değeri': f'{lmtd:.2f} °C'}, 'sonuc': {'Boyler Hacmi': f'{hacim:.0f} L', 'Isıtma Gücü': f'{guc:.1f} kW', 'Serpantin Alanı': f'{alan:.2f} m²', 'Bağlantı Çapı': cap, 'Genleşme Tankı Seçimi': f'{secilen_tank} L Kapalı Genleşme', 'Standart Model': f'{sec_h} L', 'Çap': f'{cap_mm} mm', 'Yükseklik': f'{yuk_mm} mm', 'Boş Ağırlık': f'{agir_kg} kg'}}, 'hesap_adimlari': hesap_adimlari, 'rapor_metni': locals().get('rapor_metni', '')}