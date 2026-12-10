import threading
import time
from flask import current_app, request
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
from app.database import get_db_connection
from app.http_utils import kullanici_adi_dogrula, sifre_dogrula, misafir_alanlari, metin
from app.security.exceptions import AppError

# Süreç içi (process-local) kaba kuvvet koruması. Çok işlemli/çok sunuculu kurulumda Redis vb. gerekir.
_BASARISIZ_DENEMELER = {}
_KILIT = threading.Lock()
# Kullanıcı bulunamasa da şifre doğrulama süresi harcanır (kullanıcı adı sızdırmayı önler)
_SAHTE_HASH = generate_password_hash("sahte-sifre-zamanlama")


def _anahtar(kullanici_adi):
    return f"{request.remote_addr}|{str(kullanici_adi).lower()}"


def _kilit_kontrol(anahtar):
    sinir = current_app.config["GIRIS_DENEME_SINIRI"]
    pencere = current_app.config["GIRIS_KILIT_DAKIKA"] * 60
    simdi = time.time()
    with _KILIT:
        denemeler = [t for t in _BASARISIZ_DENEMELER.get(anahtar, []) if simdi - t < pencere]
        _BASARISIZ_DENEMELER[anahtar] = denemeler
        if len(denemeler) >= sinir:
            kalan = int((pencere - (simdi - denemeler[0])) // 60) + 1
            raise AppError(f"Çok fazla hatalı giriş denemesi. Yaklaşık {kalan} dakika sonra tekrar deneyin.", 429)


def _basarisiz_kaydet(anahtar):
    with _KILIT:
        _BASARISIZ_DENEMELER.setdefault(anahtar, []).append(time.time())


def _basarili_temizle(anahtar):
    with _KILIT:
        _BASARISIZ_DENEMELER.pop(anahtar, None)


class AuthService:
    def kayit(self, veri):
        """Misafir kaydı: Misafir + Kullanici tek transaction'da oluşturulur (rol her zaman 'misafir')."""
        veri = veri or {}
        kullanici_adi = kullanici_adi_dogrula(veri.get("kullanici_adi"))
        sifre = sifre_dogrula(veri.get("sifre"))
        misafir = misafir_alanlari(veri)

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO Misafir (ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (misafir["ad"], misafir["soyad"], misafir["tc_pasaport_no"], misafir["telefon"],
                 misafir["eposta"], misafir["dogum_tarihi"]))
            misafir_id = cursor.lastrowid
            cursor.execute(
                """INSERT INTO Kullanici (kullanici_adi, sifre_hash, rol, misafir_id, personel_id)
                   VALUES (%s, %s, 'misafir', %s, NULL)""",
                (kullanici_adi, generate_password_hash(sifre), misafir_id))
            kullanici_id = cursor.lastrowid
            conn.commit()
            return {"mesaj": "Misafir kaydı başarılı", "kullanici_id": kullanici_id, "misafir_id": misafir_id}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def giris(self, veri):
        veri = veri or {}
        kullanici_adi = veri.get("kullanici_adi")
        sifre = veri.get("sifre")
        if not isinstance(kullanici_adi, str) or not isinstance(sifre, str) or not kullanici_adi or not sifre:
            raise AppError("Kullanıcı adı ve şifre zorunludur.", 400)

        anahtar = _anahtar(kullanici_adi)
        _kilit_kontrol(anahtar)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Kullanici WHERE kullanici_adi = %s", (kullanici_adi,))
            kullanici = cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

        hash_degeri = kullanici["sifre_hash"] if kullanici else _SAHTE_HASH
        sifre_dogru = check_password_hash(hash_degeri, sifre)
        if not kullanici or not sifre_dogru:
            _basarisiz_kaydet(anahtar)
            raise AppError("Kullanıcı adı veya şifre hatalı.", 401)
        _basarili_temizle(anahtar)

        claims = {
            "kullanici_adi": kullanici["kullanici_adi"],
            "rol": kullanici["rol"],
            "misafir_id": kullanici["misafir_id"],
            "personel_id": kullanici["personel_id"],
        }
        token = create_access_token(identity=str(kullanici["id"]), additional_claims=claims)
        return {
            "access_token": token,
            "kullanici": {
                "id": kullanici["id"],
                "kullanici_adi": kullanici["kullanici_adi"],
                "rol": kullanici["rol"],
                "misafir_id": kullanici["misafir_id"],
                "personel_id": kullanici["personel_id"],
            },
        }

    def profil(self, kullanici):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, kullanici_adi, rol, misafir_id, personel_id FROM Kullanici WHERE id = %s",
                (kullanici["kullanici_id"],))
            kayit = cursor.fetchone()
            if not kayit:
                raise AppError("Kullanıcı bulunamadı.", 404)
            return kayit
        finally:
            cursor.close()
            conn.close()

    def sifre_degistir(self, kullanici, veri):
        veri = veri or {}
        mevcut = metin(veri.get("mevcut_sifre"), "mevcut_sifre", 128)
        yeni = sifre_dogrula(veri.get("yeni_sifre"))
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT sifre_hash FROM Kullanici WHERE id = %s", (kullanici["kullanici_id"],))
            kayit = cursor.fetchone()
            if not kayit:
                raise AppError("Kullanıcı bulunamadı.", 404)
            if not check_password_hash(kayit["sifre_hash"], mevcut):
                raise AppError("Mevcut şifre hatalı.", 401)
            cursor.execute("UPDATE Kullanici SET sifre_hash = %s WHERE id = %s",
                           (generate_password_hash(yeni), kullanici["kullanici_id"]))
            conn.commit()
            return {"mesaj": "Şifre güncellendi"}
        finally:
            cursor.close()
            conn.close()
