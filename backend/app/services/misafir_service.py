from app.http_utils import misafir_alanlari
from app.repositories.misafir_repository import MisafirRepository
from app.security.decorators import MISAFIR
from app.security.exceptions import AppError


class MisafirService:
    def __init__(self):
        self.repo = MisafirRepository()

    def listele(self):
        return [m.to_dict() for m in self.repo.tumunu_getir()]

    def getir(self, misafir_id, kullanici):
        if kullanici.get("rol") == MISAFIR and kullanici.get("misafir_id") != misafir_id:
            raise AppError("Bu kaydı görüntüleme yetkiniz yok.", 403)
        misafir = self.repo.id_ile_getir(misafir_id)
        if not misafir:
            raise AppError("Misafir bulunamadı.", 404)
        return misafir.to_dict()

    def ekle(self, veri):
        temiz = misafir_alanlari(veri)
        yeni_id = self.repo.ekle(**temiz)
        return {"mesaj": "Misafir eklendi", "id": yeni_id}

    def guncelle(self, misafir_id, veri):
        mevcut = self.repo.id_ile_getir(misafir_id)
        if not mevcut:
            raise AppError("Misafir bulunamadı.", 404)
        temiz = misafir_alanlari(veri, mevcut.to_dict())
        self.repo.guncelle(misafir_id, **temiz)
        return {"mesaj": "Misafir güncellendi"}

    def sil(self, misafir_id):
        if not self.repo.sil(misafir_id):
            raise AppError("Misafir bulunamadı.", 404)
        return {"mesaj": "Misafir silindi"}
