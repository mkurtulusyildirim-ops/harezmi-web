"""
TS 2164 Isı Kaybı Hesap Modülü
"""
class TS2164:
    def __init__(self, ic_sicaklik=22.0, dis_sicaklik=-3.0):
        self.ic_sicaklik = ic_sicaklik
        self.dis_sicaklik = dis_sicaklik
        self.delta_t = ic_sicaklik - dis_sicaklik

    def iletim_kaybi(self, u_deger, alan, sicaklik_farki=None):
        if sicaklik_farki is None:
            sicaklik_farki = self.delta_t
        return u_deger * alan * sicaklik_farki

    def havalandirma_kaybi(self, hacim, hava_degisim=0.5):
        return 0.33 * hacim * hava_degisim * self.delta_t

    def toplam_kayip(self, yapi_elemanlari, hacim, hava_degisim=0.5):
        toplam = sum(self.iletim_kaybi(u, A, dt) for u, A, dt in yapi_elemanlari)
        toplam += self.havalandirma_kaybi(hacim, hava_degisim)
        return toplam

    @staticmethod
    def watt_to_kcalh(watt):
        return watt * 0.86