"""Etkileşimli 3B kanal sahnesi ve akış dinamiği verisi.

Sahne yalnızca kayıtlı hesap girdisi ve sonucundan türetilir. Düğüm
koordinatları kayıtlıysa bunlar kullanılır; kayıtlı değilse kanal bağlantı
sırasına göre şematik bir yerleşim üretilir. Fan karakteristiği yaklaşık bir
eğridir; üretici kataloğu veya seçim tablosu yerine geçmez.
"""
from __future__ import annotations

import math

# Masaüstü kanal 3B görünümüyle aynı hız skalası (m/s).
HIZ_RENKLERI = ((1.5, '#1e3a8a'), (2.5, '#2563eb'), (4.5, '#16a34a'),
                (6.0, '#eab308'), (8.0, '#f97316'))
HIZ_RENGI_VARSAYILAN = '#dc2626'
FAN_EGRISI_KAPANMA_ORANI = 1.2   # Kapalı debi basıncı = 1,2 × seçim basıncı (yaklaşık)


def hiz_rengi(hiz: float) -> str:
    """Kanal hızını masaüstü renk skalasına eşler."""
    for limit, renk in HIZ_RENKLERI:
        if hiz < limit:
            return renk
    return HIZ_RENGI_VARSAYILAN


def _sayi(deger, varsayilan: float = 0.0) -> float:
    try:
        sayi = float(deger)
    except (TypeError, ValueError):
        return varsayilan
    return sayi if math.isfinite(sayi) else varsayilan


def _kesit(segment: dict) -> dict:
    cap = _sayi(segment.get('cap_mm'))
    en = _sayi(segment.get('en_mm'))
    boy = _sayi(segment.get('boy_mm'))
    tip = 'yuvarlak' if str(segment.get('kesit_tipi') or '').lower().startswith('yuv') else 'dikdortgen'
    if tip == 'yuvarlak' and cap <= 0 and en > 0 and boy > 0:
        tip = 'dikdortgen'
    if tip == 'dikdortgen' and (en <= 0 or boy <= 0) and cap > 0:
        tip = 'yuvarlak'
    if tip == 'yuvarlak':
        alan = math.pi * (cap / 1000.0) ** 2 / 4.0 if cap > 0 else 0.0
        etiket = f'Ø{cap:g} mm' if cap > 0 else 'Kesit tanımsız'
    else:
        alan = (en / 1000.0) * (boy / 1000.0) if en > 0 and boy > 0 else 0.0
        etiket = f'{en:g}×{boy:g} mm' if en > 0 and boy > 0 else 'Kesit tanımsız'
    return dict(tip=tip, cap_mm=cap, en_mm=en, boy_mm=boy,
                alan_m2=round(alan, 6), etiket=etiket)


def _ebeveynler(segmentler: list[dict]) -> dict[int, int | None]:
    """Bölüm numaralarını doğrular ve kaynak bölüm haritasını üretir."""
    ebeveyn: dict[int, int | None] = {}
    for i, segment in enumerate(segmentler):
        no = int(_sayi(segment.get('no'), i + 1))
        kaynak = segment.get('dal_kaynagi')
        if kaynak is None and i:
            kaynak = int(_sayi(segmentler[i - 1].get('no'), i))
        ebeveyn[no] = int(kaynak) if kaynak is not None else None
    if len(ebeveyn) != len(segmentler):
        raise ValueError('Kanal bölüm numaraları benzersiz olmalıdır.')
    for no, kaynak in ebeveyn.items():
        if kaynak is not None and kaynak not in ebeveyn:
            raise ValueError(f'B{no}: kaynak bölüm bulunamadı.')
        gorulen: set[int] = set()
        dugum = no
        while dugum is not None:
            if dugum in gorulen:
                raise ValueError('Kanal ağı döngü içeriyor.')
            gorulen.add(dugum)
            dugum = ebeveyn.get(dugum)
    return ebeveyn


def _yerlesim(segmentler: list[dict], kayitli: dict) -> tuple[dict, dict, bool]:
    """Kayıtlı koordinatları kullanır; eksikse şematik yerleşim tamamlar."""
    ebeveyn = _ebeveynler(segmentler)
    kayitli = {k: v for k, v in (kayitli or {}).items() if isinstance(v, dict)}
    gercek = any(abs(_sayi(n.get('x'))) > 1e-9 or abs(_sayi(n.get('y'))) > 1e-9 for n in kayitli.values())
    dugumler: dict[str, dict] = {}
    kok = kayitli.get('R') or {}
    dugumler['R'] = dict(id='R', x=_sayi(kok.get('x')) if gercek else 0.0,
                         y=_sayi(kok.get('y')) if gercek else 0.0,
                         z=_sayi(kok.get('z')) if gercek else 0.0)
    numarali = {int(_sayi(s.get('no'), i + 1)): s for i, s in enumerate(segmentler)}
    cocuk: dict[int | None, int] = {}

    def yerlestir(no: int) -> dict:
        dugum_id = f'D{no}'
        if dugum_id in dugumler:
            return dugumler[dugum_id]
        segment = numarali[no]
        kaynak = ebeveyn[no]
        baslangic = dugumler['R'] if kaynak is None else yerlestir(kaynak)
        dal = cocuk.get(kaynak, 0)
        cocuk[kaynak] = dal + 1
        kayit = kayitli.get(dugum_id)
        if gercek and kayit:
            x, y, z = _sayi(kayit.get('x')), _sayi(kayit.get('y')), _sayi(kayit.get('z'))
        else:
            x = baslangic['x'] + _sayi(segment.get('uzunluk_m'), 1.0)
            y = baslangic['y'] + (dal * 3.0 if kaynak is not None else 0.0)
            z = _sayi(segment.get('z_bitis_m'), baslangic['z'])
        dugumler[dugum_id] = dict(id=dugum_id, x=round(x, 4), y=round(y, 4), z=round(z, 4))
        return dugumler[dugum_id]

    for no in numarali:
        yerlestir(no)
    return dugumler, ebeveyn, gercek


def _segment_kayitlari(segmentler: list[dict], dugumler: dict, ebeveyn: dict) -> list[dict]:
    """Her kanal bölümü için çizim ve seçim verisini üretir."""
    kayitlar: list[dict] = []
    for i, segment in enumerate(segmentler):
        no = int(_sayi(segment.get('no'), i + 1))
        kaynak = ebeveyn[no]
        a_id = 'R' if kaynak is None else f'D{kaynak}'
        b_id = f'D{no}'
        a, b = dugumler[a_id], dugumler[b_id]
        kesit = _kesit(segment)
        debi = _sayi(segment.get('debi_m3h'))
        hiz = _sayi(segment.get('hesap_hiz'))
        if hiz <= 0 and kesit['alan_m2'] > 0:
            hiz = (debi / 3600.0) / kesit['alan_m2']
        dp_surtunme = _sayi(segment.get('deltaP_surt'))
        dp_fitting = _sayi(segment.get('deltaP_fit'))
        a3 = [a['x'], a['y'], a['z']]
        b3 = [b['x'], b['y'], b['z']]
        uzunluk = _sayi(segment.get('uzunluk_m'))
        fittings = [f for f in (segment.get('fittings') or []) if isinstance(f, dict)]
        menfez = segment.get('menfez') if isinstance(segment.get('menfez'), dict) else None
        kayitlar.append(dict(
            no=no, baslangic_dugumu=a_id, bitis_dugumu=b_id, a=a3, b=b3,
            uzunluk_m=round(uzunluk, 3), geometri_m=round(math.dist(a3, b3), 3),
            debi_m3h=round(debi, 2), hiz_ms=round(hiz, 3),
            dp_surtr_pa=round(dp_surtunme, 2), dp_fit_pa=round(dp_fitting, 2),
            dp_pa=round(dp_surtunme + dp_fitting, 2),
            ses_db=round(_sayi(segment.get('ses_seviyesi_db')), 1),
            kesit=kesit, renk=hiz_rengi(hiz),
            dal_kaynagi=kaynak,
            fittings=[dict(tip=str(f.get('tip', '')), adet=int(_sayi(f.get('adet'), 1))) for f in fittings],
            menfez=dict(tip=str(menfez.get('tip', '')), adet=int(_sayi(menfez.get('adet'), 1)),
                        debi_m3h=round(_sayi(menfez.get('debi_m3h')), 2)) if menfez else None,
            etiket=f"B{no} · {debi:.0f} m³/h · {hiz:.2f} m/s · {kesit['etiket']}",
        ))
    return kayitlar


def _kritik_hat(kayitlar: list[dict], ebeveyn: dict) -> dict:
    """En yüksek toplam kayba sahip hattı ve birikimli basıncı belirler."""
    by_no = {k['no']: k for k in kayitlar}
    basinc: dict[int, float] = {}
    uzunluk: dict[int, float] = {}

    def biriktir(no: int) -> None:
        if no in basinc:
            return
        kaynak = ebeveyn.get(no)
        if kaynak is None:
            ebeveyn_basinc = ebeveyn_uzunluk = 0.0
        else:
            biriktir(kaynak)
            ebeveyn_basinc = basinc[kaynak]
            ebeveyn_uzunluk = uzunluk[kaynak]
        basinc[no] = ebeveyn_basinc + by_no[no]['dp_pa']
        uzunluk[no] = ebeveyn_uzunluk + by_no[no]['uzunluk_m']

    for no in by_no:
        biriktir(no)
    if not basinc:
        return dict(segmentler=[], etiketler=[], birikimli_pa=[], toplam_pa=0.0, toplam_uzunluk_m=0.0)
    kritik = max(basinc, key=lambda n: (basinc[n], uzunluk[n]))
    yol: list[int] = []
    dugum = kritik
    while dugum is not None:
        yol.append(dugum)
        dugum = ebeveyn.get(dugum)
    yol.reverse()
    return dict(
        segmentler=yol,
        etiketler=[f"B{no}" for no in yol],
        birikimli_pa=[round(basinc[no], 2) for no in yol],
        toplam_pa=round(basinc[kritik], 2),
        toplam_uzunluk_m=round(uzunluk[kritik], 2),
    )


def _egriler(kayitlar: list[dict], result: dict) -> dict:
    """Sistem karakteristiği, yaklaşık fan eğrisi ve eğri kesişimi."""
    secim = result.get('fan_secimi') if isinstance(result.get('fan_secimi'), dict) else {}
    op_q = _sayi(result.get('fan_debisi_m3h'))
    op_p = (_sayi(result.get('toplam_emniyetli_pa')) or _sayi(result.get('toplam_ham_pa'))
            or _sayi(result.get('esp_pa')))
    secim_q = _sayi(secim.get('debi_m3h')) or op_q
    secim_p = _sayi(secim.get('basinc_pa')) or op_p
    en_buyuk_debi = max([_sayi(k['debi_m3h']) for k in kayitlar] + [op_q, secim_q, 1.0])
    q_ust = max(en_buyuk_debi * 1.35, op_q * 1.35, 1.0)
    adim = q_ust / 24.0
    qs = [round(i * adim, 1) for i in range(25)]
    k_sistem = op_p / (op_q ** 2) if op_q and op_p else 0.0
    sistem = [round(k_sistem * q * q, 2) for q in qs]
    p0 = FAN_EGRISI_KAPANMA_ORANI * secim_p
    oran = 1.0 - (secim_p / p0 if p0 else 0.0)
    kapanma_q = secim_q / math.sqrt(oran) if secim_q and oran > 0 else 0.0
    k_fan = (p0 / (kapanma_q ** 2)) if kapanma_q else 0.0
    fan = [round(p0 * (1.0 - (q / kapanma_q) ** 2), 2) if kapanma_q and q <= kapanma_q else 0.0
           for q in qs]
    kesisim_q = math.sqrt(p0 / (k_sistem + k_fan)) if k_sistem + k_fan > 0 else 0.0
    kesisim_p = k_sistem * kesisim_q ** 2
    return dict(
        q=qs, sistem=sistem, fan=fan,
        calisma_noktasi=dict(debi_m3h=round(op_q, 1), basinc_pa=round(op_p, 2)),
        secim_noktasi=dict(debi_m3h=round(secim_q, 1), basinc_pa=round(secim_p, 2)),
        kesisim=dict(debi_m3h=round(kesisim_q, 1), basinc_pa=round(kesisim_p, 2)),
        yaklasik=True,
    )


def duct_scene(record: dict) -> dict:
    """Kayıtlı hesaptan 3B sahne, akış dinamiği ve grafik verisi üretir."""
    if not isinstance(record, dict):
        raise ValueError('Hesap kaydı okunamadı.')
    result = record.get('result') if isinstance(record.get('result'), dict) else {}
    inputs = record.get('input') if isinstance(record.get('input'), dict) else {}
    sistem = result.get('sistem') if isinstance(result.get('sistem'), dict) else {}
    girdi_sistem = inputs.get('sistem') if isinstance(inputs.get('sistem'), dict) else {}
    segmentler = result.get('kanal_bolumleri') or sistem.get('segmentler') or girdi_sistem.get('segmentler') or []
    segmentler = [row for row in segmentler if isinstance(row, dict)]
    if not segmentler:
        raise ValueError('Kayıtta kanal bölümü yok; hesabı yeniden çalıştırın.')
    dugumler, ebeveyn, gercek = _yerlesim(segmentler, sistem.get('dugumler') or girdi_sistem.get('dugumler') or {})
    kayitlar = _segment_kayitlari(segmentler, dugumler, ebeveyn)
    kritik = _kritik_hat(kayitlar, ebeveyn)
    egriler = _egriler(kayitlar, result)
    secim = result.get('fan_secimi') if isinstance(result.get('fan_secimi'), dict) else {}
    toplamlar = dict(
        toplam_ham_pa=round(_sayi(result.get('toplam_ham_pa')), 2),
        toplam_emniyetli_pa=round(_sayi(result.get('toplam_emniyetli_pa')), 2),
        surtunme_pa=round(_sayi(result.get('toplam_surtunme_pa')), 2),
        fitting_pa=round(_sayi(result.get('toplam_fitting_pa')), 2),
        cihaz_pa=round(_sayi(result.get('toplam_cihaz_pa')), 2),
        menfez_pa=round(_sayi(result.get('toplam_menfez_pa')), 2),
        fleks_pa=round(_sayi(result.get('toplam_fleks_pa')), 2),
        sac_kg=round(_sayi(result.get('toplam_sac_agirligi_kg')), 2),
        yalitim_m2=round(_sayi(result.get('toplam_yalitim_m2')), 2),
        ses_db=round(_sayi(result.get('ses_seviyesi_db')), 1),
        kanal_uzunlugu_m=round(sum(k['uzunluk_m'] for k in kayitlar), 2),
    )
    fan = dict(
        debi_m3h=egriler['calisma_noktasi']['debi_m3h'],
        basinc_pa=egriler['calisma_noktasi']['basinc_pa'],
        guc_kw=round(_sayi(result.get('fan_gucu_kw')), 3),
        verim=round(_sayi(result.get('fan_verim')), 3),
        tip=str(secim.get('tip', '')), motor_kw=round(_sayi(secim.get('motor_gucu_kw')), 3),
        ses_db=round(_sayi(secim.get('ses_db')), 1),
        aciklama=str(secim.get('aciklama', '')),
    )
    uyarilar = [str(x) for x in (result.get('uyarilar') or []) if str(x).strip()]
    notlar = ['Fan karakteristiği yaklaşık eğridir; üretici kataloğu veya seçim tablosu yerine geçmez.',
              'Kanal gövdeleri okunabilirlik için görsel olarak kalınlaştırılır; ölçü için etiketlerdeki kesit değerleri kullanılmalıdır.']
    if not gercek:
        notlar.append('Kayıtlı X/Y/Z koordinatı bulunmadığı için kanal ağı şematik yerleşimle çizilir.')
    grafikler = [
        dict(title='Akış dinamiği · sistem ve fan karakteristiği', unit='Pa', kind='line',
             labels=egriler['q'],
             series=[dict(label='Sistem karakteristiği', data=egriler['sistem']),
                     dict(label='Fan karakteristiği (yaklaşık)', data=egriler['fan'])]),
        dict(title='Bölüm bazlı kanal hızı', unit='m/s', kind='bar',
             labels=[f"B{k['no']}" for k in kayitlar],
             series=[dict(label='Hız', data=[k['hiz_ms'] for k in kayitlar])]),
        dict(title='Kritik hat · birikimli basınç kaybı', unit='Pa', kind='line',
             labels=kritik['etiketler'], series=[dict(label='Birikimli kayıp', data=kritik['birikimli_pa'])]),
        dict(title='Bölüm bazlı debi dağılımı', unit='m³/h', kind='bar',
             labels=[f"B{k['no']}" for k in kayitlar],
             series=[dict(label='Debi', data=[k['debi_m3h'] for k in kayitlar])]),
    ]
    return dict(ok=True, module=record.get('module', ''), label=record.get('label', ''),
                layout='saved' if gercek else 'schematic',
                nodes=dugumler, segments=kayitlar,
                totals=toplamlar, fan=fan, curves=egriler, critical_path=kritik,
                charts=grafikler, notes=notlar, warnings=uyarilar)


