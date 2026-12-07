from app.database import get_db_connection
from app.entities.oda_tipi import OdaTipi


class OdaTipiRepository:
    def tumunu_getir(self):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM OdaTipi ORDER BY id ASC")
            return OdaTipi.liste(cursor.fetchall())
        finally:
            cursor.close()
            conn.close()

    def id_ile_getir(self, oda_tipi_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM OdaTipi WHERE id = %s", (oda_tipi_id,))
            return OdaTipi.from_satir(cursor.fetchone())
        finally:
            cursor.close()
            conn.close()

    def ekle(self, tip_adi, kapasite, aciklama, temel_fiyat):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO OdaTipi (tip_adi, kapasite, aciklama, temel_fiyat) VALUES (%s, %s, %s, %s)",
                (tip_adi, kapasite, aciklama, temel_fiyat))
            conn.commit()
            return cursor.lastrowid
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, oda_tipi_id, tip_adi, kapasite, aciklama, temel_fiyat):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE OdaTipi SET tip_adi = %s, kapasite = %s, aciklama = %s, temel_fiyat = %s WHERE id = %s",
                (tip_adi, kapasite, aciklama, temel_fiyat, oda_tipi_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, oda_tipi_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM OdaTipi WHERE id = %s", (oda_tipi_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
