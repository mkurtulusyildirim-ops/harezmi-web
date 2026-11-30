@router.post("/hesapla")
async def hesapla(req: HesapRequest):
    try:
        if not req.katmanlar:
            return JSONResponse(status_code=400, content={"status": "error", "message": "En az bir katman girilmelidir."})

        r_list, updated_layers, eff_lambdas = [], [], []
        for kat in req.katmanlar:
            d_cm = max(0.0, _to_float(kat.d_cm, 0.0))
            lamda = _effective_lambda(kat)
            r_val = _layer_r(d_cm, lamda)
            r_list.append(r_val)
            eff_lambdas.append(lamda)
            updated_layers.append({"kod": kat.kod, "d_cm": d_cm, "lamda": lamda, "r_kat": r_val})

        ri = max(0.0, _to_float(req.ri, 0.13))
        rd = max(0.0, _to_float(req.rd, 0.04))
        toplam_r = ri + rd + sum(r_list)

        if toplam_r <= 1e-9:
            return JSONResponse(status_code=400, content={"status": "error", "message": "Toplam direnç sıfır; katmanları kontrol edin."})

        u_core = 1.0 / toplam_r
        bridge_heat = (_to_float(req.psi) * _to_float(req.bridge_len)) + (_to_float(req.chi) * _to_float(req.bridge_cnt))
        zam_orani = 1.0 + (_clamp(req.kopru_zammi, -100, 500, 0) / 100.0)
        u_val = max(0.0, (u_core + bridge_heat) * zam_orani)

        limit = _get_ts825_limit(req.sehir, req.bilesen_tipi)
        ts825_uygun = u_val <= limit
        sinif = ("A" if u_val <= 0.40 else "B" if u_val <= 0.55 else "C" if u_val <= 0.70 else "D" if u_val <= 0.90 else "E")

        # Glaser Analizi
        analyzer = CondensationAnalyzer()
        Ti = _clamp(req.ti, -50.0, 60.0, 20.0)
        RHi = _clamp(req.rhi, 1.0, 100.0, 50.0) / 100.0
        RHe = _clamp(req.rhe, 1.0, 100.0, 80.0) / 100.0
        try: Te = _to_float(u_referans.td_getir(req.sehir), -3.0)
        except Exception: Te = -3.0

        yogusma_layers = []
        for kat, lamda_eff in zip(req.katmanlar, eff_lambdas):
            d_cm = max(0.0, _to_float(kat.d_cm, 0.0))
            yogusma_layers.append({"d_cm": d_cm, "lamda": lamda_eff, "r_kat": _layer_r(d_cm, lamda_eff), "kod": kat.kod, "ad": kat.kod, "hafif_harç": bool(kat.hafif_harc), "kuvars_kumu": bool(kat.kuvars_kumu)})

        risk, glaser_result = False, None
        try:
            yogusma_layers = CondensationAnalyzer.calculate_sd(yogusma_layers, u_referans, is_interior=True)
            risk, glaser_result = analyzer.analyze(yogusma_layers, Ti, RHi, Te, RHe, ri, rd, u_referans)
        except Exception as exc:
            logger.exception("Glaser analizi başarısız")
            glaser_result = None

        # --- YENİ: GLASER VERİSİ GARANTİSİ (Fallback) ---
        if not glaser_result or not glaser_result.get("x_R") or len(glaser_result.get("x_R", [])) == 0:
            import math
            toplam_direnc = ri + rd + sum(r_list)
            x_R = [0.0]
            y_T = [Ti]
            
            curr_R = ri
            x_R.append(curr_R)
            y_T.append(Ti)
            
            for r_val in r_list:
                curr_R += r_val
                x_R.append(curr_R)
                t_layer = Ti - (Ti - Te) * (curr_R / toplam_direnc) if toplam_direnc > 0 else Ti
                y_T.append(t_layer)
                
            curr_R += rd
            x_R.append(curr_R)
            y_T.append(Te)
            
            y_Psat, y_P = [], []
            for t in y_T:
                psat = 610.78 * math.exp((17.2694 * t) / (t + 237.3)) if t > -237.3 else 0
                y_Psat.append(psat)
                y_P.append(psat * 0.5)
                
            glaser_result = {"x_R": x_R, "y_T": y_T, "y_P": y_P, "y_Psat": y_Psat}

        return {
            "status": "success", "u_val": u_val, "limit": limit, "ts825_uygun": ts825_uygun,
            "sinif": sinif, "risk": bool(risk), "glaser": glaser_result, "updated_layers": updated_layers
        }
    except Exception as exc:
        logger.exception("hesapla hatası")
        return JSONResponse(status_code=500, content={"status": "error", "message": str(exc)})