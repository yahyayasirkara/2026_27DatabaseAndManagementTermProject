from app.database import get_db_connection
from app.entities.oda import Oda

_SECME = """
    SELECT o.*, ot.tip_adi, ot.kapasite, ot.temel_fiyat
    FROM Oda o
    JOIN OdaTipi ot ON o.oda_tipi_id = ot.id
"""


class OdaRepository:
    def tumunu_getir(self, durum=None):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sorgu, params = _SECME, ()
            if durum:
                sorgu += " WHERE o.durum = %s"
                params = (durum,)
            cursor.execute(sorgu + " ORDER BY o.oda_numarasi ASC", params)
            return Oda.liste(cursor.fetchall())
        finally:
            cursor.close()
            conn.close()

    def id_ile_getir(self, oda_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(_SECME + " WHERE o.id = %s", (oda_id,))
            return Oda.from_satir(cursor.fetchone())
        finally:
            cursor.close()
            conn.close()

    def ekle(self, oda_numarasi, kat, oda_tipi_id, durum="boş"):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Oda (oda_numarasi, kat, oda_tipi_id, durum) VALUES (%s, %s, %s, %s)",
                (oda_numarasi, kat, oda_tipi_id, durum))
            conn.commit()
            return cursor.lastrowid
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, oda_id, oda_numarasi, kat, oda_tipi_id, durum):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE Oda SET oda_numarasi = %s, kat = %s, oda_tipi_id = %s, durum = %s WHERE id = %s",
                (oda_numarasi, kat, oda_tipi_id, durum, oda_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def durum_guncelle(self, oda_id, yeni_durum):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Oda SET durum = %s WHERE id = %s", (yeni_durum, oda_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, oda_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Oda WHERE id = %s", (oda_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
