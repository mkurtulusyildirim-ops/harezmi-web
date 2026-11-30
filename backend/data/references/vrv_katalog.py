# data/references/vrv_katalog.py
"""
VRV/VRF ürün kataloğu — Daikin, Mitsubishi Electric, Toshiba.

Not: Değerler yaklaşıktır, gerçek proje için üretici kataloğundan doğrulayın.
"""

from typing import Dict, List

# =====================================================================
#  İÇ ÜNİTELER
# =====================================================================
IC_UNITE_KATALOG: Dict[str, List[dict]] = {

    # ================================================================
    #  DAIKIN
    # ================================================================
    "Daikin": [
        # Kaset 4 Yönlü
        {"tip": "kaset_4yon", "model": "FXFQ25M", "kapasite_sog_kw": 2.8, "kapasite_isit_kw": 3.2, "debi_m3h": 600, "ses_nr_db": 28, "guc_w": 60, "agirlik_kg": 20, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "FXFQ32M", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 720, "ses_nr_db": 29, "guc_w": 70, "agirlik_kg": 22, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "FXFQ40M", "kapasite_sog_kw": 4.5, "kapasite_isit_kw": 5.0, "debi_m3h": 900, "ses_nr_db": 31, "guc_w": 85, "agirlik_kg": 24, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "FXFQ50M", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1080, "ses_nr_db": 33, "guc_w": 100, "agirlik_kg": 26, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "FXFQ63M", "kapasite_sog_kw": 7.1, "kapasite_isit_kw": 8.0, "debi_m3h": 1350, "ses_nr_db": 35, "guc_w": 120, "agirlik_kg": 28, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "kaset_4yon", "model": "FXFQ80M", "kapasite_sog_kw": 9.0, "kapasite_isit_kw": 10.0, "debi_m3h": 1680, "ses_nr_db": 37, "guc_w": 150, "agirlik_kg": 30, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "kaset_4yon", "model": "FXFQ100M", "kapasite_sog_kw": 11.2, "kapasite_isit_kw": 12.5, "debi_m3h": 2100, "ses_nr_db": 39, "guc_w": 180, "agirlik_kg": 33, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "kaset_4yon", "model": "FXFQ125M", "kapasite_sog_kw": 14.0, "kapasite_isit_kw": 16.0, "debi_m3h": 2520, "ses_nr_db": 41, "guc_w": 220, "agirlik_kg": 36, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},

        # Duvar tipi
        {"tip": "duvar", "model": "FTXQ20M", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 26, "guc_w": 45, "agirlik_kg": 10, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 9.52},
        {"tip": "duvar", "model": "FTXQ25M", "kapasite_sog_kw": 2.8, "kapasite_isit_kw": 3.2, "debi_m3h": 570, "ses_nr_db": 27, "guc_w": 55, "agirlik_kg": 10, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 9.52},
        {"tip": "duvar", "model": "FTXQ35M", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 660, "ses_nr_db": 29, "guc_w": 70, "agirlik_kg": 11, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 9.52},
        {"tip": "duvar", "model": "FTXQ50M", "kapasite_sog_kw": 5.0, "kapasite_isit_kw": 5.6, "debi_m3h": 900, "ses_nr_db": 33, "guc_w": 100, "agirlik_kg": 13, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "duvar", "model": "FTXQ60M", "kapasite_sog_kw": 6.0, "kapasite_isit_kw": 7.0, "debi_m3h": 1050, "ses_nr_db": 35, "guc_w": 120, "agirlik_kg": 14, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "duvar", "model": "FTXQ71M", "kapasite_sog_kw": 7.1, "kapasite_isit_kw": 8.0, "debi_m3h": 1200, "ses_nr_db": 37, "guc_w": 140, "agirlik_kg": 15, "max_boru_m": 25, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},

        # Gizli tavan (düşük statik)
        {"tip": "gizli_tavan_dusuk", "model": "FXDQ20M", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 28, "guc_w": 50, "agirlik_kg": 15, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_dusuk", "model": "FXDQ25M", "kapasite_sog_kw": 2.8, "kapasite_isit_kw": 3.2, "debi_m3h": 570, "ses_nr_db": 29, "guc_w": 60, "agirlik_kg": 17, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_dusuk", "model": "FXDQ32M", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 660, "ses_nr_db": 31, "guc_w": 75, "agirlik_kg": 19, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_dusuk", "model": "FXDQ40M", "kapasite_sog_kw": 4.5, "kapasite_isit_kw": 5.0, "debi_m3h": 810, "ses_nr_db": 33, "guc_w": 90, "agirlik_kg": 21, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_dusuk", "model": "FXDQ50M", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 960, "ses_nr_db": 35, "guc_w": 110, "agirlik_kg": 24, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_dusuk", "model": "FXDQ63M", "kapasite_sog_kw": 7.1, "kapasite_isit_kw": 8.0, "debi_m3h": 1200, "ses_nr_db": 37, "guc_w": 140, "agirlik_kg": 27, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},

        # Gizli tavan (orta statik)
        {"tip": "gizli_tavan_orta", "model": "FXMQ20M", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 30, "guc_w": 60, "agirlik_kg": 18, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_orta", "model": "FXMQ32M", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 780, "ses_nr_db": 32, "guc_w": 85, "agirlik_kg": 22, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_orta", "model": "FXMQ50M", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1140, "ses_nr_db": 35, "guc_w": 120, "agirlik_kg": 28, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "gizli_tavan_orta", "model": "FXMQ63M", "kapasite_sog_kw": 7.1, "kapasite_isit_kw": 8.0, "debi_m3h": 1440, "ses_nr_db": 37, "guc_w": 150, "agirlik_kg": 31, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "gizli_tavan_orta", "model": "FXMQ100M", "kapasite_sog_kw": 11.2, "kapasite_isit_kw": 12.5, "debi_m3h": 2100, "ses_nr_db": 40, "guc_w": 220, "agirlik_kg": 42, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 19.05},
        {"tip": "gizli_tavan_orta", "model": "FXMQ125M", "kapasite_sog_kw": 14.0, "kapasite_isit_kw": 16.0, "debi_m3h": 2520, "ses_nr_db": 42, "guc_w": 280, "agirlik_kg": 48, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 19.05},

        # Konsol / zemin
        {"tip": "konsol", "model": "FHYC25M", "kapasite_sog_kw": 2.8, "kapasite_isit_kw": 3.2, "debi_m3h": 570, "ses_nr_db": 28, "guc_w": 55, "agirlik_kg": 12, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 9.52},
        {"tip": "konsol", "model": "FHYC35M", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 660, "ses_nr_db": 30, "guc_w": 70, "agirlik_kg": 13, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 9.52},
        {"tip": "konsol", "model": "FHYC50M", "kapasite_sog_kw": 5.0, "kapasite_isit_kw": 5.6, "debi_m3h": 900, "ses_nr_db": 33, "guc_w": 100, "agirlik_kg": 16, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
    ],

    # ================================================================
    #  MITSUBISHI ELECTRIC (City Multi)
    # ================================================================
    "Mitsubishi": [
        # Kaset 4 yönlü — PLFY
        {"tip": "kaset_4yon", "model": "PLFY-P20VFM", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 27, "guc_w": 45, "agirlik_kg": 18, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "PLFY-P32VFM", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 720, "ses_nr_db": 29, "guc_w": 65, "agirlik_kg": 20, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "PLFY-P50VFM", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1080, "ses_nr_db": 33, "guc_w": 105, "agirlik_kg": 25, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "kaset_4yon", "model": "PLFY-P80VFM", "kapasite_sog_kw": 9.0, "kapasite_isit_kw": 10.0, "debi_m3h": 1680, "ses_nr_db": 37, "guc_w": 155, "agirlik_kg": 32, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "kaset_4yon", "model": "PLFY-P125VFM", "kapasite_sog_kw": 14.0, "kapasite_isit_kw": 16.0, "debi_m3h": 2520, "ses_nr_db": 41, "guc_w": 225, "agirlik_kg": 38, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},

        # Duvar — PEFY
        {"tip": "duvar", "model": "PEFY-P20VMA", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 26, "guc_w": 45, "agirlik_kg": 10, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "duvar", "model": "PEFY-P32VMA", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 720, "ses_nr_db": 29, "guc_w": 70, "agirlik_kg": 12, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "duvar", "model": "PEFY-P50VMA", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1080, "ses_nr_db": 33, "guc_w": 105, "agirlik_kg": 15, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},

        # Gizli tavan — PEFY
        {"tip": "gizli_tavan_orta", "model": "PEFY-P32VMHS", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 780, "ses_nr_db": 31, "guc_w": 80, "agirlik_kg": 22, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "gizli_tavan_orta", "model": "PEFY-P50VMHS", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1140, "ses_nr_db": 34, "guc_w": 120, "agirlik_kg": 28, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "gizli_tavan_orta", "model": "PEFY-P80VMHS", "kapasite_sog_kw": 9.0, "kapasite_isit_kw": 10.0, "debi_m3h": 1680, "ses_nr_db": 37, "guc_w": 175, "agirlik_kg": 35, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
    ],

    # ================================================================
    #  TOSHIBA (SMMS)
    # ================================================================
    "Toshiba": [
        {"tip": "kaset_4yon", "model": "MMK-AP0074H", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 28, "guc_w": 50, "agirlik_kg": 19, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "MMK-AP0124H", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 780, "ses_nr_db": 30, "guc_w": 70, "agirlik_kg": 22, "max_boru_m": 50, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "kaset_4yon", "model": "MMK-AP0184H", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1080, "ses_nr_db": 33, "guc_w": 105, "agirlik_kg": 26, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},
        {"tip": "kaset_4yon", "model": "MMK-AP0244H", "kapasite_sog_kw": 7.1, "kapasite_isit_kw": 8.0, "debi_m3h": 1440, "ses_nr_db": 35, "guc_w": 140, "agirlik_kg": 30, "max_boru_m": 50, "sivi_cap_mm": 9.52, "gaz_cap_mm": 15.9},

        {"tip": "duvar", "model": "MMK-AP0073H", "kapasite_sog_kw": 2.2, "kapasite_isit_kw": 2.5, "debi_m3h": 480, "ses_nr_db": 26, "guc_w": 45, "agirlik_kg": 10, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 9.52},
        {"tip": "duvar", "model": "MMK-AP0123H", "kapasite_sog_kw": 3.6, "kapasite_isit_kw": 4.0, "debi_m3h": 720, "ses_nr_db": 29, "guc_w": 70, "agirlik_kg": 12, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
        {"tip": "duvar", "model": "MMK-AP0183H", "kapasite_sog_kw": 5.6, "kapasite_isit_kw": 6.3, "debi_m3h": 1080, "ses_nr_db": 32, "guc_w": 100, "agirlik_kg": 15, "max_boru_m": 25, "sivi_cap_mm": 6.35, "gaz_cap_mm": 12.7},
    ],
}


# =====================================================================
#  DIŞ ÜNİTELER
# =====================================================================
DIS_UNITE_KATALOG: Dict[str, List[dict]] = {

    # ================================================================
    #  DAIKIN (VRV IV / VRV IV-S)
    # ================================================================
    "Daikin": [
        # VRV IV kompakt
        {"tip": "kompakt", "model": "RXYSQ4T", "refrigerant": "R410A", "kapasite_sog_kw": 12.5, "kapasite_isit_kw": 14.0, "cop": 4.0, "eer": 3.7, "max_ic_unite": 9, "guc_sog_kw": 3.4, "guc_isit_kw": 3.5, "agirlik_kg": 110, "ses_db": 55, "besleme_faz": 3},
        {"tip": "kompakt", "model": "RXYSQ5T", "refrigerant": "R410A", "kapasite_sog_kw": 14.0, "kapasite_isit_kw": 16.0, "cop": 4.0, "eer": 3.7, "max_ic_unite": 10, "guc_sog_kw": 3.8, "guc_isit_kw": 4.0, "agirlik_kg": 120, "ses_db": 56, "besleme_faz": 3},
        {"tip": "kompakt", "model": "RXYSQ6T", "refrigerant": "R410A", "kapasite_sog_kw": 16.0, "kapasite_isit_kw": 18.0, "cop": 4.0, "eer": 3.7, "max_ic_unite": 12, "guc_sog_kw": 4.3, "guc_isit_kw": 4.5, "agirlik_kg": 130, "ses_db": 57, "besleme_faz": 3},

        # VRV IV modüler (R410A)
        {"tip": "moduler", "model": "RXYQ8T", "refrigerant": "R410A", "kapasite_sog_kw": 22.4, "kapasite_isit_kw": 25.0, "cop": 3.9, "eer": 3.6, "max_ic_unite": 13, "guc_sog_kw": 6.2, "guc_isit_kw": 6.4, "agirlik_kg": 200, "ses_db": 60, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ10T", "refrigerant": "R410A", "kapasite_sog_kw": 28.0, "kapasite_isit_kw": 31.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 16, "guc_sog_kw": 7.7, "guc_isit_kw": 8.1, "agirlik_kg": 230, "ses_db": 62, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ12T", "refrigerant": "R410A", "kapasite_sog_kw": 33.5, "kapasite_isit_kw": 37.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 20, "guc_sog_kw": 9.2, "guc_isit_kw": 9.6, "agirlik_kg": 260, "ses_db": 63, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ14T", "refrigerant": "R410A", "kapasite_sog_kw": 40.0, "kapasite_isit_kw": 45.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 25, "guc_sog_kw": 11.1, "guc_isit_kw": 11.8, "agirlik_kg": 310, "ses_db": 64, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ16T", "refrigerant": "R410A", "kapasite_sog_kw": 45.0, "kapasite_isit_kw": 50.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 29, "guc_sog_kw": 12.4, "guc_isit_kw": 13.2, "agirlik_kg": 340, "ses_db": 65, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ18T", "refrigerant": "R410A", "kapasite_sog_kw": 50.4, "kapasite_isit_kw": 56.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 32, "guc_sog_kw": 13.8, "guc_isit_kw": 14.7, "agirlik_kg": 370, "ses_db": 66, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ20T", "refrigerant": "R410A", "kapasite_sog_kw": 56.0, "kapasite_isit_kw": 63.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 36, "guc_sog_kw": 15.4, "guc_isit_kw": 16.5, "agirlik_kg": 410, "ses_db": 67, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ22T", "refrigerant": "R410A", "kapasite_sog_kw": 63.0, "kapasite_isit_kw": 70.0, "cop": 3.7, "eer": 3.4, "max_ic_unite": 40, "guc_sog_kw": 17.6, "guc_isit_kw": 18.9, "agirlik_kg": 450, "ses_db": 68, "besleme_faz": 3},
        {"tip": "moduler", "model": "RXYQ24T", "refrigerant": "R410A", "kapasite_sog_kw": 68.0, "kapasite_isit_kw": 76.0, "cop": 3.7, "eer": 3.4, "max_ic_unite": 43, "guc_sog_kw": 18.9, "guc_isit_kw": 20.4, "agirlik_kg": 480, "ses_db": 69, "besleme_faz": 3},

        # VRV IV yüksek verim (R32)
        {"tip": "yuksek_verim", "model": "RYYQ8U", "refrigerant": "R32", "kapasite_sog_kw": 22.4, "kapasite_isit_kw": 25.0, "cop": 4.5, "eer": 4.0, "max_ic_unite": 13, "guc_sog_kw": 5.6, "guc_isit_kw": 5.6, "agirlik_kg": 200, "ses_db": 58, "besleme_faz": 3},
        {"tip": "yuksek_verim", "model": "RYYQ10U", "refrigerant": "R32", "kapasite_sog_kw": 28.0, "kapasite_isit_kw": 31.5, "cop": 4.5, "eer": 4.0, "max_ic_unite": 16, "guc_sog_kw": 7.0, "guc_isit_kw": 7.0, "agirlik_kg": 220, "ses_db": 59, "besleme_faz": 3},
        {"tip": "yuksek_verim", "model": "RYYQ12U", "refrigerant": "R32", "kapasite_sog_kw": 33.5, "kapasite_isit_kw": 37.5, "cop": 4.5, "eer": 4.0, "max_ic_unite": 20, "guc_sog_kw": 8.4, "guc_isit_kw": 8.4, "agirlik_kg": 250, "ses_db": 60, "besleme_faz": 3},
    ],

    # ================================================================
    #  MITSUBISHI (City Multi)
    # ================================================================
    "Mitsubishi": [
        {"tip": "kompakt", "model": "PUHY-P200YJM", "refrigerant": "R410A", "kapasite_sog_kw": 22.4, "kapasite_isit_kw": 25.0, "cop": 3.9, "eer": 3.6, "max_ic_unite": 13, "guc_sog_kw": 6.2, "guc_isit_kw": 6.4, "agirlik_kg": 210, "ses_db": 60, "besleme_faz": 3},
        {"tip": "kompakt", "model": "PUHY-P250YJM", "refrigerant": "R410A", "kapasite_sog_kw": 28.0, "kapasite_isit_kw": 31.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 16, "guc_sog_kw": 7.7, "guc_isit_kw": 8.1, "agirlik_kg": 240, "ses_db": 61, "besleme_faz": 3},
        {"tip": "moduler", "model": "PUHY-P300YJM", "refrigerant": "R410A", "kapasite_sog_kw": 33.5, "kapasite_isit_kw": 37.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 20, "guc_sog_kw": 9.2, "guc_isit_kw": 9.6, "agirlik_kg": 280, "ses_db": 62, "besleme_faz": 3},
        {"tip": "moduler", "model": "PUHY-P400YJM", "refrigerant": "R410A", "kapasite_sog_kw": 45.0, "kapasite_isit_kw": 50.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 30, "guc_sog_kw": 12.4, "guc_isit_kw": 13.2, "agirlik_kg": 340, "ses_db": 64, "besleme_faz": 3},
        {"tip": "moduler", "model": "PUHY-P500YJM", "refrigerant": "R410A", "kapasite_sog_kw": 56.0, "kapasite_isit_kw": 63.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 36, "guc_sog_kw": 15.4, "guc_isit_kw": 16.5, "agirlik_kg": 420, "ses_db": 66, "besleme_faz": 3},

        # Isı geri kazanım
        {"tip": "isi_geri_kazanim", "model": "PURY-P250YJM", "refrigerant": "R410A", "kapasite_sog_kw": 28.0, "kapasite_isit_kw": 31.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 16, "guc_sog_kw": 7.7, "guc_isit_kw": 8.1, "agirlik_kg": 260, "ses_db": 61, "besleme_faz": 3},
        {"tip": "isi_geri_kazanim", "model": "PURY-P400YJM", "refrigerant": "R410A", "kapasite_sog_kw": 45.0, "kapasite_isit_kw": 50.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 30, "guc_sog_kw": 12.4, "guc_isit_kw": 13.2, "agirlik_kg": 370, "ses_db": 64, "besleme_faz": 3},
    ],

    # ================================================================
    #  TOSHIBA (SMMS-e)
    # ================================================================
    "Toshiba": [
        {"tip": "kompakt", "model": "MMY-MAP0804HT8", "refrigerant": "R410A", "kapasite_sog_kw": 22.4, "kapasite_isit_kw": 25.0, "cop": 3.9, "eer": 3.6, "max_ic_unite": 13, "guc_sog_kw": 6.2, "guc_isit_kw": 6.4, "agirlik_kg": 195, "ses_db": 59, "besleme_faz": 3},
        {"tip": "kompakt", "model": "MMY-MAP1004HT8", "refrigerant": "R410A", "kapasite_sog_kw": 28.0, "kapasite_isit_kw": 31.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 16, "guc_sog_kw": 7.7, "guc_isit_kw": 8.1, "agirlik_kg": 225, "ses_db": 60, "besleme_faz": 3},
        {"tip": "moduler", "model": "MMY-MAP1204HT8", "refrigerant": "R410A", "kapasite_sog_kw": 33.5, "kapasite_isit_kw": 37.5, "cop": 3.9, "eer": 3.6, "max_ic_unite": 20, "guc_sog_kw": 9.2, "guc_isit_kw": 9.6, "agirlik_kg": 255, "ses_db": 61, "besleme_faz": 3},
        {"tip": "moduler", "model": "MMY-MAP1604HT8", "refrigerant": "R410A", "kapasite_sog_kw": 45.0, "kapasite_isit_kw": 50.0, "cop": 3.8, "eer": 3.5, "max_ic_unite": 30, "guc_sog_kw": 12.4, "guc_isit_kw": 13.2, "agirlik_kg": 330, "ses_db": 63, "besleme_faz": 3},
    ],
}


# =====================================================================
#  REFNET
# =====================================================================
REFNET_KATALOG: Dict[str, List[dict]] = {
    "Daikin": [
        {"model": "KHRQ22M20T", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 20.0, "esdeger_uzunluk_m": 0.5},
        {"model": "KHRQ22M29T", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 33.0, "esdeger_uzunluk_m": 0.5},
        {"model": "KHRQ22M64T", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 71.0, "esdeger_uzunluk_m": 0.5},
        {"model": "KHRQ22M75T", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 100.0, "esdeger_uzunluk_m": 0.5},
        {"model": "KHRQ22M20H1", "tip": "header", "baglanti_sayisi": 4, "max_toplam_kapasite_kw": 20.0, "esdeger_uzunluk_m": 1.0},
        {"model": "KHRQ22M29H1", "tip": "header", "baglanti_sayisi": 6, "max_toplam_kapasite_kw": 33.0, "esdeger_uzunluk_m": 1.0},
        {"model": "KHRQ22M64H1", "tip": "header", "baglanti_sayisi": 8, "max_toplam_kapasite_kw": 71.0, "esdeger_uzunluk_m": 1.0},
    ],
    "Mitsubishi": [
        {"model": "CMY-Y102S-G", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 25.0, "esdeger_uzunluk_m": 0.5},
        {"model": "CMY-Y202S-G", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 50.0, "esdeger_uzunluk_m": 0.5},
        {"model": "CMY-Y104S-G", "tip": "header", "baglanti_sayisi": 4, "max_toplam_kapasite_kw": 40.0, "esdeger_uzunluk_m": 1.0},
        {"model": "CMY-Y108S-G", "tip": "header", "baglanti_sayisi": 8, "max_toplam_kapasite_kw": 80.0, "esdeger_uzunluk_m": 1.0},
    ],
    "Toshiba": [
        {"model": "RBC-TWPU001E", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 30.0, "esdeger_uzunluk_m": 0.5},
        {"model": "RBC-TWPU002E", "tip": "joint", "baglanti_sayisi": 2, "max_toplam_kapasite_kw": 60.0, "esdeger_uzunluk_m": 0.5},
        {"model": "RBC-TWHU004E", "tip": "header", "baglanti_sayisi": 4, "max_toplam_kapasite_kw": 40.0, "esdeger_uzunluk_m": 1.0},
        {"model": "RBC-TWHU008E", "tip": "header", "baglanti_sayisi": 8, "max_toplam_kapasite_kw": 80.0, "esdeger_uzunluk_m": 1.0},
    ],
}


# =====================================================================
#  R410A SIVI HAT ŞARJ KATSAYILARI (kg/m)
# =====================================================================
SIVI_HAT_SARJ_FAKTORLERI_R410A: Dict[float, float] = {
    6.35:  0.022,
    9.52:  0.054,
    12.70: 0.110,
    15.88: 0.190,
    19.05: 0.290,
    22.20: 0.370,
    25.40: 0.480,
    28.58: 0.590,
}

SIVI_HAT_SARJ_FAKTORLERI_R32: Dict[float, float] = {
    6.35:  0.018,
    9.52:  0.044,
    12.70: 0.091,
    15.88: 0.157,
    19.05: 0.240,
    22.20: 0.306,
    25.40: 0.397,
    28.58: 0.488,
}


# =====================================================================
#  YARDIMCI FONKSİYONLAR
# =====================================================================
def firmalar() -> list:
    return sorted(set(IC_UNITE_KATALOG.keys()) | set(DIS_UNITE_KATALOG.keys()))


def ic_uniteler(firma: str, tip: str = None) -> list:
    """Firmaya göre iç üniteler, opsiyonel tip filtresi."""
    liste = IC_UNITE_KATALOG.get(firma, [])
    if tip:
        liste = [u for u in liste if u["tip"] == tip]
    return liste


def dis_uniteler(firma: str, tip: str = None) -> list:
    liste = DIS_UNITE_KATALOG.get(firma, [])
    if tip:
        liste = [u for u in liste if u["tip"] == tip]
    return liste


def refnetler(firma: str, tip: str = None) -> list:
    liste = REFNET_KATALOG.get(firma, [])
    if tip:
        liste = [r for r in liste if r["tip"] == tip]
    return liste


def sarj_faktorleri(refrigerant: str) -> dict:
    """Refrigerant tipine göre sıvı hat şarj katsayıları."""
    if refrigerant == "R32":
        return SIVI_HAT_SARJ_FAKTORLERI_R32
    return SIVI_HAT_SARJ_FAKTORLERI_R410A