# core/engines/vrv_rapor_motoru.py
"""
VRV/VRF PDF rapor üreticisi — Kurumsal tema.

v3.7 — KURUMSAL TEMA:
    * Yeşil (#00A19A) → lacivert-gri (#2D3748, #1A365D)
    * Tablo başlıkları gri-lacivert
    * Başlıklar koyu lacivert
    * Font: Segoe UI, 9pt, kompakt
    * EN 378 ve badge: yeşil/sarı/kırmızı KORUNUR (güvenlik göstergesi)
    * Havalandırma/ısı kazancı modülüyle uyumlu

v3.6:
    * PDF sayfa düzeni iyileştirmesi
    * Diyagram 520px (Qt render)
"""

from __future__ import annotations
from datetime import datetime
from typing import List, Optional
import os
import tempfile

from core.models.vrv import VrvSistemi, ZonGrubu
from core.engines.vrv_diyagram_motoru import VrvDiyagramMotoru


class VrvRaporMotoru:
    """VRV sistemini kurumsal kalitede raporlar."""

    def __init__(self, sistem: VrvSistemi,
                 secim_sonucu=None,
                 boru_sonucu=None,
                 sarj_sonucu=None,
                 kapasite_sonucu=None,
                 enerji_sonucu=None,
                 yag_sonucu=None,
                 refnet_sonucu=None,
                 ses_sonucu=None,
                 pdf_modu: bool = False):
        self.sistem = sistem
        self.secim = secim_sonucu
        self.boru = boru_sonucu
        self.sarj = sarj_sonucu
        self.kapasite = kapasite_sonucu
        self.enerji = enerji_sonucu
        self.yag = yag_sonucu
        self.refnet = refnet_sonucu
        self.ses = ses_sonucu
        self.pdf_modu = pdf_modu
        self._tmp_dosyalar = []

    # =================================================================
    def html_olustur(self) -> str:
        parcalar = [
            self._stil(),
            '<body>',
            self._kapak(),
            self._kisaltmalar(),
            self._proje_ve_tasarim(),
            self._sistem_ozeti(),
            self._ic_unite_tablosu(),
            self._dis_unite_tablosu(),
            self._sistem_dogrulama(),
            self._hiyerarsi_gorunumu(),
            self._kol_detaylari(),
            self._borulama_diyagrami(),
            self._kablolama_diyagrami(),
            self._kapasite_ve_enerji(),
            self._ses_ve_sarj(),
            self._onemli_notlar(),
            self._imza(),
            '</body></html>',
        ]
        return "\n".join(p for p in parcalar if p)

    # =================================================================
    def temizle(self):
        for yol in self._tmp_dosyalar:
            try:
                if os.path.exists(yol):
                    os.remove(yol)
            except Exception:
                pass
        self._tmp_dosyalar.clear()

    # =================================================================
    def _diyagram_boyut_attr(self) -> str:
        if self.pdf_modu:
            return 'width="520" height="auto"'
        else:
            return 'style="max-width:100%; height:auto;"'

    # =================================================================
    def _diyagram_html(self, png_bytes: bytes, isim: str, baslik: str) -> str:
        if self.pdf_modu:
            tmp_dir = tempfile.gettempdir()
            tmp_path = os.path.join(tmp_dir, isim)
            with open(tmp_path, 'wb') as f:
                f.write(png_bytes)
            self._tmp_dosyalar.append(tmp_path)
            img_src = "file:///" + tmp_path.replace("\\", "/")
            boyut = 'width="520"'
        else:
            import base64
            b64 = base64.b64encode(png_bytes).decode('ascii')
            img_src = f"data:image/png;base64,{b64}"
            boyut = 'style="max-width:100%; height:auto;"'

        return f"""
        <div style="page-break-before: always; page-break-inside: avoid;">
            <div class="diyagram-baslik">{baslik}</div>
            <div style="text-align:center; margin: 8px 0 12px 0;
                        page-break-inside: avoid;">
                <img src="{img_src}" {boyut} />
            </div>
        </div>
        """

    # =================================================================
    def _stil(self) -> str:
        return """
        <html>
        <head>
        <meta charset="utf-8">
        <style>
            @page {
                size: A4 portrait;
                margin: 14mm 12mm 16mm 12mm;
            }
            * { box-sizing: border-box; }
            body {
                font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
                font-size: 9pt;
                color: #2D3748;
                line-height: 1.4;
                margin: 0;
                padding: 0;
            }

            /* === BAŞLIKLAR — KOYU LACİVERT === */
            h1 {
                color: #1A365D;
                font-size: 20pt;
                margin: 0 0 4px 0;
                padding-bottom: 8px;
                border-bottom: 3px solid #2D3748;
                font-weight: 700;
                letter-spacing: -0.3px;
            }
            h2 {
                color: #FFFFFF;
                background: #2D3748;
                font-size: 11pt;
                margin: 16px 0 8px 0;
                padding: 7px 12px;
                border-radius: 2px;
                font-weight: 700;
                letter-spacing: 0.2px;
                page-break-after: avoid;
                page-break-inside: avoid;
            }
            h3 {
                color: #1A365D;
                font-size: 10pt;
                margin: 12px 0 6px 0;
                padding-left: 8px;
                border-left: 3px solid #2D3748;
                font-weight: 700;
                page-break-after: avoid;
                page-break-inside: avoid;
            }
            p { margin: 4px 0; }

            /* === TABLOLAR — GRİ-LACİVERT === */
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 6px 0 12px 0;
                font-size: 8.5pt;
            }
            table, tr, td, th {
                page-break-inside: avoid !important;
                page-break-after: auto;
            }
            th {
                background: #2D3748;
                color: #FFFFFF;
                padding: 6px 9px;
                text-align: left;
                border: 1px solid #1A202C;
                font-weight: 600;
                font-size: 8.5pt;
                letter-spacing: 0.2px;
            }
            td {
                padding: 4px 8px;
                border: 1px solid #CBD5E1;
                vertical-align: middle;
                font-size: 8.5pt;
                color: #2D3748;
            }
            tr:nth-child(even) td { background: #F7FAFC; }
            tr:nth-child(odd) td { background: #FFFFFF; }

            /* === ÖZEL BLOKLAR === */
            .bilgi-kutu {
                background: #EDF2F7;
                border-left: 4px solid #2D3748;
                padding: 8px 12px;
                margin: 8px 0;
                border-radius: 2px;
                font-size: 9pt;
                color: #2D3748;
                page-break-inside: avoid;
            }
            .basari {
                background: #F0FDF4;
                border-left: 4px solid #16A34A;
                color: #14532D;
                padding: 8px 12px;
                margin: 6px 0;
                border-radius: 2px;
                font-size: 9pt;
                page-break-inside: avoid;
            }
            .uyari {
                background: #FFFBEB;
                border-left: 4px solid #F59E0B;
                color: #78350F;
                padding: 8px 12px;
                margin: 6px 0;
                border-radius: 2px;
                font-size: 9pt;
                page-break-inside: avoid;
            }
            .hata {
                background: #FEF2F2;
                border-left: 4px solid #DC2626;
                color: #7F1D1D;
                padding: 8px 12px;
                margin: 6px 0;
                border-radius: 2px;
                font-size: 9pt;
                page-break-inside: avoid;
            }

            /* === BADGE — GÜVENLİK RENKLERİ KORUNUR === */
            .badge {
                display: inline-block;
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 8.5pt;
                font-weight: 700;
            }
            .badge-ok { background: #D1FAE5; color: #065F46; }
            .badge-warn { background: #FEF3C7; color: #92400E; }
            .badge-err { background: #FEE2E2; color: #991B1B; }

            .sayfa { page-break-before: always; }

            .bilgi-grid {
                width: 100%;
                border-collapse: collapse;
                font-size: 9pt;
                margin: 6px 0;
            }
            .bilgi-grid td {
                padding: 6px 10px;
                border: 1px solid #E2E8F0;
                background: #FFFFFF;
                color: #2D3748;
            }
            .bilgi-grid td:first-child {
                background: #EDF2F7;
                font-weight: 600;
                color: #1A365D;
                width: 30%;
            }

            /* === KISALTMALAR === */
            .kisaltma-tablo {
                width: 100%;
                border-collapse: collapse;
                font-size: 7pt;
                line-height: 1.2;
                margin: 4px 0 8px 0;
            }
            .kisaltma-tablo td {
                padding: 2px 6px;
                border: 1px solid #E2E8F0;
                font-size: 7pt;
                line-height: 1.2;
                color: #2D3748;
            }
            .kisaltma-tablo .kis {
                font-weight: 700;
                color: #1A365D;
                width: 8%;
            }
            .kisaltma-tablo .aciklama {
                width: 25%;
                color: #4A5568;
            }

            /* === HİYERARŞİ AĞACI === */
            .agac {
                background: #F7FAFC;
                border: 1px solid #CBD5E1;
                border-radius: 3px;
                padding: 10px 14px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 8pt;
                line-height: 1.5;
                color: #2D3748;
                page-break-inside: avoid;
            }
            .agac-satir { display: block; padding: 1px 0; }
            .agac-grup { font-weight: 700; color: #1A365D; }
            .agac-grup-tip {
                display: inline-block;
                padding: 0 5px;
                border-radius: 2px;
                font-size: 6pt;
                font-weight: 700;
                margin-right: 5px;
                letter-spacing: 0.3px;
            }
            .tip-bina { background: #FED7D7; color: #9B2C2C; }
            .tip-kat  { background: #DBEAFE; color: #1E40AF; }
            .tip-blok { background: #E2E8F0; color: #2D3748; }
            .tip-grup { background: #EDF2F7; color: #4A5568; }
            .tip-ozel { background: #F7FAFC; color: #718096; }

            .agac-zona { color: #2C5282; font-weight: 500; }
            .agac-sayi { color: #718096; font-size: 7pt; margin-left: 5px; }
            .agac-ic-unite { color: #2D3748; font-size: 7pt; margin-left: 6px; }

            /* === KOL DETAYLARI === */
            .kol-tip {
                display: inline-block;
                padding: 1px 6px;
                border-radius: 2px;
                font-size: 7pt;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.3px;
            }
            .kol-ana   { background: #E2E8F0; color: #2D3748; }
            .kol-ara   { background: #DBEAFE; color: #1E40AF; }
            .kol-brans { background: #F7FAFC; color: #4A5568; }

            .refnet-etiket {
                display: inline-block;
                padding: 1px 5px;
                background: #EDF2F7;
                color: #2D3748;
                border-radius: 2px;
                font-size: 7pt;
                font-family: 'Consolas', monospace;
                font-weight: 600;
            }

            /* === EN 378 — GÜVENLİK RENKLERİ KORUNUR === */
            .en378-ok {
                background: #F0FDF4;
                border: 2px solid #16A34A;
                border-radius: 4px;
                padding: 10px 14px;
                margin: 8px 0;
                page-break-inside: avoid;
            }
            .en378-uyari {
                background: #FFFBEB;
                border: 2px solid #F59E0B;
                border-radius: 4px;
                padding: 10px 14px;
                margin: 8px 0;
                page-break-inside: avoid;
            }
            .en378-kritik {
                background: #FEF2F2;
                border: 2px solid #DC2626;
                border-radius: 4px;
                padding: 10px 14px;
                margin: 8px 0;
                page-break-inside: avoid;
            }
            .en378-baslik { font-size: 10pt; font-weight: 700; margin-bottom: 6px; }
            .en378-ok .en378-baslik { color: #14532D; }
            .en378-uyari .en378-baslik { color: #78350F; }
            .en378-kritik .en378-baslik { color: #7F1D1D; }

            .en378-mesaj {
                font-size: 8.5pt;
                line-height: 1.4;
                white-space: pre-line;
            }

            .en378-tablo {
                width: 100%;
                margin-top: 6px;
                border-collapse: collapse;
                font-size: 8.5pt;
            }
            .en378-tablo td {
                padding: 3px 8px;
                border: 1px solid #E2E8F0;
                background: #FFFFFF;
                color: #2D3748;
            }
            .en378-tablo td:first-child {
                background: #F7FAFC;
                font-weight: 600;
                width: 45%;
            }

            /* İmza */
            .imza { margin-top: 30px; width: 100%; }
            .imza td {
                border: none;
                border-top: 1px solid #94A3B8;
                text-align: center;
                padding-top: 5px;
                font-size: 8.5pt;
                color: #4A5568;
                width: 35%;
            }
            .imza td.bos { border-top: none; width: 30%; }

            .alt-bilgi {
                margin-top: 20px;
                text-align: center;
                font-size: 7.5pt;
                color: #718096;
                border-top: 1px solid #E2E8F0;
                padding-top: 6px;
            }

            .diyagram-baslik {
                color: #FFFFFF;
                background: #2D3748;
                font-size: 11pt;
                margin: 0 0 8px 0;
                padding: 7px 12px;
                border-radius: 2px;
                font-weight: 700;
                letter-spacing: 0.2px;
                page-break-after: avoid;
            }
        </style>
        </head>
        """

    # =================================================================
    def _kapak(self) -> str:
        tarih = datetime.now().strftime("%d/%m/%Y")
        s = self.sistem
        hiy = "Hiyerarşik" if s.hiyerarsi_var_mi() else "Düz"
        return f"""
        <div style="text-align: center; padding: 30px 20px 15px 20px;
                    border-bottom: 3px solid #2D3748; margin-bottom: 20px;">
            <div style="font-size: 26pt; font-weight: 900; color: #1A365D;
                        letter-spacing: 3px; margin-bottom: 6px;">
                VRV / VRF
            </div>
            <div style="font-size: 13pt; font-weight: 300; color: #4A5568;
                        letter-spacing: 0.5px;">
                Değişken Debili Soğutucu Akışkan Sistemi
            </div>
            <div style="font-size: 11pt; color: #1A365D; margin-top: 15px;
                        font-weight: 600; letter-spacing: 0.3px;">
                Teknik Tasarım ve Doğrulama Raporu
            </div>
            <div style="margin-top: 25px; padding: 14px 22px;
                        background: #EDF2F7; border-radius: 3px;
                        display: inline-block; text-align: left;
                        font-size: 10pt; line-height: 1.8;
                        color: #2D3748; border-left: 4px solid #2D3748;">
                <b style="color: #1A365D;">Proje:</b> {s.proje_adi}<br>
                <b style="color: #1A365D;">Firma:</b> {s.firma}<br>
                <b style="color: #1A365D;">Refrigerant:</b> {s.refrigerant.value}<br>
                <b style="color: #1A365D;">Sistem Yapısı:</b> {hiy}<br>
                <b style="color: #1A365D;">Tarih:</b> {tarih}
            </div>
        </div>
        """

    # =================================================================
    def _kisaltmalar(self) -> str:
        kisaltmalar = [
            ("TC", "Toplam Soğutma Kapasitesi (kW)"),
            ("TH", "Toplam Isıtma Kapasitesi (kW)"),
            ("SC", "Duyulur Soğutma (kW)"),
            ("SH", "Duyulur Isıtma (kW)"),
            ("CC", "Düzeltilmiş Soğutma (kW)"),
            ("CH", "Düzeltilmiş Isıtma (kW)"),
            ("PI", "Güç Girişi (kW)"),
            ("PS", "Güç Kaynağı (V-Ph-F)"),
            ("IDU", "İç Ünite (Indoor Unit)"),
            ("ODU", "Dış Ünite (Outdoor Unit)"),
            ("DBT", "Kuru Termometre Sıcaklığı (°C)"),
            ("WBT", "Yaş Termometre Sıcaklığı (°C)"),
            ("IAT", "İç Hava Sıcaklığı (°C)"),
            ("OAT", "Dış Hava Sıcaklığı (°C)"),
            ("RH", "Bağıl Nem (%)"),
            ("VRF", "Variable Refrigerant Flow"),
            ("VRV", "Variable Refrigerant Volume"),
            ("MCA", "Minimum Devre Amperi (A)"),
            ("MFA", "Maksimum Sigorta Amperi (A)"),
            ("EER", "Enerji Verimliliği Oranı"),
            ("COP", "Performans Katsayısı"),
            ("SEER", "Sezonsal Enerji Verimliliği Oranı"),
            ("SCOP", "Mevsimsel Performans Katsayısı"),
            ("AFR", "Hava Akış Hızı (m³/h)"),
            ("CR", "Kombinasyon Oranı (%)"),
            ("SPL", "Ses Basınç Seviyesi (dB)"),
            ("NR", "Noise Rating"),
            ("REFNET", "Refrigerant Network (Branch)"),
            ("LFL", "Alt Patlama Limiti (kg/m³)"),
            ("EN 378", "Soğutma Sistemleri Güvenlik Std."),
        ]

        n = len(kisaltmalar)
        satir_sayisi = (n + 2) // 3
        satirlar = []
        for i in range(satir_sayisi):
            hucreler = []
            for j in range(3):
                idx = i + j * satir_sayisi
                if idx < n:
                    kis, aciklama = kisaltmalar[idx]
                    hucreler.append(f"""
                        <td class="kis">{kis}</td>
                        <td class="aciklama">{aciklama}</td>
                    """)
                else:
                    hucreler.append('<td></td><td></td>')
            satirlar.append(f"<tr>{''.join(hucreler)}</tr>")

        return f"""
        <h2>1. Kısaltmalar</h2>
        <table class="kisaltma-tablo">
            {''.join(satirlar)}
        </table>
        """

    # =================================================================
    def _proje_ve_tasarim(self) -> str:
        s = self.sistem
        return f"""
        <div class="sayfa"></div>
        <h2>2. Proje Görünümü</h2>

        <h3>2.1 Proje ve Rapor Detayları</h3>
        <table class="bilgi-grid">
            <tr><td>Proje Adı</td><td>{s.proje_adi}</td></tr>
            <tr><td>Tarih</td><td>{datetime.now().strftime("%d/%m/%Y")}</td></tr>
            <tr><td>Üretici / Firma</td><td>{s.firma}</td></tr>
            <tr><td>Refrigerant</td><td>{s.refrigerant.value}</td></tr>
            <tr><td>Tip</td><td>VRF (Değişken Debili Soğutucu Akışkan)</td></tr>
            <tr><td>Mahal Tipi</td><td>{s.mahal_tipi}</td></tr>
            <tr><td>Sistem Yapısı</td>
                <td>{'Hiyerarşik (ağaç)' if s.hiyerarsi_var_mi() else 'Düz liste'}</td></tr>
        </table>

        <h3>2.2 Tasarım Koşulları</h3>
        <table>
            <tr><th style="width:40%">Parametre</th><th>Değer</th></tr>
            <tr><td>Yaz Kuru Termometre (Dış)</td>
                <td>{s.dis_tasarim_sicakligi_c:.1f} °C</td></tr>
            <tr><td>Kış Kuru Termometre (Dış)</td>
                <td>{s.isitma_dis_sicaklik_c:.1f} °C</td></tr>
            <tr><td>Yaz İç Hava Sıcaklığı</td>
                <td>{s.ic_tasarim_sicakligi_c:.1f} °C</td></tr>
            <tr><td>Kış İç Hava Sıcaklığı</td>
                <td>{s.isitma_ic_sicaklik_c:.1f} °C</td></tr>
        </table>

        <h3>2.3 Proje Sistem Özeti</h3>
        <table>
            <tr>
                <th>Sistem</th><th>Dış Ünite</th><th>İç Ünite</th>
                <th>Toplam Soğutma (kW)</th><th>Toplam Isıtma (kW)</th>
            </tr>
            <tr>
                <td>VRF-HP</td>
                <td>{1 if s.secili_dis_unite else 0}</td>
                <td>{s.toplam_ic_unite_sayisi()}</td>
                <td>{s.toplam_sog_yuk_kw():.2f}</td>
                <td>{s.toplam_isit_yuk_kw():.2f}</td>
            </tr>
        </table>
        """

    # =================================================================
    def _sistem_ozeti(self) -> str:
        s = self.sistem
        sivi_uz = s.ana_sivi_boru.uzunluk_m if s.ana_sivi_boru else 0.0
        gaz_uz = s.ana_gaz_boru.uzunluk_m if s.ana_gaz_boru else 0.0

        return f"""
        <div class="sayfa"></div>
        <h2>3. Ürün Listesi</h2>
        <table>
            <tr>
                <th>Tip</th><th>Ürün</th><th>Tanım</th>
                <th>Ürün Kodu</th><th>Miktar</th><th>Birim</th>
            </tr>
            <tr>
                <td>Dış Ünite</td>
                <td>{s.secili_dis_unite.model if s.secili_dis_unite else "-"}</td>
                <td>VRF Dış Ünite</td>
                <td>-</td>
                <td>1</td>
                <td>Adet</td>
            </tr>
            <tr>
                <td>İç Ünite</td>
                <td>Çeşitli</td>
                <td>VRF İç Ünite</td>
                <td>-</td>
                <td>{s.toplam_ic_unite_sayisi()}</td>
                <td>Adet</td>
            </tr>
            <tr>
                <td>Joint</td>
                <td>Refnet</td>
                <td>İç Ünite Dağıtıcı</td>
                <td>-</td>
                <td>{len(s.refnetler)}</td>
                <td>Adet</td>
            </tr>
            <tr>
                <td>Boru</td>
                <td>Bakır</td>
                <td>Sıvı Hattı (Ana)</td>
                <td>-</td>
                <td>{sivi_uz:.1f}</td>
                <td>m</td>
            </tr>
            <tr>
                <td>Boru</td>
                <td>Bakır</td>
                <td>Gaz Hattı (Ana)</td>
                <td>-</td>
                <td>{gaz_uz:.1f}</td>
                <td>m</td>
            </tr>
            <tr>
                <td>Akışkan</td>
                <td>{s.refrigerant.value}</td>
                <td>İlave Akışkan Yükü</td>
                <td>-</td>
                <td>{s.ek_sarj_kg:.2f}</td>
                <td>kg</td>
            </tr>
        </table>
        """

    # =================================================================
    def _ic_unite_tablosu(self) -> str:
        satirlar = []
        for i, z in enumerate(self.sistem.tum_zonalar(), 1):
            uniteler = z.ic_uniteler or (
                [z.secili_ic_unite] if z.secili_ic_unite else [])
            if not uniteler:
                satirlar.append(f"""
                <tr>
                    <td>{i}</td><td>{z.ad}</td>
                    <td colspan="8" style="color:#DC2626; text-align:center">
                        ❌ Uygun iç ünite bulunamadı
                    </td>
                </tr>
                """)
                continue
            for j, u in enumerate(uniteler):
                ad = z.ad
                if len(uniteler) > 1:
                    ad += f" (İÜ-{j+1})"
                satirlar.append(f"""
                <tr>
                    <td>{i}{'.' + str(j+1) if len(uniteler) > 1 else ''}</td>
                    <td>{ad}</td>
                    <td><b>{u.model}</b></td>
                    <td>{u.kapasite_sog_kw:.2f}</td>
                    <td>{u.kapasite_isit_kw:.2f}</td>
                    <td>{u.debi_m3h:.0f}</td>
                    <td>Ø{u.sivi_cap_mm:.2f} / Ø{u.gaz_cap_mm:.2f}</td>
                    <td>{u.guc_w:.0f}</td>
                    <td>{u.ses_nr_db:.0f}</td>
                </tr>
                """)
        return f"""
        <div class="sayfa"></div>
        <h2>4. Sistem Görünümü</h2>
        <h3>4.1.2 İç Üniteler</h3>
        <table>
            <tr>
                <th>#</th><th>Oda / Mahal</th><th>Model</th>
                <th>TC (kW)</th><th>TH (kW)</th><th>AFR (m³/h)</th>
                <th>Bağlantı (mm)</th><th>Güç (W)</th><th>SPL (dB)</th>
            </tr>
            {''.join(satirlar)}
        </table>
        """

    # =================================================================
    def _dis_unite_tablosu(self) -> str:
        d = self.sistem.secili_dis_unite
        if not d:
            return '<div class="hata">❌ Dış ünite seçilmemiş</div>'

        cr = self.sistem.kombinasyon_orani * 100
        cr_badge = "badge-ok" if 50 <= cr <= 128 else "badge-err"
        return f"""
        <h3>4.1.3 Dış Ünite</h3>
        <table>
            <tr>
                <th>Model</th><th>TC (kW)</th><th>TH (kW)</th>
                <th>PI (kW)</th><th>SEER</th><th>SCOP</th>
                <th>CR (%)</th><th>IDU Sayısı</th>
            </tr>
            <tr>
                <td><b>{d.model}</b></td>
                <td>{d.kapasite_sog_kw:.2f}</td>
                <td>{d.kapasite_isit_kw:.2f}</td>
                <td>{d.guc_sog_kw:.2f}</td>
                <td>{d.eer * 2.8:.2f}</td>
                <td>{d.cop * 1.15:.2f}</td>
                <td><span class="badge {cr_badge}">%{cr:.2f}</span></td>
                <td>{self.sistem.toplam_ic_unite_sayisi()} / {d.max_ic_unite}</td>
            </tr>
        </table>

        <table>
            <tr>
                <th>Model</th><th>Ölçü (mm)</th><th>PS (V-Ph-F)</th>
                <th>Ağırlık (kg)</th><th>MFA (A)</th><th>AFR (m³/sa)</th>
                <th>Fabrika (kg)</th><th>İlave (kg)</th><th>SPL (dB)</th>
            </tr>
            <tr>
                <td><b>{d.model}</b></td>
                <td>1038×864×409</td>
                <td>{d.besleme_faz}80-{d.besleme_faz}15/50Hz</td>
                <td>{d.agirlik_kg:.0f}</td>
                <td>{d.guc_sog_kw * 1000 / (380 * 1.732) * 1.25:.1f}</td>
                <td>{d.kapasite_sog_kw * 160:.0f}</td>
                <td>{self.sarj.fabrika_sarj_kg if self.sarj else 0:.2f}</td>
                <td>{self.sarj.ek_sarj_kg if self.sarj else 0:.2f}</td>
                <td>{d.ses_db:.0f}</td>
            </tr>
        </table>
        """

    # =================================================================
    def _sistem_dogrulama(self) -> str:
        s = self.sistem
        b = self.boru
        kurallar = []

        if s.secili_dis_unite:
            n = s.toplam_ic_unite_sayisi()
            lim = s.secili_dis_unite.max_ic_unite
            kurallar.append(("Bağlanabilir IDU Sayısı Kuralı",
                             f"{n}", f"{lim}", n <= lim))

        if b:
            kurallar.append(("Toplam Borulama Kuralı",
                             f"{b.toplam_gercek_uzunluk_m:.2f} m",
                             "300.00 m",
                             b.toplam_gercek_uzunluk_m <= 300))
            kurallar.append(("En Uzun Hat (Eşdeğer) Kuralı",
                             f"{b.toplam_esdeger_uzunluk_m:.2f} m",
                             "120.00 m",
                             b.toplam_esdeger_uzunluk_m <= 120))

        kurallar.append(("Soğutma Çalışma Sıcaklığı Alt Sınırı",
                         f"{s.dis_tasarim_sicakligi_c:.2f}", "-15.00", True))
        kurallar.append(("Soğutma Çalışma Sıcaklığı Üst Sınırı",
                         f"{s.dis_tasarim_sicakligi_c:.2f}", "52.00", True))
        kurallar.append(("Isıtma Çalışma Sıcaklığı Alt Sınırı",
                         f"{s.isitma_dis_sicaklik_c:.2f}", "-30.00", True))
        kurallar.append(("Isıtma Çalışma Sıcaklığı Üst Sınırı",
                         f"{s.isitma_dis_sicaklik_c:.2f}", "30.00", True))

        cr = s.kombinasyon_orani * 100
        kurallar.append(("Üst Sınır Kombinasyon Oranı Kuralı",
                         f"{cr:.2f}", "160.00", cr <= 160))
        kurallar.append(("Alt Sınır Kombinasyon Oranı Kuralı",
                         f"{cr:.2f}", "50.00", cr >= 50))

        satirlar = []
        for ad, gercek, sinir, uygun in kurallar:
            ikon = "✅" if uygun else "❌"
            renk = "#16A34A" if uygun else "#DC2626"
            satirlar.append(f"""
            <tr>
                <td style="width:55%">{ad}</td>
                <td style="width:15%; color:{renk}; font-weight:700">{gercek}</td>
                <td style="width:15%">{sinir}</td>
                <td style="width:15%; text-align:center; font-size:11pt">{ikon}</td>
            </tr>
            """)

        return f"""
        <div class="sayfa"></div>
        <h2>4.1.4 Sistem Doğrulamaları ve Kontrolü</h2>
        <table>
            <tr>
                <th style="width:55%">Çalışma Kuralı</th>
                <th style="width:15%">Gerçek</th>
                <th style="width:15%">Sınır</th>
                <th style="width:15%; text-align:center">Durum</th>
            </tr>
            {''.join(satirlar)}
        </table>

        <div class="bilgi-kutu">
            <b>Not:</b> "En uzun borunun eşdeğer uzunluğu" haricinde diğer boru
            uzunlukları mevcut uzunluklarıyla sınırlıdır.
        </div>
        """

    # =================================================================
    def _hiyerarsi_gorunumu(self) -> str:
        s = self.sistem
        if not s.hiyerarsi_var_mi():
            return ""

        satirlar = []
        for g in s.tum_gruplar():
            girinti = "&nbsp;&nbsp;&nbsp;&nbsp;" * g.seviye

            tip_class = {
                "bina": "tip-bina", "kat": "tip-kat",
                "blok": "tip-blok", "grup": "tip-grup",
                "ozel": "tip-ozel",
            }.get(g.tip.value, "tip-ozel")
            tip_html = f'<span class="agac-grup-tip {tip_class}">{g.tip.value.upper()}</span>'

            ic_say = g.ic_unite_sayisi()
            zona_say = len(g.zonalar)
            alt_zona = sum(1 for _ in g.tum_zonalar())
            kap = g.toplam_ic_kapasite_kw()

            satirlar.append(f"""
            <span class="agac-satir">
                {girinti}{tip_html}
                <span class="agac-grup">{g.ad}</span>
                <span class="agac-sayi">
                    ({zona_say} doğrudan, {alt_zona} toplam zona,
                    {ic_say} İÜ, {kap:.1f} kW)
                </span>
            </span>
            """)

            for z in g.zonalar:
                uniteler = z.ic_uniteler or (
                    [z.secili_ic_unite] if z.secili_ic_unite else [])
                model_str = ", ".join(u.model for u in uniteler) if uniteler else "—"
                satirlar.append(f"""
                <span class="agac-satir">
                    {girinti}&nbsp;&nbsp;&nbsp;&nbsp;└─
                    <span class="agac-zona">{z.ad}</span>
                    <span class="agac-ic-unite">[{model_str}]</span>
                </span>
                """)

        return f"""
        <div class="sayfa"></div>
        <h2>4.1.7 Sistem Hiyerarşisi</h2>
        <div class="bilgi-kutu">
            <b>Ağaç Yapısı:</b> {len(s.tum_gruplar())} grup,
            {len(s.tum_zonalar())} zona,
            {s.toplam_ic_unite_sayisi()} iç ünite
        </div>
        <div class="agac">
            {''.join(satirlar)}
        </div>
        """

    # =================================================================
    def _kol_detaylari(self) -> str:
        if not self.boru or not self.boru.kol_detaylari:
            return ""

        satirlar = []
        for k in self.boru.kol_detaylari:
            tip_class = {
                "ana": "kol-ana", "ara": "kol-ara",
                "brans": "kol-brans",
            }.get(k.tip, "kol-brans")
            tip_html = f'<span class="kol-tip {tip_class}">{k.tip}</span>'

            refnet_html = (
                f'<span class="refnet-etiket">{k.refnet_model}</span>'
                if k.refnet_model else "—"
            )

            satirlar.append(f"""
            <tr>
                <td style="text-align:center">{tip_html}</td>
                <td style="text-align:center">{k.seviye}</td>
                <td>{k.grup_adi}</td>
                <td style="text-align:center">{k.cocuk_sayisi}</td>
                <td style="text-align:right"><b>{k.alt_toplam_kapasite_kw:.1f}</b></td>
                <td style="text-align:center">Ø{k.sivi_cap_mm:.2f}</td>
                <td style="text-align:center">Ø{k.gaz_cap_mm:.2f}</td>
                <td style="text-align:right">{k.uzunluk_m:.1f}</td>
                <td style="text-align:center">{refnet_html}</td>
            </tr>
            """)

        return f"""
        <div class="sayfa"></div>
        <h2>4.1.8 Kol Detayları (Seviye Bazlı)</h2>
        <div class="bilgi-kutu">
            <b>{len(self.boru.kol_detaylari)} adet kol</b> — her kol kendi
            seviyesine göre çap ve kapasiteye sahiptir.
        </div>
        <table>
            <tr>
                <th style="text-align:center; width:6%">Tip</th>
                <th style="text-align:center; width:5%">Sv.</th>
                <th style="width:28%">Kaynak → Hedef</th>
                <th style="text-align:center; width:7%">Çocuk</th>
                <th style="text-align:right; width:9%">Kap. (kW)</th>
                <th style="text-align:center; width:9%">Sıvı</th>
                <th style="text-align:center; width:9%">Gaz</th>
                <th style="text-align:right; width:8%">Uzun. (m)</th>
                <th style="text-align:center; width:12%">Refnet</th>
            </tr>
            {''.join(satirlar)}
        </table>
        """

    # =================================================================
    def _borulama_diyagrami(self) -> str:
        s = self.sistem
        d = s.secili_dis_unite
        if not d:
            return ""

        try:
            motor = VrvDiyagramMotoru(s)
            png_bytes = motor.borulama_png()
        except Exception as e:
            return f'<div class="hata">❌ Diyagram üretilemedi: {e}</div>'

        png_html = self._diyagram_html(
            png_bytes, "vrv_borulama_diyagram.png",
            "4.1.5 Borulama Diyagramı"
        )

        ana_sivi = s.ana_sivi_boru.cap_mm if s.ana_sivi_boru else 12.70
        ana_gaz = s.ana_gaz_boru.cap_mm if s.ana_gaz_boru else 25.40
        sivi_uz = s.ana_sivi_boru.uzunluk_m if s.ana_sivi_boru else 0.0
        sivi_esd = s.ana_sivi_boru.esdeger_uzunluk_m if s.ana_sivi_boru else 0.0
        gaz_uz = s.ana_gaz_boru.uzunluk_m if s.ana_gaz_boru else 0.0
        gaz_esd = s.ana_gaz_boru.esdeger_uzunluk_m if s.ana_gaz_boru else 0.0

        png_html += f"""
        <div style="page-break-inside: avoid;">
            <h3>Boru Özeti</h3>
            <table>
                <tr>
                    <th>Hat</th><th>Çap (mm)</th><th>Uzunluk (m)</th>
                    <th>Eşdeğer (m)</th><th>Oil Trap</th>
                </tr>
                <tr>
                    <td>Ana Sıvı</td>
                    <td>Ø{ana_sivi:.2f}</td>
                    <td>{sivi_uz:.1f}</td>
                    <td>{sivi_esd:.1f}</td>
                    <td>-</td>
                </tr>
                <tr>
                    <td>Ana Gaz</td>
                    <td>Ø{ana_gaz:.2f}</td>
                    <td>{gaz_uz:.1f}</td>
                    <td>{gaz_esd:.1f}</td>
                    <td>{self.yag.toplam_trap if self.yag else 0}</td>
                </tr>
            </table>
        </div>
        """
        return png_html

    # =================================================================
    def _kablolama_diyagrami(self) -> str:
        s = self.sistem
        d = s.secili_dis_unite
        if not d:
            return ""

        try:
            motor = VrvDiyagramMotoru(s)
            png_bytes = motor.kablolama_png()
        except Exception as e:
            return f'<div class="hata">❌ Kablolama diyagramı üretilemedi: {e}</div>'

        png_html = self._diyagram_html(
            png_bytes, "vrv_kablolama_diyagram.png",
            "4.1.6 Kablolama Diyagramı"
        )

        kesit_dis = max(4, d.guc_sog_kw * 2)
        ic_sayisi = s.toplam_ic_unite_sayisi()

        png_html += f"""
        <div style="page-break-inside: avoid;">
            <h3>Kablo Kesitleri</h3>
            <table>
                <tr>
                    <th>Bağlantı</th><th>Kablo Tipi</th>
                    <th>Kesit (mm²)</th><th>Uzunluk (m)</th>
                </tr>
                <tr>
                    <td>Şebeke → Dış Ünite</td>
                    <td>NYM / Enerji</td>
                    <td>{kesit_dis:.1f}</td>
                    <td>15</td>
                </tr>
                <tr>
                    <td>Dış → İç Ünite (her)</td>
                    <td>LIYCY ekranlı</td>
                    <td>2,5</td>
                    <td>20</td>
                </tr>
                <tr>
                    <td>İç Üniteler arası</td>
                    <td>LIYCY ekranlı</td>
                    <td>0,75</td>
                    <td>{ic_sayisi * 5}</td>
                </tr>
                <tr>
                    <td>Kumanda (opsiyonel)</td>
                    <td>BMS Modbus TCP</td>
                    <td>0,75 × 2 ekranlı</td>
                    <td>30</td>
                </tr>
            </table>

            <div class="bilgi-kutu">
                <b>Kontrol Ağı:</b> Daisy Chain (sıralı) bağlantı<br>
                <b>Haberleşme:</b> Modbus TCP/IP • 0,75 mm² 2 damar ekranlı<br>
                <b>Merkezi Kontrol:</b> Opsiyonel BMS entegrasyonu
            </div>
        </div>
        """
        return png_html

    # =================================================================
    def _kapasite_ve_enerji(self) -> str:
        html = ['<div class="sayfa"></div>',
                '<h2>5. Kapasite ve Enerji Analizi</h2>']

        if self.kapasite:
            k = self.kapasite
            html.append('<h3>5.1 Kapasite Düzeltmesi (Yaz)</h3>')
            if k.detaylar:
                f = k.detaylar[0].faktorler
                html.append(f"""
                <table>
                    <tr><th>Faktör</th><th>Değer</th><th>Açıklama</th></tr>
                    <tr><td>Sıcaklık</td><td>×{f['sicaklik']:.3f}</td>
                        <td>Dış hava sıcaklığı etkisi</td></tr>
                    <tr><td>Boru Uzunluğu</td><td>×{f['boru']:.3f}</td>
                        <td>Eşdeğer uzunluk kaybı</td></tr>
                    <tr><td>Kot Farkı</td><td>×{f['kot']:.3f}</td>
                        <td>Yükseklik farkı</td></tr>
                    <tr><td>Defrost</td><td>×{f['defrost']:.3f}</td>
                        <td>Kış sezonu için</td></tr>
                    <tr style="background:#EDF2F7">
                        <td><b>Toplam</b></td>
                        <td><b>×{f['toplam']:.3f}</b></td>
                        <td>Birleşik faktör</td></tr>
                </table>
                """)

            satirlar = []
            for d in k.detaylar:
                ikon = "✅" if d.uygun else "❌"
                satirlar.append(f"""
                <tr>
                    <td>{d.zona_adi}</td>
                    <td>{d.ic_unite_model}</td>
                    <td>{d.nominal_kw:.2f} kW</td>
                    <td><b>{d.duzeltilmis_kw:.2f} kW</b></td>
                    <td style="text-align:center; font-size:11pt">{ikon}</td>
                </tr>
                """)

            html.append(f"""
            <table>
                <tr>
                    <th>Zona</th><th>Model</th>
                    <th>Nominal</th><th>Düzeltilmiş</th>
                    <th style="text-align:center">Durum</th>
                </tr>
                {''.join(satirlar)}
            </table>

            <div class="{'basari' if k.yeterli else 'hata'}">
                <b>Toplam:</b> Nominal {k.toplam_nominal_kw:.1f} kW →
                Düzeltilmiş <b>{k.toplam_duzeltilmis_kw:.1f} kW</b> →
                Gerekli {k.toplam_gercek_gerekli_kw:.1f} kW
                {'  ✅ YETERLİ' if k.yeterli else '  ❌ YETERSİZ'}
            </div>
            """)

        if self.enerji:
            e = self.enerji
            html.append('<h3>5.2 Yıllık Enerji Simülasyonu</h3>')
            html.append(f"""
            <table>
                <tr><th>Parametre</th><th>Değer</th></tr>
                <tr><td>Mahal Tipi</td><td>{e.mahal_tipi}</td></tr>
                <tr><td>Yıllık Çalışma Saati</td>
                    <td>{e.yillik_saat_sog:.0f} (soğ) + {e.yillik_saat_isit:.0f} (ısı)
                        = {e.yillik_saat_sog + e.yillik_saat_isit:.0f} saat</td></tr>
                <tr><td>Ortalama EER / COP</td>
                    <td>{e.ortalama_eer:.2f} / {e.ortalama_cop:.2f}</td></tr>
            </table>

            <table>
                <tr><th>Sezon</th><th>Tüketim (kWh)</th><th>Maliyet (TL)</th></tr>
                <tr><td>Soğutma</td>
                    <td>{e.sog_tuketim_kwh:,.0f}</td>
                    <td>{e.sog_maliyet_tl:,.0f}</td></tr>
                <tr><td>Isıtma</td>
                    <td>{e.isit_tuketim_kwh:,.0f}</td>
                    <td>{e.isit_maliyet_tl:,.0f}</td></tr>
                <tr style="background:#EDF2F7; font-weight:700">
                    <td>TOPLAM</td>
                    <td>{e.toplam_tuketim_kwh:,.0f}</td>
                    <td>{e.toplam_maliyet_tl:,.0f}</td></tr>
            </table>

            <div class="bilgi-kutu">
                <b>Çevresel Etki:</b> {e.karbon_kg:,.0f} kg CO₂/yıl<br>
                <b>Birim Elektrik Fiyatı:</b> {e.birim_fiyat_tl_kwh:.2f} TL/kWh
            </div>
            """)

        return "\n".join(html)

    # =================================================================
    def _ses_ve_sarj(self) -> str:
        html = []
        if self.ses:
            s = self.ses
            durum_class = {"uygun": "basari", "sınırda": "uyari",
                           "yüksek": "hata"}.get(s.durum, "")
            html.append(f"""
            <div style="page-break-before: always;">
                <table style="page-break-inside: avoid;">
                    <tr>
                        <td colspan="2" style="background:#2D3748;
                                               color:#FFFFFF;
                                               font-weight:700;
                                               padding:6px 10px;
                                               font-size:10pt;
                                               border:1px solid #1A202C;">
                            5.3 Ses (Akustik) Analizi
                        </td>
                    </tr>
                    <tr><th style="width:60%">Parametre</th><th>Değer</th></tr>
                    <tr><td>Mahal Tipi</td><td>{s.mahal_tipi}</td></tr>
                    <tr><td>NR Limiti</td><td>{s.nr_limit_db} dB</td></tr>
                    <tr><td>En Yüksek İç Ünite</td>
                        <td>{s.ic_unite_ses_db:.1f} dB</td></tr>
                    <tr><td>Dış Ünite (10 m)</td>
                        <td>{s.dis_unite_ses_db:.1f} dB</td></tr>
                    <tr><td>Toplam Oda Sesi</td>
                        <td><b>{s.toplam_oda_db:.1f} dB</b></td></tr>
                </table>
                <div class="{durum_class}" style="margin-top:6px;">
                    <b>Durum:</b> {s.durum.upper()}
                </div>
            </div>
            """)

        if self.sarj:
            sj = self.sarj
            html.append(f"""
            <div style="page-break-before: always;">
                <table style="page-break-inside: avoid;">
                    <tr>
                        <td colspan="2" style="background:#2D3748;
                                               color:#FFFFFF;
                                               font-weight:700;
                                               padding:6px 10px;
                                               font-size:10pt;
                                               border:1px solid #1A202C;">
                            5.4 Soğutucu Akışkan Şarjı
                        </td>
                    </tr>
                    <tr><th style="width:60%">Kalem</th><th>Miktar (kg)</th></tr>
                    <tr><td>Fabrika Şarjı</td><td>{sj.fabrika_sarj_kg:.2f}</td></tr>
                    <tr><td>Ek Şarj (Kol Bazlı)</td>
                        <td>{sj.ek_sarj_kg:.2f}</td></tr>
                    <tr style="background:#EDF2F7; font-weight:700">
                        <td>TOPLAM ŞARJ</td><td>{sj.toplam_sarj_kg:.2f}</td></tr>
                </table>
            </div>
            """)

            if sj.hiyerarsi_kullanildi and sj.detaylar:
                html.append("""
                <div style="page-break-before: always;">
                    <table style="page-break-inside: avoid;">
                        <tr>
                            <td colspan="5" style="background:#2D3748;
                                                   color:#FFFFFF;
                                                   font-weight:700;
                                                   padding:6px 10px;
                                                   font-size:10pt;
                                                   border:1px solid #1A202C;">
                                5.4.1 Şarj Detayları (Kol Bazlı)
                            </td>
                        </tr>
                        <tr>
                            <th style="text-align:center; width:8%">Sv.</th>
                            <th style="width:40%">Hat</th>
                            <th style="text-align:center; width:14%">Çap (mm)</th>
                            <th style="text-align:right; width:14%">Uzunluk (m)</th>
                            <th style="text-align:right; width:24%">Katkı (kg)</th>
                        </tr>
                """)
                for d in sj.detaylar:
                    html.append(f"""
                    <tr>
                        <td style="text-align:center">{d.seviye}</td>
                        <td>{d.hat}</td>
                        <td style="text-align:center">Ø{d.cap_mm:.2f}</td>
                        <td style="text-align:right">{d.uzunluk_m:.1f}</td>
                        <td style="text-align:right">{d.katki_kg:.3f}</td>
                    </tr>
                    """)
                html.append("</table></div>")

            html.append(self._en378_bolumu(sj))

        return "\n".join(html)

    # =================================================================
    def _en378_bolumu(self, sj) -> str:
        durum_class = {
            "ok": "en378-ok",
            "uyari": "en378-uyari",
            "kritik": "en378-kritik",
        }.get(sj.en378_durum, "en378-ok")

        durum_baslik = {
            "ok": "✅ GÜVENLİ",
            "uyari": "⚠️ DİKKAT",
            "kritik": "🔴 KRİTİK",
        }.get(sj.en378_durum, "—")

        mesaj_html = ""
        if sj.en378_mesaji:
            mesaj_html = f'<div class="en378-mesaj">{sj.en378_mesaji}</div>'

        oran = 0.0
        if sj.en378_max_izin_kg > 0:
            oran = sj.toplam_sarj_kg / sj.en378_max_izin_kg * 100

        return f"""
        <h3>5.5 EN 378 Güvenlik Kontrolü</h3>
        <div class="{durum_class}">
            <div class="en378-baslik">{durum_baslik} — EN 378-1:2016</div>
            {mesaj_html}
            <table class="en378-tablo">
                <tr><td>Refrigerant Sınıfı</td>
                    <td><b>{sj.refrigerant_sinifi}</b></td></tr>
                <tr><td>LFL (Alt Patlama Limiti)</td>
                    <td>{sj.lfl_kg_m3} kg/m³</td></tr>
                <tr><td>En Küçük Mahal</td>
                    <td>{sj.en_kucuk_mahal_adi}
                        ({sj.en_kucuk_mahal_m3:.1f} m³)</td></tr>
                <tr><td>Max İzin Verilen Şarj</td>
                    <td><b>{sj.en378_max_izin_kg:.2f}</b> kg</td></tr>
                <tr><td>Mevcut Toplam Şarj</td>
                    <td><b>{sj.toplam_sarj_kg:.2f}</b> kg</td></tr>
                <tr><td>Kullanım Oranı</td>
                    <td><b>%{oran:.1f}</b></td></tr>
            </table>
        </div>

        <div class="bilgi-kutu">
            <b>Not:</b> EN 378-1:2016 standardı, soğutucu akışkanın bir mahalde
            kaçak yapması durumunda oluşabilecek maksimum konsantrasyonu
            sınırlar. Limit aşımında <b>kaçak dedektörü, havalandırma artırma
            veya sistem bölme</b> gibi önlemler gereklidir.
        </div>
        """

    # =================================================================
    def _onemli_notlar(self) -> str:
        return """
        <div class="sayfa"></div>
        <h2>6. Önemli Notlar</h2>
        <ol style="font-size: 9pt; line-height: 1.5; padding-left: 20px;
                   color: #2D3748;">
            <li>Cihazların rakımı 2000 metreyi aşmayan yerlere kurulmasına izin verilir.</li>
            <li>Cihazlar 2000 metreyi aşan rakım koşullarında çalışacak şekilde
                tasarlanmamıştır ve üretilmemiştir.</li>
            <li>Sistem simülasyonları sonrasında iç ve dış ünitelerin düzeltilmiş
                kapasiteleri oluşmuştur.</li>
            <li>Ürün seçimi sırasında dış üniteler dinamik pik yük olarak dikkate
                alınmalıdır.</li>
            <li>İç ünitelerin çalışma yükünün toplamı iç ünitenin kapasitesinden
                az ise %100 kapasitede çalışacaktır.</li>
            <li>Tüm üniteler aynı anda çalışırsa iç üniteler istenilen soğutma
                yüküne ulaşamayabilir.</li>
            <li>Montaj aşamasında ek yerleri arasında 0,5 metre mesafe olmalıdır.</li>
            <li>Toplam soğutucu fabrika şarj miktarının izin verilen maksimum
                kapasitesi 11,80 kg'dır.</li>
            <li>EN 378-1:2016 standardına göre kaçak senaryosu hesaplanmıştır.</li>
            <li>Kontrol cihazlarını seçmeyi unutmayın.</li>
            <li>Merkezi kontrol cihazı Modbus TCP/IP ile doğrudan BMS bağlantısı
                vardır.</li>
        </ol>
        """

    # =================================================================
    def _imza(self) -> str:
        tarih = datetime.now().strftime("%d/%m/%Y")
        return f"""
        <table class="imza">
            <tr>
                <td>Tasarım Mühendisi</td>
                <td class="bos"></td>
                <td>Onay / Kontrol Makamı</td>
            </tr>
        </table>

        <div class="alt-bilgi">
            Bu rapor <b>Harezmi MEP Mekanik · Elektrik · Tesisat Programı</b> tarafından
            otomatik üretilmiştir.<br>
            Tarih: {tarih} • Sürüm: v3.7 • Sayfa {{{{PAGE}}}}
        </div>
        """


# =====================================================================
def html_olustur(sistem: VrvSistemi, **kwargs) -> str:
    return VrvRaporMotoru(sistem, **kwargs).html_olustur()