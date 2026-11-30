"""Hakediş proje ayarları, dönem gerçekleşmesi ve tam proje Excel paketi.

Masaüstü ``ui/mekanik_oda/hakedis`` modüllerindeki proje ayarları,
gerçekleşme girişi ve Excel dışa aktarımının veritabanı gerektirmeyen web
karşılığıdır. Veriler proje JSON'unda ``hakedis_ayarlari`` ve
``hakedis_gerceklesme`` anahtarlarında tutulur.
"""

from __future__ import annotations

import io
import math
import re
import uuid
from datetime import date, datetime
from typing import Any

DEFAULTS = {
    "yuklenici": "", "idare": "", "contract_amount": 0.0, "ihale_tarihi": "", "yer_teslim": "",
    "is_suresi_gun": 730, "musavir": "", "musavir_yetkili": "", "yuklenici_yetkili": "",
    "kontrol_amiri": "", "proje_muduru": "", "kdv_yuzde": 20.0, "tevkifat_yuzde": 0.0,
    "stopaj_yuzde": 0.0, "gecici_kabul_yuzde": 0.0, "ek_teminat_yuzde": 0.0, "avans_yuzde": 0.0,
    "b_katsayisi": 1.0, "ff_katsayilari": "",
}


def _num(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
        return number if math.isfinite(number) else default
    except (TypeError, ValueError):
        return default


def _text(value: Any) -> str:
    return str(value if value is not None else "").strip()


def settings(project: dict[str, Any]) -> dict[str, Any]:
    data = project.get("data", {}) or {}
    kunye = data.get("kunye", {}) or {}
    saved = data.get("hakedis_ayarlari", {}) or {}
    merged = dict(DEFAULTS)
    merged.update({
        "yuklenici": kunye.get("yuklenici") or kunye.get("proje_muellifi") or "",
        "idare": kunye.get("isveren") or kunye.get("isveren_kurum") or "",
        "contract_amount": _num(kunye.get("sozlesme_bedeli_tl")),
        "ihale_tarihi": kunye.get("ihale_tarihi") or "",
        "yer_teslim": kunye.get("yer_teslim") or "",
        "is_suresi_gun": kunye.get("is_suresi_gun") or 730,
        "kdv_yuzde": _num(kunye.get("kdv_yuzde"), 20),
        "tevkifat_yuzde": _num(kunye.get("tevkifat_yuzde"), 0),
        "stopaj_yuzde": _num(kunye.get("stopaj_yuzde"), 0),
        "gecici_kabul_yuzde": _num(kunye.get("teminat_yuzde") or kunye.get("gecici_kabul_yuzde"), 0),
        "avans_yuzde": _num(kunye.get("avans_kesinti_yuzde") or kunye.get("avans_yuzde"), 0),
    })
    merged.update({key: value for key, value in saved.items() if value is not None})
    for key in ("contract_amount", "kdv_yuzde", "tevkifat_yuzde", "stopaj_yuzde", "gecici_kabul_yuzde", "ek_teminat_yuzde", "avans_yuzde", "b_katsayisi"):
        merged[key] = _num(merged.get(key), DEFAULTS[key])
    merged["is_suresi_gun"] = int(_num(merged.get("is_suresi_gun"), 730))
    return merged


def save_settings(project: dict[str, Any], body: dict[str, Any]) -> dict[str, Any]:
    current = settings(project)
    for key in set(DEFAULTS) | {"proje_adi"}:
        if key in body and body[key] is not None:
            current[key] = body[key]
    for key in ("contract_amount", "kdv_yuzde", "tevkifat_yuzde", "stopaj_yuzde", "gecici_kabul_yuzde", "ek_teminat_yuzde", "avans_yuzde", "b_katsayisi"):
        current[key] = max(0.0, _num(current.get(key)))
    current["is_suresi_gun"] = max(1, int(_num(current.get("is_suresi_gun"), 730)))
    return current


def project_items(project: dict[str, Any], results: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    data = project.get("data", {}) or {}
    items: list[Any] = []
    designs = data.get("designs", {}) or {}
    if isinstance(designs.get("kesif"), dict):
        items = designs["kesif"].get("kalemler") or []
    if not items:
        items = data.get("hakedis_kalem_kutuphanesi") or []
    if not items and results:
        for result in results:
            if result.get("module") in ("kesif", "hakedis") and isinstance((result.get("result") or {}).get("kalemler"), list):
                items = result["result"]["kalemler"]
                break
    rows = []
    for index, item in enumerate(items or [], 1):
        if not isinstance(item, dict):
            continue
        poz = _text(item.get("poz")) or str(index)
        aciklama = _text(item.get("aciklama") or item.get("ad"))
        if not aciklama:
            continue
        qty = max(0.0, _num(item.get("miktar")))
        price = max(0.0, _num(item.get("birim_fiyat_tl")))
        rows.append({
            "poz": poz, "aciklama": aciklama, "birim": _text(item.get("birim")) or "adet",
            "miktar": qty, "birim_fiyat_tl": price,
            "onceki_miktar": max(0.0, _num(item.get("onceki_miktar"))),
            "bu_donem_miktar": max(0.0, _num(item.get("bu_donem_miktar"))),
            "kesif_tl": round(qty * price, 2),
            "grup_yolu": item.get("grup_yolu") or [],
            "ust_poz": _text(item.get("ust_poz")),
            "grup_pursantaj": _num(item.get("grup_pursantaj")),
            "alt_pursantaj": _num(item.get("alt_pursantaj")),
        })
    return rows


def periods(project: dict[str, Any]) -> list[dict[str, Any]]:
    return list(project.get("data", {}).get("hakedis_gerceklesme", []) or [])


def _prior_cumulative(periods_list: list[dict[str, Any]], target_index: int) -> dict[str, float]:
    cumulative: dict[str, float] = {}
    for period in periods_list[:target_index]:
        for poz, value in (period.get("miktarlar") or {}).items():
            cumulative[str(poz)] = cumulative.get(str(poz), 0.0) + _num(value)
        for item in period.get("kalemler") or []:
            poz = _text(item.get("poz"))
            if poz:
                cumulative[poz] = _num(item.get("kumulatif_miktar"), cumulative.get(poz, 0.0))
    return cumulative


def _pursantaj_agaci(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Düz keşif satırlarını grup pursantaj ağacına dönüştürür."""
    root: dict[str, Any] = {"ad": "Proje", "seviye": 0, "children": {}, "kalemler": []}

    def path_of(row: dict[str, Any]) -> list[str]:
        raw = row.get("grup_yolu") or []
        if isinstance(raw, str):
            raw = re.split(r"\s*(?:/|>|›|\\|\|)\s*", raw)
        names = [str(name).strip() for name in raw if str(name).strip()]
        if not names:
            names = ["Genel"]
        return names[:12]

    for row in rows:
        node = root
        for depth, name in enumerate(path_of(row), 1):
            node = node["children"].setdefault(name, {"ad": name, "seviye": depth, "children": {}, "kalemler": []})
        node["kalemler"].append(row)

    total_value = sum(max(0.0, _num(row.get("kesif_tl"))) for row in rows) or 0.0
    group_count = 0
    max_depth = 0

    def finalize(node: dict[str, Any]) -> dict[str, Any]:
        nonlocal group_count, max_depth
        group_count += 1 if node is not root else 0
        max_depth = max(max_depth, int(node.get("seviye", 0)))
        children = [finalize(child) for child in node["children"].values()]
        leaves = node["kalemler"]
        contract = sum(max(0.0, _num(row.get("kesif_tl"))) for row in leaves)
        current = sum(max(0.0, _num(row.get("bu_donem_tl"))) for row in leaves)
        cumulative = sum(max(0.0, _num(row.get("kumulatif_tl"))) for row in leaves)
        for child in children:
            contract += child["sozlesme_tl"]
            current += child["bu_donem_tl"]
            cumulative += child["kumulatif_tl"]
        progress = cumulative / contract * 100 if contract > 0 else 0.0
        return {
            "ad": node["ad"],
            "seviye": int(node.get("seviye", 0)),
            "sozlesme_tl": round(contract, 2),
            "bu_donem_tl": round(current, 2),
            "kumulatif_tl": round(cumulative, 2),
            "gerceklesme_yuzde": round(progress, 4),
            "agirlik_yuzde": round(contract / total_value * 100, 4) if total_value > 0 else 0.0,
            "kalem_sayisi": len(leaves) + sum(child["kalem_sayisi"] for child in children),
            "pozlar": [row["poz"] for row in leaves] + [poz for child in children for poz in child["pozlar"]],
            "children": children,
        }

    tree = finalize(root)
    tree["grup_sayisi"] = group_count
    tree["maks_seviye"] = max_depth
    return tree


def _calculate(project: dict[str, Any], items: list[dict[str, Any]], prior: dict[str, float],
               current: dict[str, float], extra: dict[str, Any] | None = None) -> dict[str, Any]:
    settings_data = settings(project)
    rows = []
    total_contract_value = 0.0
    total_previous = 0.0
    total_current = 0.0
    total_cumulative = 0.0
    weighted_total = weighted_done = 0.0
    for item in items:
        poz = item["poz"]
        qty = item["miktar"]
        price = item["birim_fiyat_tl"]
        previous = min(max(0.0, prior.get(poz, item.get("onceki_miktar", 0.0))), qty)
        add = max(0.0, current.get(poz, item.get("bu_donem_miktar", 0.0)))
        add = min(add, max(0.0, qty - previous))
        cumulative = min(qty, previous + add)
        remaining = max(0.0, qty - cumulative)
        contract_value = qty * price
        previous_value = previous * price
        current_value = add * price
        cumulative_value = cumulative * price
        total_contract_value += contract_value
        total_previous += previous_value
        total_current += current_value
        total_cumulative += cumulative_value
        weight = contract_value if contract_value > 0 else qty
        weighted_total += weight
        weighted_done += weight * (cumulative / qty if qty > 0 else 0)
        rows.append({
            **item, "onceki_miktar": round(previous, 6), "bu_donem_miktar": round(add, 6),
            "kumulatif_miktar": round(cumulative, 6), "kalan_miktar": round(remaining, 6),
            "onceki_tl": round(previous_value, 2), "bu_donem_tl": round(current_value, 2),
            "kumulatif_tl": round(cumulative_value, 2), "kalan_tl": round(remaining * price, 2),
            "gerceklesme_yuzde": round(cumulative / qty * 100, 4) if qty > 0 else 0.0,
            "durum": "Tamamlandı" if remaining <= 1e-9 else "Devam ediyor" if cumulative > 0 else "Başlamadı",
        })
    contract_amount = _num(settings_data.get("contract_amount")) or total_contract_value
    physical = weighted_done / weighted_total if weighted_total > 0 else 0.0
    financial = contract_amount * physical
    summary = {
        "sozlesme_bedeli_tl": round(contract_amount, 2),
        "kesif_toplam_tl": round(total_contract_value, 2),
        "onceki_is_tutari_tl": round(total_previous, 2),
        "bu_donem_is_tutari_tl": round(total_current, 2),
        "kumulatif_is_tutari_tl": round(total_cumulative, 2),
        "kalan_is_tutari_tl": round(max(contract_amount - financial, 0.0), 2),
        "fiziki_ilerleme_yuzde": round(physical * 100, 4),
        "finansal_ilerleme_tl": round(financial, 2),
        "kalemler": rows,
    }
    tree = _pursantaj_agaci(rows)
    summary["pursantaj_agaci"] = tree
    summary["pursantaj_ozeti"] = {
        "grup_sayisi": tree.get("grup_sayisi", 0),
        "maks_seviye": tree.get("maks_seviye", 0),
        "kok_sayisi": len(tree.get("children") or []),
    }
    # Vergi/kesinti özeti için mevcut keşif motorunu kullan.
    try:
        from .calculations.hakedis import EndeksKalemi, KesifKalemi, kesif as kesif_hesap

        kesif_items = [KesifKalemi(
            poz=row["poz"], aciklama=row["aciklama"], birim=row["birim"],
            miktar=row["miktar"], birim_fiyat_tl=row["birim_fiyat_tl"],
            onceki_miktar=row["onceki_miktar"], bu_donem_miktar=row["bu_donem_miktar"],
        ) for row in rows]
        extra = extra or {}
        endeksler = [EndeksKalemi(**item) if isinstance(item, dict) else item for item in (extra.get("endeksler") or [])]
        hesap = kesif_hesap(
            kalemler=kesif_items,
            kdv_yuzde=_num(settings_data.get("kdv_yuzde"), 20),
            tevkifat_yuzde=_num(settings_data.get("tevkifat_yuzde")),
            stopaj_yuzde=_num(settings_data.get("stopaj_yuzde")),
            teminat_yuzde=_num(settings_data.get("gecici_kabul_yuzde")),
            avans_kesinti_yuzde=_num(settings_data.get("avans_yuzde")),
            ceza_tl=_num(extra.get("ceza_tl")),
            fiyat_farki_tl=_num(extra.get("fiyat_farki_tl")),
            endeksler=endeksler,
            fiyat_farki_uygula=bool(extra.get("fiyat_farki_uygula")),
            b_katsayisi=_num(settings_data.get("b_katsayisi"), 1.0),
            hakedis_no=int(_num(extra.get("hakedis_no"), 1)),
            donem_tarihi=_text(extra.get("donem_tarihi")),
            sozlesme_bedeli_tl=contract_amount,
        )
        summary["hesap"] = hesap
        summary["net_odenecek_tl"] = hesap.get("net_odenecek_tl")
    except Exception as exc:
        summary["hesap_hatasi"] = str(exc)[:300]
    return summary



def realization(project: dict[str, Any], results: list[dict[str, Any]] | None = None, period_index: int | None = None) -> dict[str, Any]:
    items = project_items(project, results)
    saved = periods(project)
    if period_index is None:
        period_index = len(saved) - 1 if saved else -1
    if saved and 0 <= period_index < len(saved):
        period = saved[period_index]
        prior = _prior_cumulative(saved, period_index)
        current = {str(poz): _num(value) for poz, value in (period.get("miktarlar") or {}).items()}
        extra = {"hakedis_no": period.get("hakedis_no", period_index + 1), "donem_tarihi": period.get("tarih", ""), **period}
    else:
        period = None
        prior = {}
        current = {item["poz"]: item.get("bu_donem_miktar", 0.0) for item in items}
        extra = {}
    result = _calculate(project, items, prior, current, extra)
    result["donem"] = period
    result["donem_indeksi"] = period_index
    result["donemler"] = saved
    result["ayarlar"] = settings(project)
    return result


def save_period(project: dict[str, Any], body: dict[str, Any], results: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    items = project_items(project, results)
    if not items:
        raise ValueError("Hakediş için keşif kalemi bulunamadı. Önce keşif Excel'i içe aktarın veya keşif hesabını çalıştırın.")
    saved = list(periods(project))
    no = max(1, int(_num(body.get("hakedis_no"), len(saved) + 1)))
    donem = _text(body.get("donem")) or _text(body.get("tarih")) or date.today().isoformat()
    index = next((i for i, period in enumerate(saved) if int(_num(period.get("hakedis_no"), -1)) == no), None)
    prior = _prior_cumulative(saved, index if index is not None else len(saved))
    provided_qty = body.get("miktarlar") or {}
    provided_rate = body.get("oranlar") or {}
    current: dict[str, float] = {}
    for item in items:
        poz = item["poz"]
        if poz in provided_qty:
            current[poz] = max(0.0, _num(provided_qty[poz]))
        elif poz in provided_rate:
            target = item["miktar"] * max(0.0, min(100.0, _num(provided_rate[poz]))) / 100.0
            base_previous = prior.get(poz, item.get("onceki_miktar", 0.0))
            current[poz] = max(0.0, target - base_previous)
        else:
            current[poz] = max(0.0, item.get("bu_donem_miktar", 0.0))
    extra = {
        "hakedis_no": no, "donem_tarihi": donem, "ceza_tl": _num(body.get("ceza_tl")),
        "fiyat_farki_tl": _num(body.get("fiyat_farki_tl")), "endeksler": body.get("endeksler") or [],
        "fiyat_farki_uygula": bool(body.get("fiyat_farki_uygula")),
    }
    calculation = _calculate(project, items, prior, current, extra)
    period = {
        "id": (saved[index].get("id") if index is not None and saved[index].get("id") else uuid.uuid4().hex),
        "hakedis_no": no, "donem": donem, "tarih": donem, "notlar": _text(body.get("notlar")),
        "miktarlar": {key: round(value, 6) for key, value in current.items() if value},
        "oranlar": {poz: round(_num(value), 4) for poz, value in provided_rate.items()},
        "kalemler": calculation["kalemler"],
        "ozet": {key: value for key, value in calculation.items() if key != "kalemler"},
        "created": datetime.now().isoformat(timespec="seconds"),
    }
    if index is None:
        saved.append(period)
    else:
        saved[index] = period
    saved.sort(key=lambda item: (int(_num(item.get("hakedis_no"), 0)), _text(item.get("tarih"))))
    return {"donem": period, "donemler": saved, "ozet": period["ozet"]}


def delete_period(project: dict[str, Any], period_id: str) -> list[dict[str, Any]]:
    saved = [period for period in periods(project) if str(period.get("id")) != str(period_id)]
    if len(saved) == len(periods(project)):
        raise ValueError("Hakediş dönemi bulunamadı.")
    return saved


def to_kesif_input(project: dict[str, Any], period: dict[str, Any]) -> dict[str, Any]:
    settings_data = settings(project)
    return {
        "kalemler": [{key: item.get(key) for key in ("poz", "aciklama", "birim", "miktar", "birim_fiyat_tl", "onceki_miktar", "bu_donem_miktar")}
                     for item in period.get("kalemler", [])],
        "kdv_yuzde": settings_data.get("kdv_yuzde", 20), "tevkifat_yuzde": settings_data.get("tevkifat_yuzde", 0),
        "stopaj_yuzde": settings_data.get("stopaj_yuzde", 0), "teminat_yuzde": settings_data.get("gecici_kabul_yuzde", 0),
        "avans_kesinti_yuzde": settings_data.get("avans_yuzde", 0), "b_katsayisi": settings_data.get("b_katsayisi", 1),
        "hakedis_no": period.get("hakedis_no", 1), "donem_tarihi": period.get("tarih", ""),
        "sozlesme_bedeli_tl": settings_data.get("contract_amount", 0),
    }



def build_xlsx(project: dict[str, Any], results: list[dict[str, Any]] | None = None) -> bytes:
    """Proje, iş kalemleri, dönemler, gerçekleşmeler ve endeksleri tek kitaba yazar."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    settings_data = settings(project)
    implementation = realization(project, results)
    kunye = project.get("data", {}).get("kunye", {}) or {}

    ws = wb.active
    ws.title = "Proje"
    ws.append(["Alan", "Değer"])
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    project_rows = [
        ("İşin Adı", project.get("name")), ("Yüklenici", settings_data.get("yuklenici")),
        ("İdare", settings_data.get("idare")), ("Sözleşme Bedeli", settings_data.get("contract_amount")),
        ("İhale Tarihi", settings_data.get("ihale_tarihi")), ("Yer Teslim", settings_data.get("yer_teslim")),
        ("İş Süresi (Gün)", settings_data.get("is_suresi_gun")), ("KDV %", settings_data.get("kdv_yuzde")),
        ("Tevkifat %", settings_data.get("tevkifat_yuzde")), ("Stopaj %", settings_data.get("stopaj_yuzde")),
        ("Geçici Kabul %", settings_data.get("gecici_kabul_yuzde")), ("Ek Teminat %", settings_data.get("ek_teminat_yuzde")),
        ("Avans Kesintisi %", settings_data.get("avans_yuzde")), ("B Katsayısı", settings_data.get("b_katsayisi")),
        ("Müşavir", settings_data.get("musavir")), ("Müşavir Yetkilisi", settings_data.get("musavir_yetkili")),
        ("Yüklenici Yetkilisi", settings_data.get("yuklenici_yetkili")), ("Kontrol Amiri", settings_data.get("kontrol_amiri")),
        ("Proje Müdürü", settings_data.get("proje_muduru")), ("Şehir", kunye.get("sehir")),
        ("Ada / Parsel", kunye.get("ada_parsel")), ("Blok", kunye.get("blok")),
    ]
    for row in project_rows:
        ws.append(list(row))
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 55

    is_kalemleri = wb.create_sheet("Is_Kalemleri")
    headers = ["Poz", "Açıklama", "Birim", "Sözleşme Miktarı", "Birim Fiyat", "Keşif Tutarı",
               "Önceki Miktar", "Bu Dönem", "Kümülatif", "Kalan", "Gerçekleşme %", "Durum"]
    is_kalemleri.append(headers)
    for cell in is_kalemleri[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    for item in implementation.get("kalemler", []):
        is_kalemleri.append([
            item.get("poz"), item.get("aciklama"), item.get("birim"), item.get("miktar"), item.get("birim_fiyat_tl"),
            item.get("kesif_tl"), item.get("onceki_miktar"), item.get("bu_donem_miktar"), item.get("kumulatif_miktar"),
            item.get("kalan_miktar"), item.get("gerceklesme_yuzde"), item.get("durum"),
        ])
    for index, width in enumerate([12, 52, 9, 18, 15, 16, 15, 13, 14, 12, 15, 14], 1):
        is_kalemleri.column_dimensions[get_column_letter(index)].width = width
    is_kalemleri.freeze_panes = "A2"

    pursantaj = wb.create_sheet("Pursantaj")
    pursantaj.append(["Seviye", "Grup", "Sözleşme TL", "Bu Dönem TL", "Kümülatif TL", "Gerçekleşme %", "Ağırlık %", "Kalem"])
    for cell in pursantaj[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")

    def write_tree(node, indent=0):
        if node.get("seviye", 0) > 0:
            pursantaj.append([
                "  " * indent + str(node.get("seviye", "")), node.get("ad"), node.get("sozlesme_tl"),
                node.get("bu_donem_tl"), node.get("kumulatif_tl"), node.get("gerceklesme_yuzde"),
                node.get("agirlik_yuzde"), node.get("kalem_sayisi"),
            ])
        for child in node.get("children") or []:
            write_tree(child, indent + (1 if node.get("seviye", 0) > 0 else 0))

    if implementation.get("pursantaj_agaci"):
        write_tree(implementation["pursantaj_agaci"])
    for index, width in enumerate([9, 55, 18, 18, 18, 16, 14, 10], 1):
        pursantaj.column_dimensions[get_column_letter(index)].width = width



    donemler = wb.create_sheet("Donemler")
    donemler.append(["Hakediş No", "Dönem", "İmalat TL", "Fiyat Farkı TL", "Brüt TL", "KDV TL", "Kesinti TL", "Net TL"])
    for cell in donemler[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    for period in periods(project):
        ozet = period.get("ozet") or {}
        hesap = ozet.get("hesap") or {}
        donemler.append([
            period.get("hakedis_no"), period.get("tarih"), hesap.get("bu_donem_is_tutari_tl", ozet.get("bu_donem_is_tutari_tl")),
            hesap.get("fiyat_farki_tl", 0), hesap.get("brut_tl", 0), hesap.get("kdv_tl", 0),
            hesap.get("toplam_kesinti_tl", 0), hesap.get("net_odenecek_tl", 0),
        ])
    for index, width in enumerate([14, 16, 18, 18, 18, 14, 16, 18], 1):
        donemler.column_dimensions[get_column_letter(index)].width = width

    gercek = wb.create_sheet("Gerceklesmeler")
    gercek.append(["Hakediş No", "Dönem", "Poz", "Açıklama", "Bu Dönem Miktar", "Kümülatif Miktar", "Gerçekleşme %"])
    for cell in gercek[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    for period in periods(project):
        for item in period.get("kalemler", []):
            gercek.append([period.get("hakedis_no"), period.get("tarih"), item.get("poz"), item.get("aciklama"),
                           item.get("bu_donem_miktar"), item.get("kumulatif_miktar"), item.get("gerceklesme_yuzde")])
    for index, width in enumerate([14, 16, 12, 50, 18, 18, 16], 1):
        gercek.column_dimensions[get_column_letter(index)].width = width

    endeks = wb.create_sheet("Endeksler")
    endeks.append(["Dönem", "Bileşen", "Baz", "Güncel", "Planlanan", "Katsayı"])
    for cell in endeks[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    for row in project.get("data", {}).get("hakedis_endeksleri", []) or []:
        for ad, value in (row.get("bilesenler") or {}).items():
            endeks.append([row.get("donem", ""), ad, value.get("baz"), value.get("guncel"), value.get("planlanan"), value.get("katsayi")])
    for index, width in enumerate([16, 18, 14, 14, 16, 12], 1):
        endeks.column_dimensions[get_column_letter(index)].width = width

    ozet_sheet = wb.create_sheet("Ozet")
    ozet_sheet.append(["Gösterge", "Değer"])
    for cell in ozet_sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
    for key, label in [
        ("sozlesme_bedeli_tl", "Sözleşme Bedeli"), ("kesif_toplam_tl", "Keşif Toplamı"),
        ("onceki_is_tutari_tl", "Önceki İmalat"), ("bu_donem_is_tutari_tl", "Bu Dönem İmalat"),
        ("kumulatif_is_tutari_tl", "Kümülatif İmalat"), ("kalan_is_tutari_tl", "Kalan İş"),
        ("fiziki_ilerleme_yuzde", "Fiziki İlerleme %"), ("net_odenecek_tl", "Net Ödenecek"),
    ]:
        value = (implementation.get("hesap") or {}).get(key, implementation.get(key))
        ozet_sheet.append([label, value])
    ozet_sheet.column_dimensions["A"].width = 30
    ozet_sheet.column_dimensions["B"].width = 28

    stream = io.BytesIO()
    wb.save(stream)
    return stream.getvalue()

