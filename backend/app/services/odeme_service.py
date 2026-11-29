import mysql.connector
from app.database import get_db_connection
from app.security.exceptions import AppError


class OdemeService:
    def listele(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Odeme WHERE konaklama_id = %s ORDER BY id DESC", (konaklama_id,))
            satirlar = cursor.fetchall()
            for s in satirlar:
                s['tutar'] = float(s['tutar'])
                s['tarih'] = str(s['tarih'])
            return satirlar
        finally:
            cursor.close()
            conn.close()

    def ekle(self, konaklama_id, veri, kullanici):
        if not veri or veri.get('tutar') is None or not veri.get('odeme_turu'):
            raise AppError("'tutar' ve 'odeme_turu' alanları zorunludur.", 400)
        if float(veri['tutar']) <= 0:
            raise AppError("Ödeme tutarı 0'dan büyük olmalıdır.", 400)

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            if kullanici and kullanici.get('kullanici_adi'):
                cursor.execute("SET @app_user = %s", (kullanici['kullanici_adi'],))
            cursor.execute(
                "INSERT INTO Odeme (konaklama_id, tutar, odeme_turu) VALUES (%s, %s, %s)",
                (konaklama_id, veri['tutar'], veri['odeme_turu'])
            )
            conn.commit()
            return {"mesaj": "Ödeme kaydedildi", "id": cursor.lastrowid}
        except mysql.connector.Error as err:
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()