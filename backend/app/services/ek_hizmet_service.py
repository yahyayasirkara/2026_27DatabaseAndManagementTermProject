import mysql.connector
from app.database import get_db_connection
from app.security.exceptions import AppError


class EkHizmetService:
    def listele(self):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM EkHizmet ORDER BY id")
            satirlar = cursor.fetchall()
            for s in satirlar:
                s['birim_fiyat'] = float(s['birim_fiyat'])
            return satirlar
        finally:
            cursor.close()
            conn.close()

    def getir(self, hizmet_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM EkHizmet WHERE id = %s", (hizmet_id,))
            h = cursor.fetchone()
            if not h:
                raise AppError("Ek hizmet bulunamadı.", 404)
            h['birim_fiyat'] = float(h['birim_fiyat'])
            return h
        finally:
            cursor.close()
            conn.close()

    def ekle(self, veri):
        if not veri or not veri.get('hizmet_adi') or veri.get('birim_fiyat') is None:
            raise AppError("'hizmet_adi' ve 'birim_fiyat' alanları zorunludur.", 400)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO EkHizmet (hizmet_adi, birim_fiyat) VALUES (%s, %s)",
                (veri['hizmet_adi'], veri['birim_fiyat'])
            )
            conn.commit()
            return {"mesaj": "Ek hizmet eklendi", "id": cursor.lastrowid}
        except mysql.connector.Error as err:
            if err.errno == 1062:
                raise AppError("Bu isimde bir ek hizmet zaten mevcut.", 409)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, hizmet_id, veri):
        if not veri or not veri.get('hizmet_adi') or veri.get('birim_fiyat') is None:
            raise AppError("'hizmet_adi' ve 'birim_fiyat' alanları zorunludur.", 400)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE EkHizmet SET hizmet_adi = %s, birim_fiyat = %s WHERE id = %s",
                (veri['hizmet_adi'], veri['birim_fiyat'], hizmet_id)
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Ek hizmet bulunamadı.", 404)
            return {"mesaj": "Ek hizmet güncellendi"}
        except mysql.connector.Error as err:
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def sil(self, hizmet_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM EkHizmet WHERE id = %s", (hizmet_id,))
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Ek hizmet bulunamadı.", 404)
            return {"mesaj": "Ek hizmet silindi"}
        except mysql.connector.Error as err:
            raise AppError(f"Silinemedi (kullanımda olabilir): {err.msg}", 409)
        finally:
            cursor.close()
            conn.close()