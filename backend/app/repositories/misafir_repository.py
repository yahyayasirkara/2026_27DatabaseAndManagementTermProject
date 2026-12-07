from app.database import get_db_connection
from app.entities.misafir import Misafir


class MisafirRepository:
    def tumunu_getir(self):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Misafir ORDER BY id DESC")
            return Misafir.liste(cursor.fetchall())
        finally:
            cursor.close()
            conn.close()

    def id_ile_getir(self, misafir_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Misafir WHERE id = %s", (misafir_id,))
            return Misafir.from_satir(cursor.fetchone())
        finally:
            cursor.close()
            conn.close()

    def tc_ile_ara(self, tc_pasaport_no):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Misafir WHERE tc_pasaport_no = %s", (tc_pasaport_no,))
            return Misafir.from_satir(cursor.fetchone())
        finally:
            cursor.close()
            conn.close()

    def ekle(self, ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Misafir (ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi))
            conn.commit()
            return cursor.lastrowid
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, misafir_id, ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE Misafir SET ad = %s, soyad = %s, tc_pasaport_no = %s, telefon = %s, "
                "eposta = %s, dogum_tarihi = %s WHERE id = %s",
                (ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi, misafir_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, misafir_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Misafir WHERE id = %s", (misafir_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
