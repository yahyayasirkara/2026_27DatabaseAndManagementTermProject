import logging
import mysql.connector
from app.security.exceptions import AppError

logger = logging.getLogger(__name__)

# Bağlantı / yetki sorunları
_BAGLANTI_HATALARI = {1045, 1049, 2002, 2003, 2006, 2013, 2055}
# Veri biçimi / değer sorunları (geçersiz enum, tarih, sayı vb.)
_GECERSIZ_DEGER = {1265, 1292, 1366, 1411, 1292, 1264, 1406, 3819}


# MySQL 1062 mesajı "... for key 'Tablo.sutun'" içerir; sütun adına göre anlaşılır mesaj üretilir
_TEKRAR_MESAJLARI = (
    ("rezervasyon_id", "Bu rezervasyon için zaten check-in yapılmış."),
    ("kullanici_adi", "Bu kullanıcı adı zaten kayıtlı."),
    ("tc_pasaport_no", "Bu TC/Pasaport numarası zaten kayıtlı."),
    ("eposta", "Bu e-posta adresi zaten kayıtlı."),
    ("oda_numarasi", "Bu oda numarası zaten mevcut."),
    ("tip_adi", "Bu isimde bir oda tipi zaten mevcut."),
    ("hizmet_adi", "Bu isimde bir ek hizmet zaten mevcut."),
    ("misafir_id", "Bu misafir için zaten bir kullanıcı hesabı var."),
    ("personel_id", "Bu personel için zaten bir kullanıcı hesabı var."),
)


def db_hatasini_cevir(err):
    """mysql.connector.Error -> kullanıcıya gösterilebilir AppError.
    Yalnızca veri tabanı trigger/prosedürlerimizin ürettiği 45001/45002 mesajları olduğu gibi iletilir;
    diğer hatalarda şema bilgisi sızdırmamak için genel mesaj döner, ayrıntı log'a yazılır."""
    errno = getattr(err, "errno", None)
    msg = getattr(err, "msg", None) or str(err)

    if errno == 45001:
        return AppError(msg, 409)
    if errno == 45002:
        return AppError(msg, 404 if "bulunamadı" in msg else 400)
    if errno == 1062:
        for anahtar, mesaj in _TEKRAR_MESAJLARI:
            if anahtar in msg:
                return AppError(mesaj, 409)
        return AppError("Bu kayıt zaten mevcut (benzersiz alan çakışması).", 409)
    if errno == 1452:
        return AppError("Referans verilen kayıt bulunamadı (geçersiz misafir, oda, personel vb.).", 400)
    if errno == 1451:
        return AppError("Kayıt başka kayıtlar tarafından kullanıldığı için silinemez/değiştirilemez.", 409)
    if errno in (1048, 1364):
        return AppError("Zorunlu bir alan eksik.", 400)
    if errno in _GECERSIZ_DEGER:
        return AppError("Geçersiz değer gönderildi.", 400)
    if errno in _BAGLANTI_HATALARI:
        logger.error("Veritabanı bağlantı hatası: %s", err)
        return AppError("Veritabanına bağlanılamadı.", 503)

    logger.exception("Beklenmeyen veritabanı hatası (errno=%s): %s", errno, err)
    return AppError("Beklenmeyen bir veritabanı hatası oluştu.", 500)


def db_hatasi_mi(err):
    return isinstance(err, mysql.connector.Error)
