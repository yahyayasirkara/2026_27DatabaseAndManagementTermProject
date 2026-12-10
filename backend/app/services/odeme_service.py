from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import ondalik, secenek
from app.security.exceptions import AppError

ODEME_TURLERI = ("nakit", "kart")


class OdemeService:
    def listele(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id FROM Konaklama WHERE id = %s", (konaklama_id,))
            if not cursor.fetchone():
                raise AppError("Konaklama kaydı bulunamadı.", 404)
            cursor.execute("SELECT * FROM Odeme WHERE konaklama_id = %s ORDER BY id DESC", (konaklama_id,))
            return [{k: json_uyumlu(v) for k, v in s.items()} for s in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    def ekle(self, konaklama_id, veri):
        """Ödeme ekler. Konaklama kapanmışsa (check-out sonrası) ödeme kalan borcu aşamaz;
        açık konaklamada ön ödeme alınabilir."""
        if veri.get("tutar") is None:
            raise AppError("'tutar' alanı zorunludur.", 400)
        tutar = ondalik(veri["tutar"], "tutar", kesin_pozitif=True)
        odeme_turu = secenek(veri.get("odeme_turu"), "odeme_turu", ODEME_TURLERI)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT gercek_cikis_zamani, toplam_tutar FROM Konaklama WHERE id = %s FOR UPDATE", (konaklama_id,))
            kon = cursor.fetchone()
            if not kon:
                raise AppError("Konaklama kaydı bulunamadı.", 404)

            kalan_borc = None
            if kon["gercek_cikis_zamani"] is not None:
                cursor.execute("SELECT COALESCE(SUM(tutar), 0) AS odenen FROM Odeme WHERE konaklama_id = %s", (konaklama_id,))
                kalan_borc = (kon["toplam_tutar"] or 0) - cursor.fetchone()["odenen"]
                if kalan_borc <= 0:
                    raise AppError("Bu konaklamanın borcu tamamen ödenmiş.", 409)
                if tutar > kalan_borc:
                    raise AppError(f"Ödeme kalan borcu aşıyor (kalan borç: {kalan_borc}).", 409)

            cursor.execute(
                "INSERT INTO Odeme (konaklama_id, tutar, odeme_turu) VALUES (%s, %s, %s)",
                (konaklama_id, tutar, odeme_turu))
            odeme_id = cursor.lastrowid
            conn.commit()
            return {
                "mesaj": "Ödeme kaydedildi",
                "id": odeme_id,
                "kalan_borc": float(kalan_borc - tutar) if kalan_borc is not None else None,
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
