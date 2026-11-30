"""Yerel yapay zeka ajanı için araç seçimi ve hesap çalıştırma.

Masaüstündeki ``ui/ai/ajan.py`` + ``araclar.py`` yaklaşımının web
karşılığıdır. Model yoksa da çalışan deterministik bir araç planlayıcı
kullanır; Ollama varsa plan ve özet adımlarında modelden yararlanır.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

OLLAMA = "http://127.0.0.1:11434/api/generate"

_ONEK = str.maketrans({
    "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
    "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c", "â": "a",
})

_ALIAS = {
    "isi-kaybi": ["isi kaybi", "mahal isi kaybi", "isinma yuku", "heat loss"],
    "isi-kazanci": ["isi kazanci", "sogutma yuku", "rts", "heat gain"],
    "mahal-havalandirma": ["mahal havalandirma", "taze hava", "egzoz debisi", "duman debisi"],
    "hava-hesapla_v6": ["kanal hesabi", "havalandirma hesabi", "kanal boyutu"],
    "hava-kanal_boyutlandir": ["kanal boyutlandirma", "kanal capi"],
    "hava-fan_sec": ["fan secimi", "fan sec"],
    "hava-menfez_sec": ["menfez secimi", "menfez sec", "menfez katalogu"],
    "hava-basinclandirma_merdiven": ["merdiven basinclandirma", "merdiven basinc"],
    "hava-basinclandirma_asansor": ["asansor basinclandirma", "asansor basinc"],
    "hava-siginak_havalandirma": ["siginak havalandirma", "siginak taze hava duman wc"],
    "hava-siginak_taze_hava": ["siginak taze hava", "siginak temiz hava"],
    "hava-otopark_havalandirma": ["otopark havalandirma", "otopark co"],
    "hava-fan_akustik": ["fan akustik", "fan gurultu", "nc degeri", "ses seviyesi"],
    "hava-kanal_surtunme": ["kanal surtunme", "kanal basinc kaybi", "darcy weisbach"],
    "hava-ashrae_62_1": ["ashrae 62.1 taze hava", "ashrae 62.1", "ashrae taze hava", "rp ra"],
    "sihhi-su_boru_kaybi": ["su boru kaybi", "hazen williams", "boru basinc kaybi"],
    "yangin-sprinkler_uzak_alan": ["sprinkler uzak alan", "nfpa 13", "uzak alan hidrolik"],
    "hava-duman_kontrolu": ["duman kontrolu", "duman tahliye"],
    "hava-psikrometri": ["psikrometri", "entalpi", "nem"],
    "ahu-hucre": ["klima santrali", "ahu", "hucre"],
    "kazan": ["kazan secimi", "kazan"],
    "radyator": ["radyator secimi", "radyator"],
    "genlesme": ["genlesme tanki", "genlesme"],
    "isi-pompasi": ["isi pompasi"],
    "boru": ["isitma boru capi", "boru capi", "boru hesabi"],
    "dogalgaz": ["dogalgaz boru", "gaz boru"],
    "boyler": ["boyler", "sicak su deposu"],
    "esanjor": ["isi degistirici", "esanjor"],
    "baca": ["baca hesabi", "baca"],
    "havuz-havuz_hesapla": ["havuz hesabi", "havuz hacmi"],
    "sihhi-hidrofor_hesapla": ["hidrofor", "sihhi tesisat", "su deposu"],
    "peyzaj_hidrofor_motoru-hesapla": ["peyzaj hidroforu", "sulama hidroforu", "sprinkler"],
    "yangin-yangin_hesapla": ["yangin tesisati", "sprinkler sistemi", "yangin pompa"],
    "buhar-buhar_hesapla": ["buhar hesabi", "buhar kazan"],
    "kesif": ["hakedis", "kesif", "metraj", "fiyat farki"],
    "enerji": ["enerji karsilastirma", "enerji maliyeti"],
    "vrf-tasarim": ["vrf tasarim", "vrf"],
    "vrv_secim_motoru-hesapla": ["vrv secimi", "vrv"],
}
_OZEL = {
    "ekb": ["ekb", "enerji kimlik", "ts 825", "enerji sinifi", "enerji sinif"],
    "proje_ozeti": ["proje ozeti", "proje durumu", "proje bilgisi"],
    "son_hesaplar": ["son hesaplar", "hesap gecmisi", "rapor arsivi", "sonuclar"],
    "modul_listesi": ["modul listesi", "neler yapabilirsin", "hangi hesaplar", "moduller"],
    "bom": ["malzeme listesi", "bom", "malzeme ozeti", "bill of materials"],
    "mahal_listesi": ["mahal listesi", "mahal ozeti", "oda listesi", "mahalleri listele"],
    "batch_isi_kaybi": ["tum mahaller isi kaybi", "toplu isi kaybi", "butun mahaller", "mahal isi kaybi toplu"],
    "hakedis_ozeti": ["hakedis ozeti", "hakedis durumu", "fiziki ilerleme", "imalat tutari"],
    "pursantaj": ["pursantaj", "hakedis agaci", "imalat agaci", "grup ilerleme"],
    "enerji_saatlik": ["saatlik enerji", "8760", "yillik saatlik", "enerji profili", "pik yuk saati"],
    "bim_listesi": ["bim model", "ifc model", "bim listesi", "model listesi"],
    "rapor_ara": ["projede ara", "rapor ara", "hesaplarda ara", "bilgi bul", "kayit ara"],
}


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").translate(_ONEK).casefold()).strip()


def _explicit(message: str) -> str | None:
    m = re.search(r"(?:/hesapla|\[hesapla:)\s*([a-z0-9_\-]+)\]?", _normal(message))
    return m.group(1) if m else None


def _tool_list() -> dict[str, dict]:
    from . import registry as R

    R.load()
    return {key: {"key": key, "tab": item["tab"], "label": item["label"]} for key, item in R.ITEMS.items()}


def plan(message: str) -> dict:
    """Kullanıcı mesajından aracı ve modülü seçer (model gerekmez)."""
    norm = _normal(message)
    explicit = _explicit(message)
    if explicit:
        if explicit in _tool_list():
            return {"tool": "hesapla", "module": explicit, "confidence": 1.0, "reason": "Açık modül komutu"}
        if explicit == "ekb":
            return {"tool": "ekb", "confidence": 1.0, "reason": "Açık EKB komutu"}
    for tool, aliaslar in _OZEL.items():
        if any(a in norm for a in aliaslar):
            result = {"tool": tool, "confidence": 0.9, "reason": "Özel araç anahtar kelimesi"}
            if tool == "rapor_ara":
                result["query"] = message
            return result
    en_iyi, skor, sebep = None, 0, ""
    for key, aliaslar in _ALIAS.items():
        for alias in aliaslar:
            if alias in norm:
                puan = 3 + len(alias.split())
                if puan > skor:
                    en_iyi, skor, sebep = key, puan, f"Eşleşen ifade: {alias}"
    if en_iyi and en_iyi not in _tool_list():
        # Bazı kısa adlar (ör. havuz_hesapla) gerçek anahtarın son parçasıdır.
        adaylar = [k for k in _tool_list() if k.endswith(en_iyi) or en_iyi in k]
        if len(adaylar) == 1:
            en_iyi = adaylar[0]
    if en_iyi and en_iyi in _tool_list():
        return {"tool": "hesapla", "module": en_iyi, "confidence": min(0.95, 0.5 + skor / 10), "reason": sebep}
    # Modül etiketiyle doğrudan eşleşme
    en_iyi, skor = None, 0
    for key, item in _tool_list().items():
        etiket = _normal(item["label"] + " " + key.replace("-", " ").replace("_", " "))
        kelimeler = [w for w in etiket.split() if len(w) >= 4]
        if not kelimeler:
            continue
        puan = sum(1 for w in kelimeler if w in norm)
        if puan > skor:
            en_iyi, skor = key, puan
    if en_iyi and skor >= 2:
        return {"tool": "hesapla", "module": en_iyi, "confidence": 0.55, "reason": "Modül etiketi benzerliği"}
    return {"tool": "sohbet", "confidence": 0.0, "reason": "Hesap aracı eşleşmedi"}


def _u_kutuphanesi(proje: dict, key: str, payload: dict) -> None:
    from . import storage as S

    if key not in ("isi-kaybi", "isi-kazanci"):
        return
    lib = S.library(proje["id"])
    for e in payload.get("elemanlar", []):
        kod = e.get("bilesen_kodu")
        if not kod:
            continue
        bilesen = (lib.get("bilesenler") or {}).get(kod)
        if bilesen is None:
            continue
        u = bilesen.get("u_val", bilesen.get("u", bilesen.get("U"))) if isinstance(bilesen, dict) else bilesen
        try:
            e["u_w_m2k"] = float(u)
        except (TypeError, ValueError):
            pass


def _secili_girdi(proje: dict, key: str) -> tuple[dict, str, str]:
    from . import registry as R

    item = R.ITEMS[key]
    aday = (proje.get("data", {}).get("designs", {}) or {}).get(key)
    if isinstance(aday, dict):
        try:
            return R.clean_input(item["model"].model_validate(aday)), "Projede kayıtlı tasarım", ""
        except Exception:
            pass
    sema = R.schema(key)
    return sema["example"], "Doğrulanmış örnek girdi", "Bu modül için kayıtlı tasarım yok; örnek girdilerle hesaplandı."


def _sayisal_ozet(sonuc: Any) -> str:
    if not isinstance(sonuc, dict):
        return str(sonuc)[:500]
    satirlar = []
    for k, v in sonuc.items():
        if len(satirlar) >= 10:
            break
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            satirlar.append(f"{k}: {round(v, 4) if isinstance(v, float) else v}")
    return "; ".join(satirlar) or "Hesap tamamlandı."



def run(plan_data: dict, proje: dict, inputs: dict | None = None) -> dict:
    """Planı aktif proje üzerinde çalıştırır."""
    from . import registry as R, storage as S
    from . import ekb, catalog_manager

    tool = plan_data.get("tool")
    sonuc: dict = {"tool": tool, "plan": plan_data, "proje": proje.get("name", "")}
    if tool == "ekb":
        veri = ekb.hesapla(proje)
        sonuc.update(tool="ekb", result=veri["sonuc"], detay=veri,
                     summary=f"EKB sınıfı {veri['sonuc'].get('ekb_sinifi')} · yıllık {veri['sonuc'].get('yillik_tuketim_kwh')} kWh")
        return sonuc
    if tool == "proje_ozeti":
        results = S.results(proje["id"])
        sonuc.update(result={
            "proje": proje["name"],
            "kunye": proje.get("data", {}).get("kunye", {}),
            "mahal_sayisi": len(proje.get("data", {}).get("mahaller", []) or []),
            "hesap_sayisi": len(results),
            "ekb": proje.get("data", {}).get("ekb_sonucu"),
        })
        sonuc["summary"] = f"{len(results)} hesap, {len(proje.get('data', {}).get('mahaller', []) or [])} mahal kayıtlı."
        return sonuc
    if tool == "son_hesaplar":
        rows = S.results(proje["id"])[:10]
        sonuc.update(result=[{"id": r["id"], "modul": r["label"], "tarih": r["created"]} for r in rows])
        sonuc["summary"] = f"{len(rows)} son hesap listelendi."
        return sonuc
    if tool == "modul_listesi":
        R.load()
        sonuc.update(result=[{"key": k, "tab": R.TABS.get(v["tab"], ""), "label": v["label"]} for k, v in R.ITEMS.items()])
        sonuc["summary"] = f"{len(R.ITEMS)} hesap modülü kullanılabilir."
        return sonuc
    if tool == "bom":
        from . import project_report as PR
        rows = PR.build_bom(proje, S.results(proje["id"]))
        sonuc.update(result=rows, summary=f"{len(rows)} malzeme kalemi listelendi.")
        return sonuc
    if tool == "mahal_listesi":
        from . import project_tools as PT
        data = PT.room_summary(proje, S.results(proje["id"]))
        sonuc.update(result=data, summary=f"{len(data['mahaller'])} mahal; ısı kaybı {data['toplam_isi_kaybi_w']} W, ısı kazancı {data['toplam_isi_kazanci_w']} W.")
        return sonuc
    if tool == "batch_isi_kaybi":
        from . import project_tools as PT
        data = PT.batch_calculate(proje, "isi-kaybi")
        sonuc.update(result=data, summary=f"{data['hesaplanan']} mahal hesaplandı, {data['atlanan']} atlandı, {data['hatali']} hata.")
        return sonuc
    if tool == "hakedis_ozeti":
        from . import hakedis_workflow as HW
        data = HW.realization(proje, S.results(proje["id"]))
        sonuc.update(result={key: value for key, value in data.items() if key != "kalemler"}, summary=f"Fiziki ilerleme %{data.get('fiziki_ilerleme_yuzde', 0):.2f}; kümülatif imalat {data.get('kumulatif_is_tutari_tl', 0):,.2f} TL.")
        return sonuc
    if tool == "pursantaj":
        from . import hakedis_workflow as HW
        data = HW.realization(proje, S.results(proje["id"]))
        tree = data.get("pursantaj_agaci") or {}
        sonuc.update(result={"pursantaj_agaci": tree, "pursantaj_ozeti": data.get("pursantaj_ozeti")},
                     summary=f"{tree.get('grup_sayisi', 0)} grup, {tree.get('maks_seviye', 0)} seviye; fiziki ilerleme %{data.get('fiziki_ilerleme_yuzde', 0):.2f}.")
        return sonuc
    if tool == "enerji_saatlik":
        from .calculations.hourly import enerji_saatlik
        results = S.results(proje["id"])
        heating = sum((r.get("result") or {}).get("toplam_w", 0) or 0 for r in results if r.get("module") == "isi-kaybi") / 1000
        cooling = sum((r.get("result") or {}).get("pik_w", 0) or 0 for r in results if r.get("module") == "isi-kazanci") / 1000
        kunye = proje.get("data", {}).get("kunye", {}) or {}
        data = enerji_saatlik(
            sehir=kunye.get("sehir") or "İSTANBUL",
            isitma_yuku_kw=heating or 25,
            sogutma_yuku_kw=cooling or 15,
            bina_alani_m2=float(kunye.get("toplam_alan_m2") or 1000),
            yaz_kt=kunye.get("yaz_kt"),
            kis_td=kunye.get("dis_sicaklik_td"),
        )
        sonuc.update(result={key: value for key, value in data.items() if not key.startswith("saatlik_")},
                     summary=f"8760 saat; ısıtma {data['yillik_isitma_kwh']:,.0f} kWh, soğutma {data['yillik_sogutma_kwh']:,.0f} kWh, pik soğutma {data['pik_sogutma_kw']} kW.")
        return sonuc
    if tool == "bim_listesi":
        with S.connect() as c:
            try:
                rows = c.execute("SELECT id,filename,digest,created FROM bim_models WHERE project_id=? ORDER BY created DESC,rowid DESC", (proje["id"],)).fetchall()
            except Exception:
                rows = []
        sonuc.update(result=[dict(row) for row in rows], summary=f"{len(rows)} BIM/IFC modeli listelendi.")
        return sonuc
    if tool == "rapor_ara":
        from . import ai_rag
        data = ai_rag.search(proje, S.results(proje["id"]), plan_data.get("query", ""))
        sonuc.update(result=data["sonuclar"], summary=f"{len(data['sonuclar'])} ilgili proje kaydı bulundu.")
        return sonuc
    if tool != "hesapla" or plan_data.get("module") not in R.ITEMS:
        sonuc.update(tool="sohbet", summary="Hesap aracı seçilemedi; lütfen modül adını veya '/hesapla <modül>' komutunu kullanın.")
        return sonuc
    key = plan_data["module"]
    payload = inputs if isinstance(inputs, dict) and inputs else None
    if payload:
        kaynak = "Kullanıcı girdisi"
        not_ = ""
        try:
            payload = R.clean_input(R.ITEMS[key]["model"].model_validate(payload))
        except Exception as e:
            raise ValueError(f"Girdiler doğrulanamadı: {e}")
    else:
        payload, kaynak, not_ = _secili_girdi(proje, key)
    _u_kutuphanesi(proje, key, payload)
    with catalog_manager.motora_uygula(proje):
        result = R.calculate(key, payload)
    rid = S.save_result(proje["id"], key, R.ITEMS[key]["label"], payload, result,consume_quota=False)
    sonuc.update(module=key, label=R.ITEMS[key]["label"], input_source=kaynak,
                 inputs=payload, result=result, id=rid, summary=_sayisal_ozet(result))
    if not_:
        sonuc["note"] = not_
    return sonuc



def llm_plan(message: str, model: str, timeout: float = 8.0) -> dict | None:
    """Ollama varsa araç seçimini modelle yapar; yoksa None döner."""
    araclar = [{"key": k, "label": v["label"]} for k, v in _tool_list().items()]
    prompt = (
        "Mekanik tesisat hesap asistanısın. Yalnızca JSON döndür: "
        '{"tool":"hesapla|ekb|proje_ozeti|son_hesaplar|modul_listesi|bom|mahal_listesi|batch_isi_kaybi|hakedis_ozeti|pursantaj|enerji_saatlik|bim_listesi|rapor_ara|sohbet","module":"<anahtar>","reason":"kısa"}. '
        "Kullanıcı hesap istiyorsa tool=hesapla ve aşağıdaki anahtarlardan birini seç. "
        "Hesap istemiyorsa sohbet. Araçlar: " + json.dumps(araclar, ensure_ascii=False) +
        "\nKullanıcı: " + message
    )
    try:
        body = json.dumps({"model": model, "prompt": prompt, "stream": False, "format": "json"}).encode()
        req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            data = json.load(res)
        parsed = json.loads(data.get("response", "{}"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    if not isinstance(parsed, dict):
        return None
    tool = parsed.get("tool")
    if tool == "hesapla":
        module = parsed.get("module")
        if module not in _tool_list():
            return None
        return {"tool": "hesapla", "module": module, "confidence": 0.8, "reason": str(parsed.get("reason", "Model seçimi")), "llm": True}
    if tool in ("ekb", "proje_ozeti", "son_hesaplar", "modul_listesi", "bom", "mahal_listesi", "batch_isi_kaybi", "hakedis_ozeti", "pursantaj", "enerji_saatlik", "bim_listesi", "rapor_ara", "sohbet"):
        plan = {"tool": tool, "confidence": 0.8, "reason": str(parsed.get("reason", "Model seçimi")), "llm": True}
        if tool == "rapor_ara":
            plan["query"] = message
        return plan
    return None

