"""Fail-closed, server-side pilot access. Local development remains available."""
import os
from fastapi import HTTPException

def enabled():
    return os.getenv('HAREZMI_MODE','local')=='production'

def allowed_modules():
    from . import admin
    return admin.effective_modules()-SAFETY_HOLDS

SAFETY_HOLDS={'havuz_motoru-havuz_kimyasal_hesapla'}

def require_module(key):
    if enabled() and key in SAFETY_HOLDS:
        raise HTTPException(403,detail={'code':'engineering_validation_pending','message':'Chemical dosing engine is under independent validation; use only verified product-label dose conversion in the public pilot.'})
    if enabled() and key not in allowed_modules():
        raise HTTPException(403,detail={'code':'pilot_module_closed','message':'This module is not approved for the limited pilot.'})

def approved_user(user):
    if user in {x.strip() for x in os.getenv('MEK_PILOT_USERS','').split(',') if x.strip()}:return True
    from . import admin
    return user in admin.approved_users()
