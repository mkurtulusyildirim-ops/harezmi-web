# models/mahal.py
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

@dataclass
class MahalMetadata:
    kat_adi: str
    kot: str
    ti: float
    isletme_metni: str
    # YENİ: Isıtılmayan hacim bilgisi
    isitilmayan_hacim: bool = False
    hacim_sicaklik_farki: float = 5.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kat_adi": self.kat_adi,
            "kot": self.kot,
            "ti": self.ti,
            "isletme_metni": self.isletme_metni,
            "isitilmayan_hacim": self.isitilmayan_hacim,
            "hacim_sicaklik_farki": self.hacim_sicaklik_farki
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MahalMetadata":
        return cls(
            kat_adi=data.get("kat_adi", ""),
            kot=data.get("kot", ""),
            ti=data.get("ti", 20.0),
            isletme_metni=data.get("isletme_metni", ""),
            isitilmayan_hacim=data.get("isitilmayan_hacim", False),
            hacim_sicaklik_farki=data.get("hacim_sicaklik_farki", 5.0)
        )


@dataclass
class YapiElemaniGirdi:
    kod: str
    yon: str
    l: float
    h: float
    adet: int
    bosluk: float = 0.0
    fuga: float = 0.0
    ze: float = 1.0
    u: float = 0.0
    dt_manuel: Optional[float] = None
    alan: float = 0.0
    # Pencere özellikleri
    cam: str = ""
    dograma: str = ""
    ic_golge: str = ""
    dis_golge: str = ""
    shgc: float = 0.0
    # ----- YENİ TS 2164 ALANLARI -----
    psi: float = 0.0           # W/mK
    chi: float = 0.0           # W/K
    psi_uzunluk: float = 0.0   # metre
    chi_adet: int = 0          # adet
    zemin_temasli: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "kod": self.kod,
            "yon": self.yon,
            "l": self.l,
            "h": self.h,
            "adet": self.adet,
            "bosluk": self.bosluk,
            "fuga": self.fuga,
            "ze": self.ze,
            "u": self.u,
            "dt_manuel": self.dt_manuel,
            "alan": self.alan,
            "cam": self.cam,
            "dograma": self.dograma,
            "ic_golge": self.ic_golge,
            "dis_golge": self.dis_golge,
            "shgc": self.shgc,
            "psi": self.psi,
            "chi": self.chi,
            "psi_uzunluk": self.psi_uzunluk,
            "chi_adet": self.chi_adet,
            "zemin_temasli": self.zemin_temasli
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "YapiElemaniGirdi":
        return cls(
            kod=data.get("kod", ""),
            yon=data.get("yon", ""),
            l=data.get("l", 0.0),
            h=data.get("h", 0.0),
            adet=data.get("adet", 1),
            bosluk=data.get("bosluk", 0.0),
            fuga=data.get("fuga", 0.0),
            ze=data.get("ze", 1.0),
            u=data.get("u", 0.0),
            dt_manuel=data.get("dt_manuel"),
            alan=data.get("alan", 0.0),
            cam=data.get("cam", ""),
            dograma=data.get("dograma", ""),
            ic_golge=data.get("ic_golge", ""),
            dis_golge=data.get("dis_golge", ""),
            shgc=data.get("shgc", 0.0),
            psi=data.get("psi", 0.0),
            chi=data.get("chi", 0.0),
            psi_uzunluk=data.get("psi_uzunluk", 0.0),
            chi_adet=data.get("chi_adet", 0),
            zemin_temasli=data.get("zemin_temasli", False)
        )


@dataclass
class HesaplananEleman:
    id: int
    kod: str
    yon: str
    l: float
    h: float
    fuga: float
    brut_alan: float
    adet: int
    bosluk: float
    net_alan: float
    u: float
    dt: float
    q_zamsiz: float
    zh: float
    zw: float
    zd: float
    z_toplam: float
    q_nihai: float
    ze: float = 1.0
    dt_manuel: Optional[float] = None
    # YENİ: hesap detayları
    kopru_ek: float = 0.0
    zemin_ek: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "kod": self.kod,
            "yon": self.yon,
            "l": self.l,
            "h": self.h,
            "fuga": self.fuga,
            "brut_alan": self.brut_alan,
            "adet": self.adet,
            "bosluk": self.bosluk,
            "net_alan": self.net_alan,
            "u": self.u,
            "dt": self.dt,
            "q_zamsiz": self.q_zamsiz,
            "zh": self.zh,
            "zw": self.zw,
            "zd": self.zd,
            "z_toplam": self.z_toplam,
            "q_nihai": self.q_nihai,
            "ze": self.ze,
            "dt_manuel": self.dt_manuel,
            "kopru_ek": self.kopru_ek,
            "zemin_ek": self.zemin_ek
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HesaplananEleman":
        return cls(
            id=data.get("id", 0),
            kod=data.get("kod", ""),
            yon=data.get("yon", ""),
            l=data.get("l", 0.0),
            h=data.get("h", 0.0),
            fuga=data.get("fuga", 0.0),
            brut_alan=data.get("brut_alan", 0.0),
            adet=data.get("adet", 1),
            bosluk=data.get("bosluk", 0.0),
            net_alan=data.get("net_alan", 0.0),
            u=data.get("u", 0.0),
            dt=data.get("dt", 0.0),
            q_zamsiz=data.get("q_zamsiz", 0.0),
            zh=data.get("zh", 0.0),
            zw=data.get("zw", 0.0),
            zd=data.get("zd", 0.0),
            z_toplam=data.get("z_toplam", 0.0),
            q_nihai=data.get("q_nihai", 0.0),
            ze=data.get("ze", 1.0),
            dt_manuel=data.get("dt_manuel"),
            kopru_ek=data.get("kopru_ek", 0.0),
            zemin_ek=data.get("zemin_ek", 0.0)
        )


@dataclass
class MahalHesapOzeti:
    zamsiz_toplam: float
    alan_toplam: float
    d_degeri: float
    sutun_adi: str
    zd_orani: float
    qs: float
    toplam_isi: float
    # YENİ: ek detaylar
    qe: float = 0.0
    q_komşu: float = 0.0
    kopru_toplam: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zamsiz_toplam": self.zamsiz_toplam,
            "alan_toplam": self.alan_toplam,
            "d_degeri": self.d_degeri,
            "sutun_adi": self.sutun_adi,
            "zd_orani": self.zd_orani,
            "qs": self.qs,
            "toplam_isi": self.toplam_isi,
            "qe": self.qe,
            "q_komşu": self.q_komşu,
            "kopru_toplam": self.kopru_toplam
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MahalHesapOzeti":
        return cls(
            zamsiz_toplam=data.get("zamsiz_toplam", 0.0),
            alan_toplam=data.get("alan_toplam", 0.0),
            d_degeri=data.get("d_degeri", 0.0),
            sutun_adi=data.get("sutun_adi", ""),
            zd_orani=data.get("zd_orani", 0.0),
            qs=data.get("qs", 0.0),
            toplam_isi=data.get("toplam_isi", 0.0),
            qe=data.get("qe", 0.0),
            q_komşu=data.get("q_komşu", 0.0),
            kopru_toplam=data.get("kopru_toplam", 0.0)
        )


@dataclass
class Mahal:
    metadata: MahalMetadata
    elemanlar: List[YapiElemaniGirdi] = field(default_factory=list)
    hesap_sonuclari: List[HesaplananEleman] = field(default_factory=list)
    hesap_ozeti: Optional[MahalHesapOzeti] = None
    alan: float = 0.0
    yukseklik: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metadata": self.metadata.to_dict(),
            "elemanlar": [el.to_dict() for el in self.elemanlar],
            "hesap_sonuclari": [hs.to_dict() for hs in self.hesap_sonuclari],
            "hesap_ozeti": self.hesap_ozeti.to_dict() if self.hesap_ozeti else None,
            "alan": self.alan,
            "yukseklik": self.yukseklik
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Mahal":
        metadata = MahalMetadata.from_dict(data.get("metadata", {}))
        elemanlar = [YapiElemaniGirdi.from_dict(el) for el in data.get("elemanlar", [])]
        hesap_sonuclari = [HesaplananEleman.from_dict(hs) for hs in data.get("hesap_sonuclari", [])]
        hesap_ozeti = MahalHesapOzeti.from_dict(data["hesap_ozeti"]) if data.get("hesap_ozeti") else None
        return cls(
            metadata=metadata,
            elemanlar=elemanlar,
            hesap_sonuclari=hesap_sonuclari,
            hesap_ozeti=hesap_ozeti,
            alan=data.get("alan", 0.0),
            yukseklik=data.get("yukseklik", 0.0)
        )