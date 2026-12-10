from app.entities.base_entity import Entity


class Rezervasyon(Entity):
    ALANLAR = ("id", "misafir_id", "oda_id", "giris_tarihi", "cikis_tarihi", "kisi_sayisi", "durum",
               "olusturma_tarihi", "misafir_ad_soyad", "oda_numarasi")
    OPSIYONEL = ("misafir_ad_soyad", "oda_numarasi")
    VARSAYILAN = {"durum": "beklemede"}
