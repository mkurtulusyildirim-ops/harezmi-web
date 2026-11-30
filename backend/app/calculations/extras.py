from .hakedis import EndeksKalemi,KesifKalemi,kesif,money

def enerji(isitma_yuku_kw:float=25,sogutma_yuku_kw:float=15,isitma_saat:float=1800,sogutma_saat:float=1000,
           kazan_verim:float=.9,cop:float=3.5,eer:float=3,elektrik_tl_kwh:float=4,gaz_tl_kwh:float=1.5,
           bina_alani_m2:float=0,gaz_ust_isil_kwh_m3:float=9.6,
           elektrik_emisyon_kg_kwh:float=.44,gaz_emisyon_kg_kwh:float=.20,
           birincil_enerji_elektrik:float=2.5,birincil_enerji_gaz:float=1.1):
    if min(kazan_verim,cop,eer)<=0:raise ValueError('Verim, COP ve EER pozitif olmalıdır.')
    if min(isitma_yuku_kw,sogutma_yuku_kw,isitma_saat,sogutma_saat) < 0 or gaz_ust_isil_kwh_m3 <= 0:
        raise ValueError('Yük ve saatler negatif olamaz; gaz ısıl değeri pozitif olmalıdır.')
    qh=isitma_yuku_kw*isitma_saat
    qc=sogutma_yuku_kw*sogutma_saat
    gaz_kwh=qh/kazan_verim
    isi_pompasi_kwh=qh/cop
    sogutma_kwh=qc/eer
    # Aylık dağılım, yıllık toplamı koruyan mevsimsel ağırlıklarla üretilir.
    heat_w=[1.60,1.45,1.10,.65,.25,0,0,0,0,.35,.95,1.45]
    cool_w=[0,0,0,0,.25,.85,1.55,1.60,1.05,.35,0,0]
    heat_sum=sum(heat_w);cool_sum=sum(cool_w)
    aylik_isitma=[round(qh*(w/heat_sum),2) for w in heat_w]
    aylik_sogutma=[round(qc*(w/cool_sum),2) for w in cool_w]
    kazan_tl=gaz_kwh*gaz_tl_kwh
    isi_pompasi_tl=isi_pompasi_kwh*elektrik_tl_kwh
    sogutma_tl=sogutma_kwh*elektrik_tl_kwh
    co2_kg=gaz_kwh*gaz_emisyon_kg_kwh + (sogutma_kwh+isi_pompasi_kwh)*elektrik_emisyon_kg_kwh
    birincil_enerji=gaz_kwh*birincil_enerji_gaz + (sogutma_kwh+isi_pompasi_kwh)*birincil_enerji_elektrik
    return dict(
        yillik_isitma_kwh=qh,yillik_sogutma_kwh=qc,kazan_yakit_kwh=gaz_kwh,
        kazan_yakit_m3=gaz_kwh/gaz_ust_isil_kwh_m3,
        isi_pompasi_elektrik_kwh=isi_pompasi_kwh,sogutma_elektrik_kwh=sogutma_kwh,
        kazan_yillik_tl=kazan_tl,isi_pompasi_yillik_tl=isi_pompasi_tl,sogutma_yillik_tl=sogutma_tl,
        yillik_toplam_tl=kazan_tl+isi_pompasi_tl+sogutma_tl,
        aylik_isitma_kwh=aylik_isitma,aylik_sogutma_kwh=aylik_sogutma,
        co2_kg=round(co2_kg,2),birincil_enerji_kwh=round(birincil_enerji,2),
        ozgul_isitma_kwh_m2=round(qh/bina_alani_m2,2) if bina_alani_m2>0 else None,
        ozgul_toplam_kwh_m2=round((qh+qc)/bina_alani_m2,2) if bina_alani_m2>0 else None,
        yontem='Eşdeğer tam yük saatleri ve mevsimsel aylık dağılım ile yaklaşık yıllık enerji; saatlik bina simülasyonu değildir.')
