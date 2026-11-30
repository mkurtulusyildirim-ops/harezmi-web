# core/services/capraz_dogrulama.py
from utils.logger import logger
from core.services.disiplin_konfig import get_konfig


GUVENILIR_KAPALI_TIPLER = ("LWPOLYLINE", "POLYLINE", "CIRCLE")
GUVENILMEZ_TIPLER = ("3DFACE", "SOLID", "HATCH", "SPLINE", "MESH", "REGION")


class CaprazDogrulama:
    """
    DXF verisi ile PDF raporu ve YOLO tespitlerini karsilastirir.
    Disiplin konfigurasyonuna gore katman isimlerini dinamik okur.
    """

    def __init__(self, dxf_verisi: dict, yolo_tespitleri: list = None,
                 rapor_verisi: dict = None, disiplin: str = "havalandirma"):
        self.veri = dxf_verisi
        self.yolo = yolo_tespitleri or []
        self.rapor = rapor_verisi or {}
        self.disiplin = disiplin
        self.konfig = get_konfig(disiplin)
        self.uyarilar = []
        self.bilgi_notlari = []

    def _katman_tipler(self, katman: str) -> dict:
        return self.veri.get("katman_geometri", {}).get(katman, {})

    def _guvenilir_kapali_sayisi(self, tipler: dict) -> int:
        return sum(tipler.get(t, 0) for t in GUVENILIR_KAPALI_TIPLER)

    def _guvenilmez_sayisi(self, tipler: dict) -> int:
        return sum(tipler.get(t, 0) for t in GUVENILMEZ_TIPLER)

    def _metin_sayisi(self, katman: str) -> int:
        return sum(
            1 for m in self.veri.get("metinler", [])
            if m.get("katman") == katman
        )

    def _katman_denetle(self, katman: str, beklenen: str = "sembol"):
        tipler = self._katman_tipler(katman)
        toplam = tipler.get("toplam", 0)
        guvenilir = self._guvenilir_kapali_sayisi(tipler)
        guvenilmez = self._guvenilmez_sayisi(tipler)
        metin = self._metin_sayisi(katman)

        logger.info(
            f"[{self.disiplin}] {katman}: toplam={toplam}, "
            f"guvenilir={guvenilir}, guvenilmez={guvenilmez}, metin={metin}"
        )

        if toplam == 0:
            self.uyarilar.append(
                f"UYARI [{katman}]: Katman bos. Beklenen {beklenen} cizilmemis."
            )
            return

        if guvenilir == 0 and guvenilmez > 0:
            self.bilgi_notlari.append(
                f"BILGI [{katman}]: {guvenilmez} adet guvenilmez tip "
                f"({', '.join(GUVENILMEZ_TIPLER)}) tespit edildi. "
                f"Bu katman 3D export veya amator cizim iceriyor olabilir. "
                f"Sembol sayimi YOLO ile yapilmalidir."
            )
            if metin > 0:
                self.bilgi_notlari.append(
                    f"BILGI [{katman}]: {metin} metin etiketi var, "
                    f"ancak geometrik sembol sayisi dogrulanamiyor."
                )
            return

        if guvenilir > 0 and metin > 0 and guvenilir != metin:
            self.uyarilar.append(
                f"UYARI [{katman}]: {guvenilir} kapali sekil vs "
                f"{metin} metin. Sayi uyusmazligi."
            )
        elif guvenilir > 0 and metin == 0:
            self.bilgi_notlari.append(
                f"BILGI [{katman}]: {guvenilir} kapali sekil var ama "
                f"hic metin etiketi yok. Etiketleme eksik olabilir."
            )

    def _yanlis_katman_metin_kontrolu(self):
        sembol_kelime = self.konfig["sembol_kelime"].lower()
        hat_katmani = self.konfig["hat_katmani"].upper()

        for m in self.veri.get("metinler", []):
            katman = m.get("katman", "").upper()
            icerik = m.get("icerik", "").lower()
            if sembol_kelime in icerik and katman == hat_katmani:
                self.uyarilar.append(
                    f"UYARI [{katman}]: '{self.konfig['sembol_kelime']}' "
                    f"metni {katman} katmaninda bulundu "
                    f"('{m['icerik'][:50]}...'). "
                    f"Sembol yanlis katmana tasinmis olabilir."
                )

    def _pdf_karsilastirma(self):
        if self.rapor.get("durum") != "basarili":
            return

        pdf_anahtar = self.konfig["pdf_sembol_anahtari"]
        rapor_sayisi = self.rapor.get(pdf_anahtar, 0)

        sembol_kelime = self.konfig["sembol_kelime"].lower()
        dogru_katmanlar = {k.upper() for k in self.konfig["sembol_katmanlari"]}

        dxf_dogru_katman = sum(
            1 for m in self.veri.get("metinler", [])
            if m.get("katman", "").upper() in dogru_katmanlar
            and sembol_kelime in m.get("icerik", "").lower()
        )
        dxf_yanlis_katman = sum(
            1 for m in self.veri.get("metinler", [])
            if m.get("katman", "").upper() not in dogru_katmanlar
            and sembol_kelime in m.get("icerik", "").lower()
        )
        dxf_toplam = dxf_dogru_katman + dxf_yanlis_katman

        logger.info(
            f"[{self.disiplin}] PDF {pdf_anahtar}: {rapor_sayisi}, "
            f"DXF dogru: {dxf_dogru_katman}, "
            f"DXF yanlis: {dxf_yanlis_katman}, toplam: {dxf_toplam}"
        )

        if rapor_sayisi > 0 and dxf_toplam > 0:
            if rapor_sayisi != dxf_toplam:
                self.uyarilar.append(
                    f"UYARI: Rapor PDF'i {rapor_sayisi} "
                    f"{self.konfig['sembol_kelime']} diyor, cizim toplam "
                    f"{dxf_toplam} gosteriyor. Sayi uyumsuzlugu."
                )
            elif dxf_yanlis_katman > 0:
                self.uyarilar.append(
                    f"UYARI: Rapor {rapor_sayisi} "
                    f"{self.konfig['sembol_kelime']} diyor, cizimde "
                    f"{dxf_toplam} var ama {dxf_yanlis_katman} tanesi "
                    f"yanlis katmanda. Sayi tutuyor ama yerlesim hatali."
                )
            else:
                self.bilgi_notlari.append(
                    f"BILGI: Rapor PDF'i ile cizim sayisi uyumlu "
                    f"({rapor_sayisi} = {dxf_toplam})."
                )

    def denetle(self) -> dict:
        for katman in self.konfig["sembol_katmanlari"]:
            if self.veri.get("katman_geometri", {}).get(katman):
                self._katman_denetle(
                    katman,
                    beklenen=f"{self.konfig['ad']} sembolu"
                )

        self._katman_denetle(
            self.konfig["hat_katmani"],
            beklenen=f"{self.konfig['ad']} hat"
        )

        self._yanlis_katman_metin_kontrolu()
        self._pdf_karsilastirma()

        beklenen_katmanlar = (
            set(self.konfig["sembol_katmanlari"])
            | {self.konfig["hat_katmani"]}
        )
        mevcut = {k["ad"].upper() for k in self.veri.get("katmanlar", [])}
        eksik = {k.upper() for k in beklenen_katmanlar} - mevcut

        if self.konfig["hat_katmani"].upper() in eksik:
            self.uyarilar.append(
                f"UYARI: '{self.konfig['hat_katmani']}' katmani hic yok. "
                f"{self.konfig['ad']} cizimi eksik olabilir."
            )

        if self.yolo:
            logger.info(f"YOLO tespit sayisi: {len(self.yolo)}")
        else:
            logger.info("YOLO tespiti yok, sadece kural tabanli denetim.")

        return {
            "uyarilar": self.uyarilar,
            "bilgi_notlari": self.bilgi_notlari,
            "disiplin": self.disiplin,
            "disiplin_adi": self.konfig["ad"],
            "katman_geometri": self.veri.get("katman_geometri", {}),
            "ozet": {
                "metin_sayisi": len(self.veri.get("metinler", [])),
                "katman_sayisi": len(self.veri.get("katmanlar", [])),
                "yolo_tespit_sayisi": len(self.yolo),
            },
        }
