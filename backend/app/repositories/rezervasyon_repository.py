from app.database import get_db_connection
from app.entities.rezervasyon import Rezervasyon

_SECME = """
    SELECT r.*, CONCAT(m.ad, ' ', m.soyad) AS misafir_ad_soyad, o.oda_numarasi
    FROM Rezervasyon r
    JOIN Misafir m ON r.misafir_id = m.id
    JOIN Oda o ON r.oda_id = o.id
"""


class RezervasyonRepository:
    def tumunu_getir(self, misafir_id=None, durum=None, oda_id=None):
        kosullar, params = [], []
        if misafir_id is not None:
            kosullar.append("r.misafir_id = %s")
            params.append(misafir_id)
        if durum:
            kosullar.append("r.durum = %s")
            params.append(durum)
        if oda_id is not None:
            kosullar.append("r.oda_id = %s")
            params.append(oda_id)
        sorgu = _SECME + (" WHERE " + " AND ".join(kosullar) if kosullar else "") + " ORDER BY r.id DESC"

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sorgu, tuple(params))
            return Rezervasyon.liste(cursor.fetchall())
        finally:
            cursor.close()
            conn.close()

    def id_ile_getir(self, rezervasyon_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(_SECME + " WHERE r.id = %s", (rezervasyon_id,))
            return Rezervasyon.from_satir(cursor.fetchone())
        finally:
            cursor.close()
            conn.close()

    def musait_odalari_getir(self, giris_tarihi, cikis_tarihi, oda_tipi_id=None):
        """sp_musait_odalar prosedürünü çağırır (database/procedures.sql)."""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.callproc("sp_musait_odalar", [giris_tarihi, cikis_tarihi, oda_tipi_id])
            sonuclar = []
            for result in cursor.stored_results():
                for satir in result.fetchall():
                    for k, v in satir.items():
                        if hasattr(v, "__float__") and not isinstance(v, (int, float)):
                            satir[k] = float(v)
                    sonuclar.append(satir)
            return sonuclar
        finally:
            cursor.close()
            conn.close()

    def ekle(self, misafir_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, durum="beklemede"):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Rezervasyon (misafir_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, durum) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (misafir_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, durum))
            conn.commit()
            return cursor.lastrowid
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, rezervasyon_id, misafir_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, durum):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE Rezervasyon SET misafir_id = %s, oda_id = %s, giris_tarihi = %s, cikis_tarihi = %s, "
                "kisi_sayisi = %s, durum = %s WHERE id = %s",
                (misafir_id, oda_id, giris_tarihi, cikis_tarihi, kisi_sayisi, durum, rezervasyon_id))
            conn.commit()
            return True  # satır var olduğu servis katmanında zaten doğrulandı
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def durum_guncelle(self, rezervasyon_id, yeni_durum):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Rezervasyon SET durum = %s WHERE id = %s", (yeni_durum, rezervasyon_id))
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, rezervasyon_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Rezervasyon WHERE id = %s", (rezervasyon_id,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
