from functools import wraps
from flask import request
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from app.security.exceptions import AppError

MISAFIR = 'misafir'
RESEPSIYON = 'resepsiyon'
YONETICI = 'yönetici'
PERSONEL_ROLLERI = (RESEPSIYON, YONETICI)


def mevcut_kullanici():
    claims = get_jwt()
    return {
        "kullanici_id": int(get_jwt_identity()),
        "kullanici_adi": claims.get("kullanici_adi"),
        "rol": claims.get("rol"),
        "misafir_id": claims.get("misafir_id"),
        "personel_id": claims.get("personel_id"),
    }


def personel_mi(kullanici):
    return kullanici.get("rol") in PERSONEL_ROLLERI


def role_required(*izinli_roller):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            if izinli_roller:
                rol = get_jwt().get("rol")
                if rol not in izinli_roller:
                    raise AppError("Bu işlem için yetkiniz yok.", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator