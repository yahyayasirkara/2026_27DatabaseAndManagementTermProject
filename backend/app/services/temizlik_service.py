from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import tam_sayi, secenek
from app.security.exceptions import AppError

DURUMLAR = ("temizlendi", "kontrol_bekliyor", "onaylandı")


class TemizlikService:
    def listele(self, oda_id=None, durum=None, limit=100):
        kosullar, params = [], []
        if oda_id is not None:
            kosullar.append("t.oda_id = %s")
            params.append(oda_id)
        if durum:
            kosullar.append("t.durum = %s")
            params.append(secenek(durum, "durum", DURUMLAR))
        limit = max(1, min(int(limit), 500))
        sorgu = """
            SELECT t.*, o.oda_numarasi, CONCAT(p.ad, ' ', p.soyad) AS personel_ad_soyad
            FROM TemizlikKaydi t
            JOIN Oda o ON o.id = t.oda_id
            JOIN Personel p ON p.id = t.personel_id
        """
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY t.id DESC LIMIT %s"
        params.append(limit)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sorgu, tuple(params))
            return [{k: json_uyumlu(v) for k, v in s.items()} for s in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    def ekle(self, veri):
        """Temizlik kaydı ekler. Kayıt 'temizlendi'/'onaylandı' ise ve oda 'temizlikte' ise
        veri tabanı trigger'ı odayı otomatik 'boş' yapar."""
        for alan in ("oda_id", "personel_id"):
            if veri.get(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)
        oda_id = tam_sayi(veri["oda_id"], "oda_id", 1)
        personel_id = tam_sayi(veri["personel_id"], "personel_id", 1)
        durum = secenek(veri.get("durum", "temizlendi"), "durum", DURUMLAR)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id FROM Oda WHERE id = %s", (oda_id,))
            if not cursor.fetchone():
                raise AppError("Oda bulunamadı.", 404)
            cursor.execute("SELECT gorev FROM Personel WHERE id = %s", (personel_id,))
            personel = cursor.fetchone()
            if not personel:
                raise AppError("Personel bulunamadı.", 404)
            if personel["gorev"] != "kat görevlisi":
                raise AppError("Temizlik kaydını yalnızca 'kat görevlisi' personel yapabilir.", 400)

            cursor.execute(
                "INSERT INTO TemizlikKaydi (oda_id, personel_id, durum) VALUES (%s, %s, %s)",
                (oda_id, personel_id, durum))
            kayit_id = cursor.lastrowid
            conn.commit()
            cursor.execute("SELECT durum FROM Oda WHERE id = %s", (oda_id,))
            return {"mesaj": "Temizlik kaydı eklendi", "id": kayit_id, "oda_durumu": cursor.fetchone()["durum"]}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def durum_guncelle(self, kayit_id, veri):
        yeni = secenek(veri.get("durum"), "durum", DURUMLAR)
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT oda_id FROM TemizlikKaydi WHERE id = %s FOR UPDATE", (kayit_id,))
            kayit = cursor.fetchone()
            if not kayit:
                raise AppError("Temizlik kaydı bulunamadı.", 404)
            cursor.execute("UPDATE TemizlikKaydi SET durum = %s WHERE id = %s", (yeni, kayit_id))
            conn.commit()
            cursor.execute("SELECT durum FROM Oda WHERE id = %s", (kayit["oda_id"],))
            return {"mesaj": "Temizlik kaydı güncellendi", "oda_durumu": cursor.fetchone()["durum"]}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
