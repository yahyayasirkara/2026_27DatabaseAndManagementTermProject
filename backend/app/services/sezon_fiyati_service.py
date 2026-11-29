import mysql.connector
from app.database import get_db_connection
from app.security.exceptions import AppError


class SezonFiyatiService:
    def listele(self, oda_tipi_id=None):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            if oda_tipi_id:
                cursor.execute("SELECT * FROM SezonFiyati WHERE oda_tipi_id = %s ORDER BY baslangic_tarihi", (oda_tipi_id,))
            else:
                cursor.execute("SELECT * FROM SezonFiyati ORDER BY oda_tipi_id, baslangic_tarihi")
            satirlar = cursor.fetchall()
            for s in satirlar:
                s['baslangic_tarihi'] = str(s['baslangic_tarihi'])
                s['bitis_tarihi'] = str(s['bitis_tarihi'])
                s['gecelik_fiyat'] = float(s['gecelik_fiyat'])
            return satirlar
        finally:
            cursor.close()
            conn.close()

    def getir(self, sezon_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM SezonFiyati WHERE id = %s", (sezon_id,))
            s = cursor.fetchone()
            if not s:
                raise AppError("Sezon fiyatı bulunamadı.", 404)
            s['baslangic_tarihi'] = str(s['baslangic_tarihi'])
            s['bitis_tarihi'] = str(s['bitis_tarihi'])
            s['gecelik_fiyat'] = float(s['gecelik_fiyat'])
            return s
        finally:
            cursor.close()
            conn.close()

    def ekle(self, veri):
        if not veri:
            raise AppError("İstek gövdesi boş olamaz.", 400)
        for alan in ['oda_tipi_id', 'baslangic_tarihi', 'bitis_tarihi', 'gecelik_fiyat']:
            if veri.get(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """INSERT INTO SezonFiyati (oda_tipi_id, baslangic_tarihi, bitis_tarihi, gecelik_fiyat)
                   VALUES (%s, %s, %s, %s)""",
                (veri['oda_tipi_id'], veri['baslangic_tarihi'], veri['bitis_tarihi'], veri['gecelik_fiyat'])
            )
            conn.commit()
            return {"mesaj": "Sezon fiyatı eklendi", "id": cursor.lastrowid}
        except mysql.connector.Error as err:
            if err.errno == 45001:
                raise AppError(err.msg, 409)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, sezon_id, veri):
        if not veri:
            raise AppError("İstek gövdesi boş olamaz.", 400)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                """UPDATE SezonFiyati
                   SET oda_tipi_id = %s, baslangic_tarihi = %s, bitis_tarihi = %s, gecelik_fiyat = %s
                   WHERE id = %s""",
                (veri['oda_tipi_id'], veri['baslangic_tarihi'], veri['bitis_tarihi'], veri['gecelik_fiyat'], sezon_id)
            )
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Sezon fiyatı bulunamadı.", 404)
            return {"mesaj": "Sezon fiyatı güncellendi"}
        except mysql.connector.Error as err:
            if err.errno == 45001:
                raise AppError(err.msg, 409)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def sil(self, sezon_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM SezonFiyati WHERE id = %s", (sezon_id,))
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Sezon fiyatı bulunamadı.", 404)
            return {"mesaj": "Sezon fiyatı silindi"}
        finally:
            cursor.close()
            conn.close()