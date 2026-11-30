# Masaüstü uygulamasının arayüzden bağımsız hesaplarından aktarılmıştır.
from __future__ import annotations
import math, re, logging
from typing import *
logger = logging.getLogger(__name__)
from core.models.vrv import VrvSistemi, Zona, ZonGrubu, DugumTipi, IcUniteTipi, DisUniteTipi, Refrigerant, IcUnite, DisUnite, BoruHatti, Refnet
from core.engines.vrv_secim_motoru import VrvSecimMotoru, SecimSonucu
from core.engines.vrv_boru_motoru import VrvBoruMotoru, BoruSonucu
from core.engines.vrv_sarj_motoru import VrvSarjMotoru, SarjSonucu
from core.engines.vrv_kapasite_motoru import VrvKapasiteMotoru, KapasiteSonucu
from core.engines.vrv_enerji_motoru import VrvEnerjiMotoru, EnerjiSonucu
from core.engines.vrv_yag_motoru import VrvYagMotoru, YagSonucu
from core.engines.vrv_refnet_motoru import VrvRefnetMotoru, RefnetSonucu
from core.engines.vrv_ses_motoru import VrvSesMotoru, SesSonucu
from data.references.vrv_katalog import firmalar, ic_uniteler, dis_uniteler, refnetler

class VRFSistemleriFrame:

    def harici_vrf_hesapla(self, proje_adi: str='VRF Projesi', firma: str='Daikin', refrigerant: str='R410A', mahal_tipi: str='ofis', dis_sicaklik: float=35.0, diversite_orani: float=1.0, dis_ic_mesafe_m: float=45.0, ana_hat_m: float=30.0, kot_farki_m: float=12.0, dikey_hat_m: float=12.0, zonalar: Optional[List[Dict[str, Any]]]=None) -> Dict[str, Any]:
        """
        Headless Yapay Zeka Ajanları ve harici otomasyon motorları için doğrudan 
        programatik hesaplama ve sözlük (dict) çıktı API metodu.
        """
        try:
            zonalar = zonalar or [{'ad': 'Oda-1', 'alan_m2': 25.0, 'sogutma': 5.0, 'isitma': 6.0, 'ic_unite_adet': 1, 'tip': 'Kaset Tip (4 Yönlü)'}]
            tip_haritasi = {'Kaset Tip (4 Yönlü)': IcUniteTipi.KASET_4YON, 'Kaset Tip (2 Yönlü)': IcUniteTipi.KASET_2YON, 'Duvar Tipi': IcUniteTipi.DUVAR, 'Gizli Tavan (Düşük Statik)': IcUniteTipi.GIZLI_TAVAN_DUSUK, 'Gizli Tavan (Orta Statik)': IcUniteTipi.GIZLI_TAVAN_ORTA, 'Yer Tipi (Konsol)': IcUniteTipi.KONSOL, 'Tavan Tipi (Serbest Üfleme)': IcUniteTipi.TAVAN_SERBEST}
            try:
                ref_enum = Refrigerant(refrigerant)
            except ValueError:
                ref_enum = Refrigerant.R410A
            sistem = VrvSistemi(proje_adi=proje_adi, firma=firma, refrigerant=ref_enum, mahal_tipi=mahal_tipi.lower())
            for zd in zonalar:
                zona = Zona(ad=zd.get('ad', 'Oda'), alan_m2=zd.get('alan_m2', 20.0), sogutma_yuku_kw=zd.get('sogutma', 5.0), isitma_yuku_kw=zd.get('isitma', 6.0), ic_unite_tipi=tip_haritasi.get(zd.get('tip'), IcUniteTipi.KASET_4YON), yuk_kaynagi=zd.get('yuk_kaynagi', 'manuel'))
                zona.ic_unite_adet = zd.get('ic_unite_adet', 1)
                sistem.zona_ekle(zona)
            secim_motor = VrvSecimMotoru()
            secim = secim_motor.hesapla(sistem, diversite_orani=diversite_orani)
            if not sistem.secili_dis_unite:
                return {'basarili': False, 'hata': 'Uygun dış ünite seçilemedi.'}
            boru_motor = VrvBoruMotoru()
            boru = boru_motor.hesapla(sistem, dis_unite_ic_mesafe_m=dis_ic_mesafe_m, ana_hat_uzunluk_m=ana_hat_m, kot_farki_dis_ic_m=kot_farki_m, dikey_hat_m=dikey_hat_m)
            sarj_motor = VrvSarjMotoru()
            sarj = sarj_motor.hesapla(sistem)
            kap_motor = VrvKapasiteMotoru()
            kapasite = kap_motor.hesapla(sistem, sezon='yaz', esdeger_uzunluk_m=boru.toplam_esdeger_uzunluk_m, kot_farki_m=kot_farki_m)
            enerji_motor = VrvEnerjiMotoru()
            enerji = enerji_motor.hesapla(sistem, mahal_tipi=mahal_tipi.lower())
            ses_motor = VrvSesMotoru()
            ses = ses_motor.hesapla(sistem, mahal_tipi=mahal_tipi.lower(), dis_unite_mesafe_m=10.0)
            yag = VrvYagMotoru().hesapla(sistem, dikey_hat_m=dikey_hat_m, yatay_hat_m=ana_hat_m)
            refnet = VrvRefnetMotoru().hesapla(sistem)
            sistem.refnetler = [atama.refnet for atama in refnet.refnetler]
            from dataclasses import asdict
            return {'basarili': True, 'proje_adi': proje_adi, 'firma': firma, 'dis_unite_model': sistem.secili_dis_unite.model if sistem.secili_dis_unite else '-', 'dis_unite_kapasite_kw': secim.dis_unite_kapasite_kw, 'toplam_ic_kapasite_kw': secim.toplam_ic_kapasite_kw, 'kombinasyon_orani': secim.kombinasyon_orani, 'toplam_sarj_kg': sarj.toplam_sarj_kg, 'yillik_tuketim_kwh': enerji.toplam_tuketim_kwh, 'yillik_maliyet_tl': enerji.toplam_maliyet_tl, 'secim': asdict(secim), 'borulama': asdict(boru), 'sarj': asdict(sarj), 'kapasite': asdict(kapasite), 'enerji': asdict(enerji), 'ses': asdict(ses), 'yag_donusu': asdict(yag), 'refnet': asdict(refnet), 'sistem': sistem.to_dict()}
        except Exception as e:
            logger.error(f'Headless vrf hesap hatası: {e}', exc_info=True)
            return {'basarili': False, 'hata': str(e)}
