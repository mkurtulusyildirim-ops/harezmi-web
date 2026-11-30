import pandas as pd

class CityDatabase:
    def __init__(self):
        self.data = self._default_data()

    @staticmethod
    def _default_data():
        return {
            "ADANA": {"Kis_KT": 0.0, "Yaz_KT": 38.0, "Yaz_YT": 26.0, "Rakım": 20, "Enlem": 36.59, "Boylam": 35.18},
            "ADIYAMAN": {"Kis_KT": -9.0, "Yaz_KT": 38.0, "Yaz_YT": 22.0, "Rakım": 20, "Enlem": 36.59, "Boylam": 35.18},
            "AFYON": {"Kis_KT": -12.0, "Yaz_KT": 34.0, "Yaz_YT": 21.0, "Rakım": 1034, "Enlem": 38.45, "Boylam": 30.32},
            "AĞRI": {"Kis_KT": -24.0, "Yaz_KT": 34.0, "Yaz_YT": 25.0, "Rakım": 1585, "Enlem": 39.31, "Boylam": 43.08},
            "AKSARAY": {"Kis_KT": -15.0, "Yaz_KT": 34.0, "Yaz_YT": 20.0, "Rakım": 980, "Enlem": 38.23, "Boylam": 34.03},
            "AMASYA": {"Kis_KT": -12.0, "Yaz_KT": 31.0, "Yaz_YT": 21.0, "Rakım": 412, "Enlem": 40.39, "Boylam": 35.51},
            "ANKARA": {"Kis_KT": -12.0, "Yaz_KT": 35.0, "Yaz_YT": 21.0, "Rakım": 894, "Enlem": 39.57, "Boylam": 32.53},
            "ANTALYA": {"Kis_KT": 3.0, "Yaz_KT": 39.0, "Yaz_YT": 28.0, "Rakım": 42, "Enlem": 36.53, "Boylam": 30.42},
            "ARDAHAN": {"Kis_KT": -21.0, "Yaz_KT": 27.0, "Yaz_YT": 18.0, "Rakım": 1829, "Enlem": 41.08, "Boylam": 42.42},
            "ARTVİN": {"Kis_KT": -9.0, "Yaz_KT": 30.0, "Yaz_YT": 26.0, "Rakım": 597, "Enlem": 41.10, "Boylam": 41.49},
            "AYDIN": {"Kis_KT": -3.0, "Yaz_KT": 39.0, "Yaz_YT": 26.0, "Rakım": 57, "Enlem": 37.51, "Boylam": 27.50},
            "BALIKESİR": {"Kis_KT": -3.0, "Yaz_KT": 38.0, "Yaz_YT": 27.0, "Rakım": 148, "Enlem": 39.39, "Boylam": 27.52},
            "BANDIRMA": {"Kis_KT": -6.0, "Yaz_KT": 34.0, "Yaz_YT": 25.0, "Rakım": 39, "Enlem": 40.21, "Boylam": 27.58},
            "BARTIN": {"Kis_KT": -3.0, "Yaz_KT": 31.0, "Yaz_YT": 21.0, "Rakım": 30, "Enlem": 41.38, "Boylam": 32.21},
            "BATMAN": {"Kis_KT": -9.0, "Yaz_KT": 40.0, "Yaz_YT": 23.0, "Rakım": 540, "Enlem": 37.52, "Boylam": 41.10},
            "BAYBURT": {"Kis_KT": -15.0, "Yaz_KT": 33.0, "Yaz_YT": 23.0, "Rakım": 1550, "Enlem": 40.16, "Boylam": 40.15},
            "BİLECİK": {"Kis_KT": -9.0, "Yaz_KT": 34.0, "Yaz_YT": 23.0, "Rakım": 526, "Enlem": 40.09, "Boylam": 29.58},
            "BİNGÖL": {"Kis_KT": -18.0, "Yaz_KT": 33.0, "Yaz_YT": 21.0, "Rakım": 1177, "Enlem": 38.52, "Boylam": 40.30},
            "BİTLİS": {"Kis_KT": -15.0, "Yaz_KT": 34.0, "Yaz_YT": 22.0, "Rakım": 1559, "Enlem": 38.22, "Boylam": 42.06},
            "BOLU": {"Kis_KT": -15.0, "Yaz_KT": 34.0, "Yaz_YT": 24.0, "Rakım": 742, "Enlem": 40.44, "Boylam": 31.36},
            "BURDUR": {"Kis_KT": -9.0, "Yaz_KT": 36.0, "Yaz_YT": 21.0, "Rakım": 967, "Enlem": 37.40, "Boylam": 30.20},
            "BURSA": {"Kis_KT": -6.0, "Yaz_KT": 37.0, "Yaz_YT": 25.0, "Rakım": 100, "Enlem": 40.11, "Boylam": 29.04},
            "ÇANAKKALE": {"Kis_KT": -3.0, "Yaz_KT": 34.0, "Yaz_YT": 25.0, "Rakım": 3, "Enlem": 40.08, "Boylam": 26.24},
            "ÇANKIRI": {"Kis_KT": -15.0, "Yaz_KT": 34.0, "Yaz_YT": 26.0, "Rakım": 751, "Enlem": 40.36, "Boylam": 33.37},
            "ÇORUM": {"Kis_KT": -15.0, "Yaz_KT": 29.0, "Yaz_YT": 19.0, "Rakım": 798, "Enlem": 40.33, "Boylam": 34.58},
            "DENİZLİ": {"Kis_KT": -6.0, "Yaz_KT": 38.0, "Yaz_YT": 24.0, "Rakım": 428, "Enlem": 37.47, "Boylam": 29.05},
            "DİYARBAKIR": {"Kis_KT": -9.0, "Yaz_KT": 42.0, "Yaz_YT": 23.0, "Rakım": 660, "Enlem": 37.55, "Boylam": 40.12},
            "DÜZCE": {"Kis_KT": -9.0, "Yaz_KT": 32.0, "Yaz_YT": 23.0, "Rakım": 148, "Enlem": 39.51, "Boylam": 31.08},
            "EDİRNE": {"Kis_KT": -9.0, "Yaz_KT": 36.0, "Yaz_YT": 25.0, "Rakım": 48, "Enlem": 41.40, "Boylam": 26.34},
            "ELAZIĞ": {"Kis_KT": -12.0, "Yaz_KT": 38.0, "Yaz_YT": 21.0, "Rakım": 1105, "Enlem": 38.40, "Boylam": 39.13},
            "ERZİNCAN": {"Kis_KT": -18.0, "Yaz_KT": 36.0, "Yaz_YT": 22.0, "Rakım": 1215, "Enlem": 39.44, "Boylam": 39.30},
            "ERZURUM": {"Kis_KT": -21.0, "Yaz_KT": 31.0, "Yaz_YT": 23.0, "Rakım": 1869, "Enlem": 39.55, "Boylam": 41.16},
            "ESKİŞEHİR": {"Kis_KT": -12.0, "Yaz_KT": 34.0, "Yaz_YT": 24.0, "Rakım": 800, "Enlem": 39.46, "Boylam": 30.31},
            "GAZİANTEP": {"Kis_KT": -9.0, "Yaz_KT": 39.0, "Yaz_YT": 23.0, "Rakım": 855, "Enlem": 37.05, "Boylam": 37.22},
            "GİRESUN": {"Kis_KT": -3.0, "Yaz_KT": 29.0, "Yaz_YT": 25.0, "Rakım": 38, "Enlem": 40.55, "Boylam": 38.24},
            "GÜMÜŞHANE": {"Kis_KT": -12.0, "Yaz_KT": 33.0, "Yaz_YT": 23.0, "Rakım": 1219, "Enlem": 40.27, "Boylam": 39.27},
            "HAKKARİ": {"Kis_KT": -24.0, "Yaz_KT": 34.0, "Yaz_YT": 20.0, "Rakım": 1720, "Enlem": 37.34, "Boylam": 43.46},
            "HATAY (Antakya)": {"Kis_KT": 0.0, "Yaz_KT": 37.0, "Yaz_YT": 28.0, "Rakım": 100, "Enlem": 36.15, "Boylam": 36.07},
            "HATAY(İskenderun)": {"Kis_KT": 3.0, "Yaz_KT": 37.0, "Yaz_YT": 29.0, "Rakım": 3, "Enlem": 36.37, "Boylam": 36.07},
            "IĞDIR": {"Kis_KT": -18.0, "Yaz_KT": 36.0, "Yaz_YT": 25.0, "Rakım": 858, "Enlem": 39.56, "Boylam": 44.02},
            "ISPARTA": {"Kis_KT": -9.0, "Yaz_KT": 34.0, "Yaz_YT": 21.0, "Rakım": 997, "Enlem": 37.45, "Boylam": 30.33},
            "İÇEL(Tarsus)": {"Kis_KT": 0.0, "Yaz_KT": 36.0, "Yaz_YT": 28.0, "Rakım": 25, "Enlem": 36.55, "Boylam": 34.53},
            "İSTANBUL": {"Kis_KT": -3.0, "Yaz_KT": 33.0, "Yaz_YT": 24.0, "Rakım": 39, "Enlem": 40.58, "Boylam": 29.05},
            "İZMİR": {"Kis_KT": 0.0, "Yaz_KT": 37.0, "Yaz_YT": 25.0, "Rakım": 25, "Enlem": 38.24, "Boylam": 27.10},
            "KAHRAMANMARAŞ": {"Kis_KT": -9.0, "Yaz_KT": 36.0, "Yaz_YT": 22.0, "Rakım": 549, "Enlem": 37.36, "Boylam": 36.56},
            "KARABÜK": {"Kis_KT": -12.0, "Yaz_KT": 32.0, "Yaz_YT": 25.0, "Rakım": 274, "Enlem": 41.19, "Boylam": 32.62},
            "KARAMAN": {"Kis_KT": -12.0, "Yaz_KT": 34.0, "Yaz_YT": 21.0, "Rakım": 1026, "Enlem": 37.11, "Boylam": 33.14},
            "KARS": {"Kis_KT": -27.0, "Yaz_KT": 30.0, "Yaz_YT": 20.0, "Rakım": 1775, "Enlem": 40.36, "Boylam": 43.05},
            "KASTAMONU": {"Kis_KT": -12.0, "Yaz_KT": 34.0, "Yaz_YT": 22.0, "Rakım": 791, "Enlem": 41.22, "Boylam": 33.46},
            "KAYSERİ": {"Kis_KT": -15.0, "Yaz_KT": 36.0, "Yaz_YT": 23.0, "Rakım": 1068, "Enlem": 38.43, "Boylam": 35.29},
            "KIRIKKALE": {"Kis_KT": -12.0, "Yaz_KT": 35.0, "Yaz_YT": 21.0, "Rakım": 725, "Enlem": 39.50, "Boylam": 33.30},
            "KIRKLARELİ": {"Kis_KT": -9.0, "Yaz_KT": 35.0, "Yaz_YT": 25.0, "Rakım": 232, "Enlem": 41.44, "Boylam": 27.13},
            "KIRŞEHİR": {"Kis_KT": -12.0, "Yaz_KT": 35.0, "Yaz_YT": 21.0, "Rakım": 985, "Enlem": 39.08, "Boylam": 34.10},
            "KİLİS": {"Kis_KT": -6.0, "Yaz_KT": 39.0, "Yaz_YT": 23.0, "Rakım": 638, "Enlem": 36.44, "Boylam": 37.05},
            "KOCAELİ (İzmit)": {"Kis_KT": -3.0, "Yaz_KT": 36.0, "Yaz_YT": 25.0, "Rakım": 76, "Enlem": 40.46, "Boylam": 29.54},
            "KONYA": {"Kis_KT": -12.0, "Yaz_KT": 34.0, "Yaz_YT": 22.0, "Rakım": 1028, "Enlem": 37.52, "Boylam": 32.30},
            "KÜTAHYA": {"Kis_KT": -12.0, "Yaz_KT": 33.0, "Yaz_YT": 21.0, "Rakım": 969, "Enlem": 39.24, "Boylam": 29.58},
            "MALATYA": {"Kis_KT": -12.0, "Yaz_KT": 38.0, "Yaz_YT": 21.0, "Rakım": 998, "Enlem": 38.21, "Boylam": 38.18},
            "MANİSA": {"Kis_KT": -3.0, "Yaz_KT": 40.0, "Yaz_YT": 26.0, "Rakım": 71, "Enlem": 38.36, "Boylam": 27.26},
            "MARDİN": {"Kis_KT": -6.0, "Yaz_KT": 38.0, "Yaz_YT": 23.0, "Rakım": 1080, "Enlem": 37.18, "Boylam": 40.44},
            "MERSİN": {"Kis_KT": 3.0, "Yaz_KT": 35.0, "Yaz_YT": 29.0, "Rakım": 5, "Enlem": 36.49, "Boylam": 34.36},
            "MUĞLA": {"Kis_KT": -3.0, "Yaz_KT": 37.0, "Yaz_YT": 22.0, "Rakım": 646, "Enlem": 37.12, "Boylam": 28.21},
            "MUŞ": {"Kis_KT": -18.0, "Yaz_KT": 32.0, "Yaz_YT": 20.0, "Rakım": 1283, "Enlem": 38.44, "Boylam": 41.31},
            "NEVŞEHİR": {"Kis_KT": -15.0, "Yaz_KT": 28.0, "Yaz_YT": 17.0, "Rakım": 1260, "Enlem": 38.25, "Boylam": 34.40},
            "NİĞDE": {"Kis_KT": -15.0, "Yaz_KT": 34.0, "Yaz_YT": 20.0, "Rakım": 1208, "Enlem": 37.59, "Boylam": 34.40},
            "ORDU": {"Kis_KT": -3.0, "Yaz_KT": 30.0, "Yaz_YT": 22.0, "Rakım": 4, "Enlem": 40.59, "Boylam": 37.52},
            "OSMANİYE": {"Kis_KT": -3.0, "Yaz_KT": 37.0, "Yaz_YT": 26.0, "Rakım": 121, "Enlem": 37.51, "Boylam": 35.93},
            "RİZE": {"Kis_KT": -3.0, "Yaz_KT": 30.0, "Yaz_YT": 26.0, "Rakım": 4, "Enlem": 41.02, "Boylam": 40.30},
            "SAKARYA (Adapazarı)": {"Kis_KT": -3.0, "Yaz_KT": 35.0, "Yaz_YT": 25.0, "Rakım": 30, "Enlem": 40.47, "Boylam": 30.25},
            "SAMSUN": {"Kis_KT": -3.0, "Yaz_KT": 32.0, "Yaz_YT": 25.0, "Rakım": 44, "Enlem": 41.17, "Boylam": 36.20},
            "SİİRT": {"Kis_KT": -9.0, "Yaz_KT": 40.0, "Yaz_YT": 23.0, "Rakım": 875, "Enlem": 37.56, "Boylam": 41.56},
            "SİNOP": {"Kis_KT": -3.0, "Yaz_KT": 30.0, "Yaz_YT": 25.0, "Rakım": 32, "Enlem": 42.02, "Boylam": 35.10},
            "SİVAS": {"Kis_KT": -18.0, "Yaz_KT": 33.0, "Yaz_YT": 20.0, "Rakım": 1285, "Enlem": 39.49, "Boylam": 37.01},
            "ŞANLIURFA": {"Kis_KT": -6.0, "Yaz_KT": 43.0, "Yaz_YT": 24.0, "Rakım": 547, "Enlem": 37.08, "Boylam": 38.46},
            "ŞIRNAK": {"Kis_KT": -6.0, "Yaz_KT": 34.0, "Yaz_YT": 20.0, "Rakım": 1375, "Enlem": 37.31, "Boylam": 42.28},
            "TEKİRDAĞ": {"Kis_KT": -6.0, "Yaz_KT": 33.0, "Yaz_YT": 25.0, "Rakım": 4, "Enlem": 40.59, "Boylam": 27.29},
            "TOKAT": {"Kis_KT": -15.0, "Yaz_KT": 29.0, "Yaz_YT": 20.0, "Rakım": 608, "Enlem": 40.18, "Boylam": 36.54},
            "TRABZON": {"Kis_KT": -3.0, "Yaz_KT": 31.0, "Yaz_YT": 25.0, "Rakım": 30, "Enlem": 41.00, "Boylam": 39.43},
            "TUNCELİ": {"Kis_KT": -18.0, "Yaz_KT": 37.0, "Yaz_YT": 22.0, "Rakım": 979, "Enlem": 39.06, "Boylam": 39.32},
            "UŞAK": {"Kis_KT": -9.0, "Yaz_KT": 35.0, "Yaz_YT": 22.0, "Rakım": 919, "Enlem": 38.40, "Boylam": 29.29},
            "VAN": {"Kis_KT": -15.0, "Yaz_KT": 33.0, "Yaz_YT": 21.0, "Rakım": 1725, "Enlem": 38.28, "Boylam": 43.41},
            "YALOVA": {"Kis_KT": -3.0, "Yaz_KT": 33.0, "Yaz_YT": 24.0, "Rakım": 2, "Enlem": 40.39, "Boylam": 29.16},
            "YOZGAT": {"Kis_KT": -15.0, "Yaz_KT": 32.0, "Yaz_YT": 20.0, "Rakım": 1298, "Enlem": 39.50, "Boylam": 34.49},
            "ZONGULDAK": {"Kis_KT": -3.0, "Yaz_KT": 32.0, "Yaz_YT": 25.0, "Rakım": 136, "Enlem": 41.27, "Boylam": 31.48}
        }

    def load_from_excel(self, file):
        # İsteğe bağlı yükleme (arayüzde kaldırdık, ama kodda durabilir)
        try:
            if file.name.endswith('.csv'):
                df = pd.read_csv(file, encoding='utf-8')
            else:
                df = pd.read_excel(file)
            df.columns = [str(c).strip() for c in df.columns]
            col_map = self._map_columns(df.columns)
            new_data = {}
            sehir_col = col_map.get("Şehir", df.columns[0])
            for _, row in df.iterrows():
                sehir = str(row[sehir_col]).strip() if sehir_col in row.index else ""
                if not sehir or sehir.lower() in ['şehir', 'sehir', 'il', 'şehirler', 'sehirler', '']:
                    continue
                new_data[sehir] = {
                    "Kis_KT": self._safe_float(row, col_map.get("Kış KT"), -3.0),
                    "Yaz_KT": self._safe_float(row, col_map.get("Yaz KT"), 33.0),
                    "Yaz_YT": self._safe_float(row, col_map.get("Yaz YT"), 24.0),
                    "Rakım": self._safe_float(row, col_map.get("Rakım"), 0.0),
                    "Enlem": self._safe_float(row, col_map.get("Enlem"), 0.0),
                    "Boylam": self._safe_float(row, col_map.get("Boylam"), 0.0)
                }
            if new_data:
                self.data = new_data
                return len(new_data)
            return 0
        except Exception as e:
            raise e

    def _map_columns(self, columns):
        mapping = {}
        for col in columns:
            cl = col.lower().strip()
            if 'şehir' in cl or 'sehir' in cl:
                mapping['Şehir'] = col
            elif ('kış' in cl or 'kis' in cl) and ('kt' in cl or 'sicaklik' in cl or 'sıcaklık' in cl):
                mapping['Kış KT'] = col
            elif ('yaz' in cl) and ('kt' in cl) and 'yt' not in cl and 'yaş' not in cl:
                mapping['Yaz KT'] = col
            elif ('yaz' in cl) and ('yt' in cl or 'yaş' in cl):
                mapping['Yaz YT'] = col
            elif 'rakım' in cl or 'rakim' in cl:
                mapping['Rakım'] = col
            elif 'enlem' in cl:
                mapping['Enlem'] = col
            elif 'boylam' in cl:
                mapping['Boylam'] = col
        return mapping

    @staticmethod
    def _safe_float(row, col, default):
        if col is None or col not in row.index:
            return default
        try:
            val = str(row[col]).replace('°','').replace('m','').replace(',','.').strip()
            return float(val) if val else default
        except:
            return default

    def get_cities(self):
        return sorted(list(self.data.keys()))

    def get_city_data(self, city):
        return self.data.get(city, self._default_data()["İSTANBUL"])