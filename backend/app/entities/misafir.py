from app.entities.base_entity import Entity


class Misafir(Entity):
    ALANLAR = ("id", "ad", "soyad", "tc_pasaport_no", "telefon", "eposta", "dogum_tarihi")
