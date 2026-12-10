from app.http_utils import metin, tam_sayi, ondalik
from app.repositories.oda_tipi_repository import OdaTipiRepository
from app.security.exceptions import AppError


class OdaTipiService:
    def __init__(self):
        self.repo = OdaTipiRepository()

    def listele(self):
        return [t.to_dict() for t in self.repo.tumunu_getir()]

    def getir(self, oda_tipi_id):
        tip = self.repo.id_ile_getir(oda_tipi_id)
        if not tip:
            raise AppError("Oda tipi bulunamadı.", 404)
        return tip.to_dict()

    @staticmethod
    def _dogrula(veri, mevcut=None):
        mevcut = mevcut or {}

        def al(alan):
            deger = veri.get(alan)
            return mevcut.get(alan) if deger is None else deger

        for alan in ("tip_adi", "kapasite", "temel_fiyat"):
            if al(alan) is None:
                raise AppError(f"'{alan}' alanı zorunludur.", 400)
        aciklama = al("aciklama")
        if aciklama is not None:
            aciklama = metin(aciklama, "aciklama", 2000, min_uzunluk=0) or None
        return {
            "tip_adi": metin(al("tip_adi"), "tip_adi", 50),
            "kapasite": tam_sayi(al("kapasite"), "kapasite", 1, 20),
            "aciklama": aciklama,
            "temel_fiyat": ondalik(al("temel_fiyat"), "temel_fiyat"),
        }

    def ekle(self, veri):
        temiz = self._dogrula(veri)
        return {"mesaj": "Oda tipi eklendi", "id": self.repo.ekle(**temiz)}

    def guncelle(self, oda_tipi_id, veri):
        mevcut = self.repo.id_ile_getir(oda_tipi_id)
        if not mevcut:
            raise AppError("Oda tipi bulunamadı.", 404)
        temiz = self._dogrula(veri, mevcut.to_dict())
        self.repo.guncelle(oda_tipi_id, **temiz)
        return {"mesaj": "Oda tipi güncellendi"}

    def sil(self, oda_tipi_id):
        if not self.repo.sil(oda_tipi_id):
            raise AppError("Oda tipi bulunamadı.", 404)
        return {"mesaj": "Oda tipi silindi"}
