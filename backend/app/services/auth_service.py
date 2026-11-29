import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
from app.database import get_db_connection
from app.security.exceptions import AppError


class AuthService:
    def kayit(self, veri):
        if not veri:
            raise AppError("İstek gövdesi boş olamaz.", 400)

        zorunlu = ['kullanici_adi', 'sifre', 'ad', 'soyad', 'tc_pasaport_no', 'telefon', 'eposta', 'dogum_tarihi']
        for alan in zorunlu:
            if not veri.get(alan):
                raise AppError(f"'{alan}' alanı zorunludur.", 400)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()
            cursor.execute(
                """INSERT INTO Misafir (ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (veri['ad'], veri['soyad'], veri['tc_pasaport_no'], veri['telefon'], veri['eposta'], veri['dogum_tarihi'])
            )
            misafir_id = cursor.lastrowid
            sifre_hash = generate_password_hash(veri['sifre'])

            cursor.execute(
                """INSERT INTO Kullanici (kullanici_adi, sifre_hash, rol, misafir_id, personel_id)
                   VALUES (%s, %s, 'misafir', %s, NULL)""",
                (veri['kullanici_adi'], sifre_hash, misafir_id)
            )
            kullanici_id = cursor.lastrowid
            conn.commit()
            return {"mesaj": "Misafir kaydı başarılı", "kullanici_id": kullanici_id, "misafir_id": misafir_id}
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 1062:
                raise AppError("Kullanıcı adı, TC/Pasaport veya e-posta zaten kayıtlı.", 409)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def giris(self, veri):
        if not veri or not veri.get('kullanici_adi') or not veri.get('sifre'):
            raise AppError("Kullanıcı adı ve şifre zorunludur.", 400)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Kullanici WHERE kullanici_adi = %s", (veri['kullanici_adi'],))
            kullanici = cursor.fetchone()
            if not kullanici or not check_password_hash(kullanici['sifre_hash'], veri['sifre']):
                raise AppError("Kullanıcı adı veya şifre hatalı.", 401)

            claims = {
                "kullanici_adi": kullanici['kullanici_adi'],
                "rol": kullanici['rol'],
                "misafir_id": kullanici['misafir_id'],
                "personel_id": kullanici['personel_id'],
            }
            token = create_access_token(identity=str(kullanici['id']), additional_claims=claims)
            return {
                "access_token": token,
                "kullanici": {
                    "id": kullanici['id'],
                    "kullanici_adi": kullanici['kullanici_adi'],
                    "rol": kullanici['rol'],
                    "misafir_id": kullanici['misafir_id'],
                    "personel_id": kullanici['personel_id'],
                }
            }
        finally:
            cursor.close()
            conn.close()

    def profil(self, kullanici):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id, kullanici_adi, rol, misafir_id, personel_id FROM Kullanici WHERE id = %s", (kullanici['kullanici_id'],))
            kayit = cursor.fetchone()
            if not kayit:
                raise AppError("Kullanıcı bulunamadı.", 404)
            return kayit
        finally:
            cursor.close()
            conn.close()