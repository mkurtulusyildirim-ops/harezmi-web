# core/hakedis/calculations.py
from decimal import Decimal, ROUND_HALF_UP

PARA = Decimal("0.01")


def D(x) -> Decimal:
    if isinstance(x, Decimal):
        return x
    if x is None:
        return Decimal("0")
    return Decimal(str(x))


def yuvarla(x: Decimal) -> Decimal:
    return x.quantize(PARA, rounding=ROUND_HALF_UP)


def sayi_yaziyla(sayi_decimal) -> str:
    if not isinstance(sayi_decimal, Decimal):
        sayi_decimal = D(sayi_decimal)
    if sayi_decimal == 0:
        return "Sıfır Türk Lirası"
    birler = ["", "Bir", "İki", "Üç", "Dört", "Beş", "Altı", "Yedi", "Sekiz", "Dokuz"]
    onlar = ["", "On", "Yirmi", "Otuz", "Kırk", "Elli", "Altmış", "Yetmiş", "Seksen", "Doksan"]
    basamaklar = ["", "Bin", "Milyon", "Milyar", "Trilyon"]
    tam_kisim = int(sayi_decimal)
    kurus_kisim = int((sayi_decimal - Decimal(tam_kisim)) * 100)
    if tam_kisim == 0:
        tam_metin = "Sıfır"
    else:
        parcalar = []
        sayi_str = str(tam_kisim)
        gruplar = []
        while sayi_str:
            gruplar.append(sayi_str[-3:])
            sayi_str = sayi_str[:-3]
        for idx, grup in enumerate(gruplar):
            basamak = basamaklar[idx] if idx < len(basamaklar) else ""
            if grup == "000":
                continue
            g_str = grup.zfill(3)
            yuz, on, bir = int(g_str[0]), int(g_str[1]), int(g_str[2])
            grup_metin = ""
            if yuz > 0:
                grup_metin += "Yüz" if yuz == 1 else birler[yuz] + "Yüz"
            if on > 0:
                grup_metin += onlar[on]
            if bir > 0:
                grup_metin += birler[bir]
            if grup == "001" and basamak == "Bin":
                grup_metin = "Bin"
            elif grup_metin:
                grup_metin += basamak
            parcalar.append(grup_metin)
        tam_metin = "".join(reversed(parcalar))
    if kurus_kisim > 0:
        return f"{tam_metin} Türk Lirası {kurus_kisim} Kuruş"
    return f"{tam_metin} Türk Lirası"


def hesapla_fiziki_ilerleme(session, project_id, period_id, contract_amount):
    # Modeller yalnızca burada gerekir. Modül düzeyinde içe aktarma, PDF
    # üretimini masaüstü veritabanına bağlıyordu: ``database`` modülü import
    # anında passlib ister ve ``backend/hakedis_data.db`` dosyasını oluşturur.
    # Web imajında passlib yoktur ve uygulama dizini salt-okunurdur; bu yüzden
    # hakediş PDF motoru sessizce genel "canli" raporuna düşüyordu.
    from core.hakedis.database import ProgressEntry, WorkItem

    items = session.query(WorkItem).filter_by(project_id=project_id).all()
    if not items:
        return Decimal("0"), Decimal("0")
    by_id = {it.id: it for it in items}

    def ata_carpimi(item):
        carpim = D(item.alt_pursantaj)
        node = item
        while node.parent_id is not None and node.parent_id in by_id:
            parent = by_id[node.parent_id]
            carpim *= D(parent.grup_pursantaj)
            node = parent
        return carpim

    item_level_items = [it for it in items if it.level == "item"]
    if not item_level_items:
        return Decimal("0"), Decimal("0")

    agirliklar = {it.id: ata_carpimi(it) for it in item_level_items}
    toplam_agirlik = sum(agirliklar.values(), Decimal("0"))
    if toplam_agirlik == 0:
        return Decimal("0"), Decimal("0")

    progress_entries = session.query(ProgressEntry).filter_by(period_id=period_id).all()
    progress_dict = {p.work_item_id: D(p.gerceklesme_orani) for p in progress_entries}

    toplam_ilerleme = Decimal("0")
    for it in item_level_items:
        gerceklesme = progress_dict.get(it.id, Decimal("0"))
        agirlik = agirliklar[it.id] / toplam_agirlik
        toplam_ilerleme += agirlik * gerceklesme

    toplam_ilerleme = yuvarla(toplam_ilerleme * Decimal("10000")) / Decimal("10000")
    is_tutari = yuvarla(D(contract_amount) * toplam_ilerleme)
    return toplam_ilerleme, is_tutari


def hesapla_fiyat_farki(work_done, base_idx, current_idx, planned_idx, katsayilar, b_katsayisi):
    def pn_hesapla(idx):
        toplam = Decimal("0")
        harfler = ["a", "b1", "b2", "b3", "b5", "b6"]
        eslesme = {"a": "labor", "b1": "cement", "b2": "steel",
                   "b3": "fuel", "b5": "timber", "b6": "other"}
        for k in harfler:
            if k in katsayilar:
                e = eslesme[k]
                if e in idx and base_idx[e] != 0:
                    toplam += D(katsayilar[k]) * (D(idx[e]) / D(base_idx[e]))
        if "c" in katsayilar and "equipment" in idx and base_idx["equipment"] != 0:
            toplam += D(katsayilar["c"]) * (D(idx["equipment"]) / D(base_idx["equipment"]))
        return toplam

    pn_current = pn_hesapla(current_idx)
    pn_planned = pn_hesapla(planned_idx)
    pn_eff = min(pn_current, pn_planned)
    price_diff = D(work_done) * D(b_katsayisi) * (pn_eff - Decimal("1"))
    return yuvarla(max(price_diff, Decimal("0")))


def ozet_hesapla(project, work_done, price_diff, penalty=Decimal("0"), advance_balance=Decimal("0")):
    work_done = D(work_done)
    price_diff = D(price_diff)
    penalty = D(penalty)
    gross = yuvarla(work_done + price_diff)
    vat = yuvarla(gross * D(project.kdv_orani))
    vat_withholding = yuvarla(vat * D(project.tevkifat_orani))
    stamp_tax = yuvarla(gross * D(project.stopaj_orani))
    provisional_acceptance = yuvarla(gross * D(project.gecici_kabul_orani))
    extra_collateral = yuvarla(gross * D(project.ek_teminat_orani))
    advance_deduction = yuvarla(gross * D(project.avans_kesinti_orani))
    total_deductions = yuvarla(
        stamp_tax + vat_withholding + provisional_acceptance
        + extra_collateral + advance_deduction + penalty
    )
    net_payable = yuvarla(gross + vat - total_deductions)
    return {
        "work_done": work_done, "price_diff": price_diff, "gross": gross,
        "vat": vat, "vat_withholding": vat_withholding, "stamp_tax": stamp_tax,
        "provisional_acceptance": provisional_acceptance,
        "extra_collateral": extra_collateral,
        "advance_deduction": advance_deduction, "penalty": penalty,
        "total_deductions": total_deductions, "net_payable": net_payable,
    }