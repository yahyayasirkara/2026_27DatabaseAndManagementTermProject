"""İstek gövdesi okuma ve girdi doğrulama yardımcıları. Tüm hatalar AppError(400) olarak fırlatılır."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from flask import request
from app.security.exceptions import AppError

EPOSTA_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
TELEFON_RE = re.compile(r"^\+?[0-9][0-9 ()\-]{6,19}$")
TC_PASAPORT_RE = re.compile(r"^[A-Za-z0-9]{5,20}$")
KULLANICI_ADI_RE = re.compile(r"^[A-Za-z0-9_.\-]{3,50}$")
MAX_TUTAR = Decimal("99999999.99")


def json_al(zorunlu=()):
    """İstek gövdesini JSON nesnesi olarak döndürür; geçersizse veya zorunlu alan eksikse 400 fırlatır."""
    veri = request.get_json(silent=True)
    if not isinstance(veri, dict):
        raise AppError("İstek gövdesi geçerli bir JSON nesnesi olmalıdır.", 400)
    eksik = [a for a in zorunlu if veri.get(a) is None or (isinstance(veri.get(a), str) and not veri[a].strip())]
    if eksik:
        raise AppError("Zorunlu alanlar eksik: " + ", ".join(eksik), 400)
    return veri


def json_opsiyonel():
    """Gövde isteğe bağlı olan endpoint'ler için: gövde yoksa {} döner, JSON nesnesi değilse 400 fırlatır."""
    if not request.get_data(cache=True):
        return {}
    return json_al()


def metin(deger, alan, maks_uzunluk, min_uzunluk=1):
    if not isinstance(deger, str):
        raise AppError(f"'{alan}' metin olmalıdır.", 400)
    deger = deger.strip()
    if len(deger) < min_uzunluk:
        raise AppError(f"'{alan}' en az {min_uzunluk} karakter olmalıdır.", 400)
    if len(deger) > maks_uzunluk:
        raise AppError(f"'{alan}' en fazla {maks_uzunluk} karakter olabilir.", 400)
    return deger


def tam_sayi(deger, alan, minimum=None, maksimum=None):
    if isinstance(deger, bool):
        raise AppError(f"'{alan}' tam sayı olmalıdır.", 400)
    try:
        if isinstance(deger, float):
            if not deger.is_integer():
                raise ValueError
            sayi = int(deger)
        else:
            sayi = int(str(deger).strip())
    except (ValueError, TypeError):
        raise AppError(f"'{alan}' tam sayı olmalıdır.", 400)
    if minimum is not None and sayi < minimum:
        raise AppError(f"'{alan}' en az {minimum} olmalıdır.", 400)
    if maksimum is not None and sayi > maksimum:
        raise AppError(f"'{alan}' en fazla {maksimum} olabilir.", 400)
    return sayi


def ondalik(deger, alan, minimum=Decimal("0"), kesin_pozitif=False):
    """Para tutarı: en fazla 2 ondalık basamak, sonlu ve makul büyüklükte olmalıdır."""
    if isinstance(deger, bool):
        raise AppError(f"'{alan}' sayı olmalıdır.", 400)
    try:
        sayi = Decimal(str(deger).strip())
    except (InvalidOperation, ValueError):
        raise AppError(f"'{alan}' sayı olmalıdır.", 400)
    if not sayi.is_finite():
        raise AppError(f"'{alan}' geçerli bir sayı olmalıdır.", 400)
    if kesin_pozitif and sayi <= 0:
        raise AppError(f"'{alan}' 0'dan büyük olmalıdır.", 400)
    if sayi < minimum:
        raise AppError(f"'{alan}' {minimum} değerinden küçük olamaz.", 400)
    if sayi > MAX_TUTAR:
        raise AppError(f"'{alan}' çok büyük.", 400)
    return sayi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def tarih(deger, alan):
    if isinstance(deger, date):
        return deger
    if not isinstance(deger, str):
        raise AppError(f"'{alan}' YYYY-AA-GG formatında olmalıdır.", 400)
    try:
        return date.fromisoformat(deger.strip())
    except ValueError:
        raise AppError(f"'{alan}' YYYY-AA-GG formatında geçerli bir tarih olmalıdır.", 400)


def secenek(deger, alan, izinli):
    if deger not in izinli:
        raise AppError(f"'{alan}' şu değerlerden biri olmalıdır: {', '.join(izinli)}", 400)
    return deger


def sifre_dogrula(sifre):
    if not isinstance(sifre, str) or len(sifre) < 8:
        raise AppError("Şifre en az 8 karakter olmalıdır.", 400)
    if len(sifre) > 128:
        raise AppError("Şifre en fazla 128 karakter olabilir.", 400)
    if not (any(c.isalpha() for c in sifre) and any(c.isdigit() for c in sifre)):
        raise AppError("Şifre en az bir harf ve bir rakam içermelidir.", 400)
    return sifre


def kullanici_adi_dogrula(ad):
    if not isinstance(ad, str) or not KULLANICI_ADI_RE.match(ad):
        raise AppError("Kullanıcı adı 3-50 karakter olmalı; yalnızca harf, rakam, '.', '_' ve '-' içerebilir.", 400)
    return ad


MISAFIR_ALANLARI = ("ad", "soyad", "tc_pasaport_no", "telefon", "eposta", "dogum_tarihi")


def misafir_alanlari(veri, mevcut=None):
    """Misafir alanlarını doğrulayıp temizlenmiş sözlük döndürür.
    `mevcut` verilirse (güncelleme) gönderilmeyen alanlar mevcut değerlerinden alınır."""
    mevcut = mevcut or {}
    ham = {}
    for alan in MISAFIR_ALANLARI:
        deger = veri.get(alan)
        if deger is None or (isinstance(deger, str) and not deger.strip()):
            deger = mevcut.get(alan)
        if deger is None or (isinstance(deger, str) and not deger.strip()):
            raise AppError(f"'{alan}' alanı zorunludur.", 400)
        ham[alan] = deger

    temiz = {
        "ad": metin(ham["ad"], "ad", 50),
        "soyad": metin(ham["soyad"], "soyad", 50),
        "tc_pasaport_no": metin(ham["tc_pasaport_no"], "tc_pasaport_no", 20),
        "telefon": metin(ham["telefon"], "telefon", 20),
        "eposta": metin(ham["eposta"], "eposta", 100),
    }
    if not TC_PASAPORT_RE.match(temiz["tc_pasaport_no"]):
        raise AppError("'tc_pasaport_no' 5-20 karakter olmalı; yalnızca harf ve rakam içerebilir.", 400)
    if not TELEFON_RE.match(temiz["telefon"]):
        raise AppError("'telefon' geçerli bir telefon numarası olmalıdır (örn. +90 555 123 45 67).", 400)
    if not EPOSTA_RE.match(temiz["eposta"]):
        raise AppError("'eposta' geçerli bir e-posta adresi olmalıdır.", 400)

    dogum = tarih(ham["dogum_tarihi"], "dogum_tarihi")
    if dogum > date.today() or dogum.year < 1900:
        raise AppError("'dogum_tarihi' geçerli bir geçmiş tarih olmalıdır.", 400)
    temiz["dogum_tarihi"] = dogum
    return temiz
