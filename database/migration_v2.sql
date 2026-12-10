-- migration_v2.sql
-- Mevcut (zaten kurulu) bir veritabanını yeni sürüme yükseltir. Verileri SİLMEZ.
-- Çalıştırma sırası:
--   1) bu dosya   2) triggers.sql   (değişen trigger'ları yeniden oluşturur, yeni log trigger'larını ekler)
-- Sıfırdan kurulumda bu dosyaya gerek yoktur (schema.sql zaten içerir).
-- Not: ALTER TABLE ... ADD CONSTRAINT, mevcut veri kısıta uymuyorsa hata verir; hata verirse önce veriyi düzeltin.

USE Otel_DB;

ALTER TABLE OdaTipi         ADD CONSTRAINT chk_oda_tipi_kapasite CHECK (kapasite > 0),
                            ADD CONSTRAINT chk_oda_tipi_fiyat    CHECK (temel_fiyat >= 0);
ALTER TABLE SezonFiyati     ADD CONSTRAINT chk_sezon_fiyat       CHECK (gecelik_fiyat >= 0);
ALTER TABLE Rezervasyon     ADD CONSTRAINT chk_rezervasyon_kisi  CHECK (kisi_sayisi > 0);
ALTER TABLE Konaklama       ADD CONSTRAINT chk_konaklama_zaman   CHECK (gercek_cikis_zamani IS NULL OR gercek_cikis_zamani >= gercek_giris_zamani);
ALTER TABLE EkHizmet        ADD CONSTRAINT chk_ek_hizmet_fiyat   CHECK (birim_fiyat >= 0);
ALTER TABLE KonaklamaHizmeti ADD CONSTRAINT chk_kh_adet          CHECK (adet > 0),
                            ADD CONSTRAINT chk_kh_fiyat          CHECK (birim_fiyat >= 0);
ALTER TABLE Odeme           ADD CONSTRAINT chk_odeme_tutar       CHECK (tutar > 0);

-- Gereksiz (UNIQUE ile zaten var olan) indeksleri kaldır, yenilerini ekle
DROP INDEX idx_misafir_eposta ON Misafir;
DROP INDEX idx_oda_numarasi ON Oda;
CREATE INDEX idx_rezervasyon_oda_tarih ON Rezervasyon (oda_id, giris_tarihi, cikis_tarihi);
CREATE INDEX idx_islemlog_tablo_kayit ON IslemLog (tablo_adi, kayit_id);
CREATE INDEX idx_islemlog_tarih ON IslemLog (islem_tarihi);
