from app.http_utils import metin, tam_sayi, secenek
from app.repositories.oda_repository import OdaRepository
from app.security.exceptions import AppError

DURUMLAR = ("boş", "dolu", "temizlikte", "bakımda")
# 'dolu' durumuna yalnızca check-in, 'temizlikte' durumuna yalnızca check-out (trigger) ile geçilir.
# Elle atanabilen durumlar:
ELLE_ATANABILIR = ("boş", "temizlikte", "bakımda")


class OdaService:
    def __init__(self):
        self.repo = OdaRepository()

    def listele(self, durum=None):
        if durum:
            secenek(durum, "durum", DURUMLAR)
        return [o.to_dict() for o in self.repo.tumunu_getir(durum)]

    def getir(self, oda_id):
        oda = self.repo.id_ile_getir(oda_id)
        if not oda:
            raise AppError("Oda bulunamadı.", 404)
        return oda.to_dict()

    def _durum_degisimi_kontrol(self, mevcut_durum, yeni_durum):
        if yeni_durum == mevcut_durum:
            return
        if mevcut_durum == "dolu":
            raise AppError("Odada aktif bir konaklama var; durumu check-out ile değişir.", 409)
        if yeni_durum == "dolu":
            raise AppError("Oda yalnızca check-in işlemiyle 'dolu' olur.", 400)

    def ekle(self, veri):
        durum = secenek(veri.get("durum", "boş"), "durum", ELLE_ATANABILIR)
        for alan in ("oda_numarasi", "kat", "oda_tipi_id"):
            if veri.get(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)
        yeni_id = self.repo.ekle(
            metin(str(veri["oda_numarasi"]), "oda_numarasi", 10),
            tam_sayi(veri["kat"], "kat", -5, 200),
            tam_sayi(veri["oda_tipi_id"], "oda_tipi_id", 1),
            durum)
        return {"mesaj": "Oda eklendi", "id": yeni_id}

    def guncelle(self, oda_id, veri):
        mevcut = self.repo.id_ile_getir(oda_id)
        if not mevcut:
            raise AppError("Oda bulunamadı.", 404)

        def al(alan):
            deger = veri.get(alan)
            return getattr(mevcut, alan) if deger is None else deger

        durum = secenek(al("durum"), "durum", DURUMLAR)
        self._durum_degisimi_kontrol(mevcut.durum, durum)
        self.repo.guncelle(
            oda_id,
            metin(str(al("oda_numarasi")), "oda_numarasi", 10),
            tam_sayi(al("kat"), "kat", -5, 200),
            tam_sayi(al("oda_tipi_id"), "oda_tipi_id", 1),
            durum)
        return {"mesaj": "Oda güncellendi"}

    def durum_guncelle(self, oda_id, veri):
        yeni = secenek(veri.get("durum"), "durum", DURUMLAR)
        mevcut = self.repo.id_ile_getir(oda_id)
        if not mevcut:
            raise AppError("Oda bulunamadı.", 404)
        self._durum_degisimi_kontrol(mevcut.durum, yeni)
        self.repo.durum_guncelle(oda_id, yeni)
        return {"mesaj": "Oda durumu güncellendi"}

    def sil(self, oda_id):
        if not self.repo.sil(oda_id):
            raise AppError("Oda bulunamadı.", 404)
        return {"mesaj": "Oda silindi"}
