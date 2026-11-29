import mysql.connector
from werkzeug.security import generate_password_hash
from app.database import get_db_connection
from app.security.exceptions import AppError


class PersonelService:
    def listele(self):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT p.*, k.id AS kullanici_id, k.kullanici_adi, k.rol
                FROM Personel p
                LEFT JOIN Kullanici k ON k.personel_id = p.id
                ORDER BY p.id
            """)
            satirlar = cursor.fetchall()
            for s in satirlar:
                if s.get('ise_giris_tarihi'):
                    s['ise_giris_tarihi'] = str(s['ise_giris_tarihi'])
            return satirlar
        finally:
            cursor.close()
            conn.close()

    def getir(self, personel_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Personel WHERE id = %s", (personel_id,))
            p = cursor.fetchone()
            if not p:
                raise AppError("Personel bulunamadı.", 404)
            p['ise_giris_tarihi'] = str(p['ise_giris_tarihi'])
            return p
        finally:
            cursor.close()
            conn.close()

    def ekle(self, veri):
        if not veri:
            raise AppError("İstek gövdesi boş olamaz.", 400)
        for alan in ['ad', 'soyad', 'gorev', 'ise_giris_tarihi']:
            if not veri.get(alan):
                raise AppError(f"'{alan}' alanı zorunludur.", 400)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.start_transaction()
            cursor.execute(
                "INSERT INTO Personel (ad, soyad, gorev, ise_giris_tarihi) VALUES (%s, %s, %s, %s)",
                (veri['ad'], veri['soyad'], veri['gorev'], veri['ise_giris_tarihi'])
            )
            personel_id = cursor.lastrowid

            # Eğer kullanici_adi ve sifre gönderildiyse sisteme giriş hesabı da açılır
            if veri.get('kullanici_adi') and veri.get('sifre') and veri['gorev'] in ('resepsiyon', 'yönetici'):
                cursor.execute(
                    "INSERT INTO Kullanici (kullanici_adi, sifre_hash, rol, personel_id) VALUES (%s, %s, %s, %s)",
                    (veri['kullanici_adi'], generate_password_hash(veri['sifre']), veri['gorev'], personel_id)
                )
            conn.commit()
            return {"mesaj": "Personel eklendi", "id": personel_id}
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 1062:
                raise AppError("Bu kullanıcı adı zaten mevcut.", 409)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, personel_id, veri):
        if not veri:
            raise AppError("İstek gövdesi boş olamaz.", 400)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE Personel SET ad = %s, soyad = %s, gorev = %s, ise_giris_tarihi = %s WHERE id = %s",
                (veri['ad'], veri['soyad'], veri['gorev'], veri['ise_giris_tarihi'], personel_id)
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Personel bulunamadı.", 404)
            return {"mesaj": "Personel güncellendi"}
        except mysql.connector.Error as err:
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def sil(self, personel_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Personel WHERE id = %s", (personel_id,))
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Personel bulunamadı.", 404)
            return {"mesaj": "Personel silindi"}
        except mysql.connector.Error as err:
            raise AppError(f"Personel silinemedi (bağlı kayıtlar olabilir): {err.msg}", 409)
        finally:
            cursor.close()
            conn.close()