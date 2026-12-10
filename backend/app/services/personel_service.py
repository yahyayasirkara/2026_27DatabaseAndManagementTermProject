from datetime import date
from werkzeug.security import generate_password_hash
from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import metin, tarih, secenek, kullanici_adi_dogrula, sifre_dogrula
from app.security.decorators import YONETICI
from app.security.exceptions import AppError

GOREVLER = ("resepsiyon", "kat görevlisi", "yönetici")
# Sisteme giriş hesabı (Kullanici.rol enum'u) yalnızca bu görevler için açılabilir
HESAPLI_GOREVLER = ("resepsiyon", "yönetici")


class PersonelService:
    def listele(self):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT p.*, k.id AS kullanici_id, k.kullanici_adi, k.rol
                FROM Personel p
                LEFT JOIN Kullanici k ON k.personel_id = p.id
                ORDER BY p.id
            """)
            return [{a: json_uyumlu(v) for a, v in s.items()} for s in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    def getir(self, personel_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Personel WHERE id = %s", (personel_id,))
            p = cursor.fetchone()
            if not p:
                raise AppError("Personel bulunamadı.", 404)
            return {a: json_uyumlu(v) for a, v in p.items()}
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def _ise_giris(deger):
        t = tarih(deger, "ise_giris_tarihi")
        if t.year < 1950 or t > date.today():
            raise AppError("'ise_giris_tarihi' geçerli bir geçmiş/bugünkü tarih olmalıdır.", 400)
        return t

    def ekle(self, veri):
        for alan in ("ad", "soyad", "gorev", "ise_giris_tarihi"):
            if veri.get(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)
        ad = metin(veri["ad"], "ad", 50)
        soyad = metin(veri["soyad"], "soyad", 50)
        gorev = secenek(veri["gorev"], "gorev", GOREVLER)
        ise_giris = self._ise_giris(veri["ise_giris_tarihi"])

        hesap = None
        if veri.get("kullanici_adi") or veri.get("sifre"):
            if gorev not in HESAPLI_GOREVLER:
                raise AppError("'kat görevlisi' için sisteme giriş hesabı açılamaz.", 400)
            if not (veri.get("kullanici_adi") and veri.get("sifre")):
                raise AppError("Hesap açmak için 'kullanici_adi' ve 'sifre' birlikte gönderilmelidir.", 400)
            hesap = (kullanici_adi_dogrula(veri["kullanici_adi"]),
                     generate_password_hash(sifre_dogrula(veri["sifre"])))

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Personel (ad, soyad, gorev, ise_giris_tarihi) VALUES (%s, %s, %s, %s)",
                (ad, soyad, gorev, ise_giris))
            personel_id = cursor.lastrowid
            if hesap:
                cursor.execute(
                    "INSERT INTO Kullanici (kullanici_adi, sifre_hash, rol, personel_id) VALUES (%s, %s, %s, %s)",
                    (hesap[0], hesap[1], gorev, personel_id))
            conn.commit()
            return {"mesaj": "Personel eklendi", "id": personel_id}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def guncelle(self, personel_id, veri, kullanici):
        """Kısmi güncelleme. Görev değişirse bağlı giriş hesabının rolü de güncellenir
        (kat görevlisine dönüşürse hesap kaldırılır) — böylece eski yetkiler kalmaz."""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Personel WHERE id = %s FOR UPDATE", (personel_id,))
            mevcut = cursor.fetchone()
            if not mevcut:
                raise AppError("Personel bulunamadı.", 404)

            def al(alan):
                deger = veri.get(alan)
                return mevcut[alan] if deger is None else deger

            ad = metin(al("ad"), "ad", 50)
            soyad = metin(al("soyad"), "soyad", 50)
            gorev = secenek(al("gorev"), "gorev", GOREVLER)
            ise_giris = self._ise_giris(al("ise_giris_tarihi"))

            mesaj = "Personel güncellendi"
            if gorev != mevcut["gorev"]:
                if kullanici.get("personel_id") == personel_id and gorev != YONETICI:
                    raise AppError("Kendi yönetici yetkinizi kaldıramazsınız.", 409)
                cursor.execute("SELECT id FROM Kullanici WHERE personel_id = %s", (personel_id,))
                hesap = cursor.fetchone()
                if hesap:
                    if gorev in HESAPLI_GOREVLER:
                        cursor.execute("UPDATE Kullanici SET rol = %s WHERE id = %s", (gorev, hesap["id"]))
                        mesaj += "; giriş hesabının rolü de güncellendi"
                    else:
                        cursor.execute("DELETE FROM Kullanici WHERE id = %s", (hesap["id"],))
                        mesaj += "; giriş hesabı kaldırıldı (kat görevlisinin sisteme girişi yoktur)"

            cursor.execute(
                "UPDATE Personel SET ad = %s, soyad = %s, gorev = %s, ise_giris_tarihi = %s WHERE id = %s",
                (ad, soyad, gorev, ise_giris, personel_id))
            conn.commit()
            return {"mesaj": mesaj}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def sil(self, personel_id, kullanici):
        if kullanici.get("personel_id") == personel_id:
            raise AppError("Kendi personel kaydınızı silemezsiniz.", 409)
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Personel WHERE id = %s", (personel_id,))
            silinen = cursor.rowcount
            conn.commit()
            if silinen == 0:
                raise AppError("Personel bulunamadı.", 404)
            return {"mesaj": "Personel silindi (varsa giriş hesabı da kaldırıldı)"}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
