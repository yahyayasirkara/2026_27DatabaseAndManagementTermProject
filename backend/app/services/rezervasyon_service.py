from datetime import date
from app.http_utils import tarih, tam_sayi, secenek
from app.repositories.rezervasyon_repository import RezervasyonRepository
from app.security.decorators import MISAFIR
from app.security.exceptions import AppError

DURUMLAR = ("beklemede", "onaylı", "iptal", "tamamlandı")
# 'tamamlandı' API'den atanamaz: yalnızca check-out işlemi (sp_checkout) rezervasyonu tamamlar.
API_DURUMLARI = ("beklemede", "onaylı", "iptal")
GECISLER = {
    "beklemede": {"onaylı", "iptal"},
    "onaylı": {"iptal"},
    "iptal": {"beklemede"},   # iptal edilen rezervasyon yeniden açılabilir (çakışma trigger'ı yeniden kontrol eder)
    "tamamlandı": set(),
}
MAKS_GECE = 365


class RezervasyonService:
    def __init__(self):
        self.repo = RezervasyonRepository()

    # ---------- yardımcılar ----------
    @staticmethod
    def _tarih_araligi(giris, cikis):
        giris = tarih(giris, "giris_tarihi")
        cikis = tarih(cikis, "cikis_tarihi")
        if cikis <= giris:
            raise AppError("Çıkış tarihi, giriş tarihinden sonra olmalıdır.", 400)
        if (cikis - giris).days > MAKS_GECE:
            raise AppError(f"Bir rezervasyon en fazla {MAKS_GECE} gece olabilir.", 400)
        return giris, cikis

    @staticmethod
    def _gecis_kontrol(mevcut, yeni):
        if mevcut == yeni:
            return
        if yeni not in GECISLER.get(mevcut, set()):
            raise AppError(f"Rezervasyon '{mevcut}' durumundan '{yeni}' durumuna geçirilemez.", 409)

    @staticmethod
    def _sahiplik(rez, kullanici):
        if kullanici.get("rol") == MISAFIR and rez.misafir_id != kullanici.get("misafir_id"):
            raise AppError("Bu rezervasyona erişim yetkiniz yok.", 403)

    def _bul(self, rezervasyon_id):
        rez = self.repo.id_ile_getir(rezervasyon_id)
        if not rez:
            raise AppError("Rezervasyon bulunamadı.", 404)
        return rez

    # ---------- sorgular ----------
    def listele(self, kullanici, durum=None, misafir_id=None, oda_id=None):
        if durum:
            secenek(durum, "durum", DURUMLAR)
        if kullanici.get("rol") == MISAFIR:
            if kullanici.get("misafir_id") is None:
                raise AppError("Hesabınıza bağlı misafir kaydı yok.", 403)
            misafir_id = kullanici["misafir_id"]   # misafir yalnızca kendi rezervasyonlarını görür
        return [r.to_dict() for r in self.repo.tumunu_getir(misafir_id, durum, oda_id)]

    def getir(self, rezervasyon_id, kullanici):
        rez = self._bul(rezervasyon_id)
        self._sahiplik(rez, kullanici)
        return rez.to_dict()

    def musait_odalar(self, giris, cikis, oda_tipi_id=None):
        if not giris or not cikis:
            raise AppError("giris ve cikis parametreleri zorunludur (?giris=YYYY-AA-GG&cikis=YYYY-AA-GG).", 400)
        g, c = self._tarih_araligi(giris, cikis)
        return self.repo.musait_odalari_getir(g.isoformat(), c.isoformat(), oda_tipi_id)

    # ---------- yazma ----------
    def olustur(self, veri, kullanici):
        giris, cikis = self._tarih_araligi(veri.get("giris_tarihi"), veri.get("cikis_tarihi"))
        if giris < date.today():
            raise AppError("Geçmiş bir tarihe rezervasyon yapılamaz.", 400)
        if veri.get("oda_id") is None:
            raise AppError("'oda_id' alanı zorunludur.", 400)
        oda_id = tam_sayi(veri["oda_id"], "oda_id", 1)
        kisi = tam_sayi(veri.get("kisi_sayisi", 1), "kisi_sayisi", 1, 20)

        if kullanici.get("rol") == MISAFIR:
            # Misafir yalnızca kendi adına, 'beklemede' durumunda rezervasyon açabilir
            misafir_id = kullanici.get("misafir_id")
            if misafir_id is None:
                raise AppError("Hesabınıza bağlı misafir kaydı yok.", 403)
            durum = "beklemede"
        else:
            if veri.get("misafir_id") is None:
                raise AppError("'misafir_id' alanı zorunludur.", 400)
            misafir_id = tam_sayi(veri["misafir_id"], "misafir_id", 1)
            durum = secenek(veri.get("durum", "beklemede"), "durum", ("beklemede", "onaylı"))

        yeni_id = self.repo.ekle(misafir_id, oda_id, giris.isoformat(), cikis.isoformat(), kisi, durum)
        return {"mesaj": "Rezervasyon başarıyla oluşturuldu", "id": yeni_id}

    def guncelle(self, rezervasyon_id, veri):
        """Kısmi güncelleme: gönderilmeyen alanlar mevcut değerini korur (durum/kişi sayısı sıfırlanmaz)."""
        mevcut = self._bul(rezervasyon_id)
        if mevcut.durum == "tamamlandı":
            raise AppError("Tamamlanmış rezervasyon değiştirilemez.", 409)

        alanlar = ("misafir_id", "oda_id", "giris_tarihi", "cikis_tarihi", "kisi_sayisi", "durum")
        if not any(veri.get(a) is not None for a in alanlar):
            raise AppError("Güncellenecek en az bir alan gönderilmelidir.", 400)

        def al(alan):
            deger = veri.get(alan)
            return getattr(mevcut, alan) if deger is None else deger

        giris, cikis = self._tarih_araligi(al("giris_tarihi"), al("cikis_tarihi"))
        if giris != tarih(mevcut.giris_tarihi, "giris_tarihi") and giris < date.today():
            raise AppError("Giriş tarihi geçmiş bir tarihe taşınamaz.", 400)

        durum = mevcut.durum
        if veri.get("durum") is not None:
            durum = secenek(veri["durum"], "durum", API_DURUMLARI)
            self._gecis_kontrol(mevcut.durum, durum)

        self.repo.guncelle(
            rezervasyon_id,
            tam_sayi(al("misafir_id"), "misafir_id", 1),
            tam_sayi(al("oda_id"), "oda_id", 1),
            giris.isoformat(), cikis.isoformat(),
            tam_sayi(al("kisi_sayisi"), "kisi_sayisi", 1, 20),
            durum)
        return {"mesaj": "Rezervasyon başarıyla güncellendi"}

    def durum_degistir(self, rezervasyon_id, veri, kullanici):
        yeni = secenek(veri.get("durum"), "durum", DURUMLAR)
        if yeni == "tamamlandı":
            raise AppError("Rezervasyon yalnızca check-out işlemiyle tamamlanabilir.", 400)

        rez = self._bul(rezervasyon_id)
        self._sahiplik(rez, kullanici)
        if kullanici.get("rol") == MISAFIR:
            if yeni != "iptal" or rez.durum not in ("beklemede", "onaylı"):
                raise AppError("Misafirler yalnızca kendi bekleyen/onaylı rezervasyonlarını iptal edebilir.", 403)

        if yeni == rez.durum:
            return {"mesaj": "Rezervasyon zaten bu durumda"}
        self._gecis_kontrol(rez.durum, yeni)
        self.repo.durum_guncelle(rezervasyon_id, yeni)
        return {"mesaj": "Rezervasyon durumu güncellendi"}

    def sil(self, rezervasyon_id):
        if not self.repo.sil(rezervasyon_id):
            raise AppError("Rezervasyon bulunamadı.", 404)
        return {"mesaj": "Rezervasyon silindi"}
