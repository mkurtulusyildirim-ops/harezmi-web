# Standartlar Klasörü

Bu klasör, şartname kontrolü için standart verilerini içerir.

## Beklenen Format

Her standart bir JSON dosyası olarak saklanır:
- standards_NFPA_13.json
- standards_TS_9812.json
- standards_EN_54.json

## JSON Şeması

{
  "id": "NFPA_13",
  "adi": "NFPA 13 - Sprinkler Sistemleri",
  "versiyon": "2022",
  "limitler": {
    "max_sprinkler_araligi": {"deger": 4.6, "birim": "m"},
    "min_sprinkler_basinc": {"deger": 0.5, "birim": "bar"}
  }
}

## Mevcut Standartlar (yakında)

- NFPA 13 (Sprinkler)
- NFPA 14 (Yangın Dolabı)
- NFPA 20 (Yangın Pompası)
- NFPA 72 (Algılama)
- TS 9812 (Yangın tesisatı - Türk)
- TS EN 12845 (Sprinkler - Türk)
