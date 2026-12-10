from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import tam_sayi, tarih, ondalik
from app.security.exceptions import AppError


def _hazirla(s):
    return {k: json_uyumlu(v) for k, v in s.items()}


class SezonFiyatiService:
    def listele(self, oda_tipi_id=None):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            if oda_tipi_id:
                cursor.execute("SELECT * FROM SezonFiyati WHERE oda_tipi_id = %s ORDER BY baslangic_tarihi", (oda_tipi_id,))
            else:
                cursor.execute("SELECT * FROM SezonFiyati ORDER BY oda_tipi_id, baslangic_tarihi")
            return [_hazirla(s) for s in cursor.fetchall()]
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
            return _hazirla(s)
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def _dogrula(veri, mevcut=None):
        mevcut = mevcut or {}

        def al(alan):
            deger = veri.get(alan)
            return mevcut.get(alan) if deger is None else deger

        for alan in ("oda_tipi_id", "baslangic_tarihi", "bitis_tarihi", "gecelik_fiyat"):
            if al(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)
        baslangic = tarih(al("baslangic_tarihi"), "baslangic_tarihi")
        bitis = tarih(al("bitis_tarihi"), "bitis_tarihi")
        if bitis < baslangic:
            raise AppError("Bitiş tarihi başlangıç tarihinden önce olamaz.", 400)
        return (tam_sayi(al("oda_tipi_id"), "oda_tipi_id", 1), baslangic, bitis,
                ondalik(al("gecelik_fiyat"), "gecelik_fiyat"))

    def ekle(self, veri):
        degerler = self._dogrula(veri)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO SezonFiyati (oda_tipi_id, baslangic_tarihi, bitis_tarihi, gecelik_fiyat) VALUES (%s, %s, %s, %s)",
                degerler)
            conn.commit()
            return {"mesaj": "Sezon fiyatı eklendi", "id": cursor.lastrowid}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, sezon_id, veri):
        degerler = self._dogrula(veri, self.getir(sezon_id))
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE SezonFiyati SET oda_tipi_id = %s, baslangic_tarihi = %s, bitis_tarihi = %s, gecelik_fiyat = %s WHERE id = %s",
                degerler + (sezon_id,))
            conn.commit()
            return {"mesaj": "Sezon fiyatı güncellendi"}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, sezon_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM SezonFiyati WHERE id = %s", (sezon_id,))
            silinen = cursor.rowcount
            conn.commit()
            if silinen == 0:
                raise AppError("Sezon fiyatı bulunamadı.", 404)
            return {"mesaj": "Sezon fiyatı silindi"}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
