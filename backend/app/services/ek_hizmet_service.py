from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import metin, ondalik
from app.security.exceptions import AppError


class EkHizmetService:
    def listele(self):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM EkHizmet ORDER BY id")
            return [{k: json_uyumlu(v) for k, v in s.items()} for s in cursor.fetchall()]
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
            return {k: json_uyumlu(v) for k, v in h.items()}
        finally:
            cursor.close()
            conn.close()

    def ekle(self, veri):
        for alan in ("hizmet_adi", "birim_fiyat"):
            if veri.get(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)
        ad = metin(veri["hizmet_adi"], "hizmet_adi", 100)
        fiyat = ondalik(veri["birim_fiyat"], "birim_fiyat")
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO EkHizmet (hizmet_adi, birim_fiyat) VALUES (%s, %s)", (ad, fiyat))
            conn.commit()
            return {"mesaj": "Ek hizmet eklendi", "id": cursor.lastrowid}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, hizmet_id, veri):
        mevcut = self.getir(hizmet_id)
        ad = metin(veri.get("hizmet_adi", mevcut["hizmet_adi"]), "hizmet_adi", 100)
        fiyat_ham = veri.get("birim_fiyat")
        fiyat = ondalik(mevcut["birim_fiyat"] if fiyat_ham is None else fiyat_ham, "birim_fiyat")
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE EkHizmet SET hizmet_adi = %s, birim_fiyat = %s WHERE id = %s", (ad, fiyat, hizmet_id))
            conn.commit()
            return {"mesaj": "Ek hizmet güncellendi (mevcut konaklamalardaki birim fiyatlar değişmez)"}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, hizmet_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM EkHizmet WHERE id = %s", (hizmet_id,))
            silinen = cursor.rowcount
            conn.commit()
            if silinen == 0:
                raise AppError("Ek hizmet bulunamadı.", 404)
            return {"mesaj": "Ek hizmet silindi"}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
