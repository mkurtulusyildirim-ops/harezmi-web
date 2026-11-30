"""Fail-closed, server-side access. Local development remains available.

Üretimde iki mod vardır (``admin.access_mode``):

- ``pilot`` (varsayılan): yalnızca ``MEK_PILOT_USERS`` veya panelden onaylanan
  kullanıcılar girer.
- ``open``: resmî site herkese ücretsiz planla açıktır; onay aranmaz.

``MEK_ADMIN_USERS`` listesindeki kimlikler ve tüm modüller her iki modda da
muaftır; yönetici girişi mutlaktır.
"""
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

def access_mode():
    from . import admin
    return admin.access_mode()

def approved_user(user):
    from . import admin
    if admin.is_admin_identity(user):return True
    if user in {x.strip() for x in os.getenv('MEK_PILOT_USERS','').split(',') if x.strip()}:return True
    if admin.access_mode()=='open':return True
    return user in admin.approved_users()
