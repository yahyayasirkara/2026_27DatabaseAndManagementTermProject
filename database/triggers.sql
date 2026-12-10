USE Otel_DB;
 
DELIMITER $$

-- 1) REZERVASYON ÇAKIŞMA VE KAPASİTE KONTROLÜ (INSERT)
DROP TRIGGER IF EXISTS trg_rezervasyon_cakisma_bi$$
CREATE TRIGGER trg_rezervasyon_cakisma_bi
BEFORE INSERT ON Rezervasyon
FOR EACH ROW
BEGIN
    DECLARE oda_kapasitesi INT DEFAULT NULL;
    DECLARE cakisan_sayisi INT DEFAULT 0;
    DECLARE hata_mesaji VARCHAR(200);
    DECLARE kilitli_oda_id INT DEFAULT NULL;
    DECLARE oda_durumu_rez VARCHAR(20) DEFAULT NULL;
 
    IF NEW.durum <> 'iptal' THEN
        SELECT Oda.id INTO kilitli_oda_id FROM Oda WHERE Oda.id = NEW.oda_id FOR UPDATE;
        SELECT OdaTipi.kapasite INTO oda_kapasitesi FROM Oda JOIN OdaTipi ON OdaTipi.id = Oda.oda_tipi_id WHERE Oda.id = NEW.oda_id;
 
        IF oda_kapasitesi IS NOT NULL AND (NEW.kisi_sayisi < 1 OR NEW.kisi_sayisi > oda_kapasitesi) THEN
            SET hata_mesaji = CONCAT('Kişi sayısı geçersiz. Bu oda tipinin kapasitesi: ', oda_kapasitesi);
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002, MESSAGE_TEXT = hata_mesaji;
        END IF;

        -- Bakımdaki odaya rezervasyon yapılamaz
        SELECT Oda.durum INTO oda_durumu_rez FROM Oda WHERE Oda.id = NEW.oda_id;
        IF oda_durumu_rez = 'bakımda' THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                MESSAGE_TEXT = 'Oda bakımda olduğu için rezervasyon yapılamaz.';
        END IF;

        SELECT COUNT(*) INTO cakisan_sayisi FROM Rezervasyon WHERE oda_id = NEW.oda_id
          AND durum <> 'iptal'
          AND giris_tarihi < NEW.cikis_tarihi
          AND cikis_tarihi > NEW.giris_tarihi;
 
        IF cakisan_sayisi > 0 THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45001,
                MESSAGE_TEXT = 'Oda seçilen tarihlerde dolu (çakışan rezervasyon var).';
        END IF;
    END IF;
END$$

-- 2) REZERVASYON ÇAKIŞMA, KAPASİTE VE DURUM KONTROLÜ (UPDATE)
DROP TRIGGER IF EXISTS trg_rezervasyon_cakisma_bu$$
CREATE TRIGGER trg_rezervasyon_cakisma_bu
BEFORE UPDATE ON Rezervasyon
FOR EACH ROW
BEGIN
    DECLARE oda_kapasitesi INT DEFAULT NULL;
    DECLARE cakisan_sayisi INT DEFAULT 0;
    DECLARE hata_mesaji VARCHAR(200);
    DECLARE kilitli_oda_id INT DEFAULT NULL;
    DECLARE oda_durumu_rez VARCHAR(20) DEFAULT NULL;
    DECLARE konaklama_var INT DEFAULT 0;
    DECLARE konaklama_kapali INT DEFAULT 0;

    -- Tamamlanmış (check-out yapılmış) rezervasyon hiçbir şekilde değiştirilemez
    IF OLD.durum = 'tamamlandı' AND NOT (
           NEW.durum <=> OLD.durum AND NEW.misafir_id <=> OLD.misafir_id
       AND NEW.oda_id <=> OLD.oda_id AND NEW.giris_tarihi <=> OLD.giris_tarihi
       AND NEW.cikis_tarihi <=> OLD.cikis_tarihi AND NEW.kisi_sayisi <=> OLD.kisi_sayisi) THEN
        SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
            MESSAGE_TEXT = 'Tamamlanmış rezervasyon değiştirilemez.';
    END IF;

    SELECT COUNT(*), COALESCE(SUM(gercek_cikis_zamani IS NOT NULL), 0)
      INTO konaklama_var, konaklama_kapali
      FROM Konaklama WHERE rezervasyon_id = NEW.id;

    -- 'tamamlandı' durumuna yalnızca check-out ile geçilebilir
    IF NEW.durum = 'tamamlandı' AND OLD.durum <> 'tamamlandı' AND konaklama_kapali = 0 THEN
        SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
            MESSAGE_TEXT = 'Rezervasyon yalnızca check-out işlemiyle tamamlanabilir.';
    END IF;

    -- Check-in yapılmış rezervasyonda iptal / beklemeye alma, oda-misafir-giriş tarihi değişikliği yasak
    IF konaklama_var > 0 AND OLD.durum <> 'tamamlandı' THEN
        IF NEW.durum NOT IN ('onaylı', 'tamamlandı') THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                MESSAGE_TEXT = 'Check-in yapılmış rezervasyon iptal edilemez veya beklemeye alınamaz.';
        END IF;
        IF NEW.oda_id <> OLD.oda_id OR NEW.misafir_id <> OLD.misafir_id OR NEW.giris_tarihi <> OLD.giris_tarihi THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                MESSAGE_TEXT = 'Check-in yapılmış rezervasyonun oda, misafir veya giriş tarihi değiştirilemez.';
        END IF;
    END IF;

    IF NEW.durum <> 'iptal' THEN
        SELECT Oda.id INTO kilitli_oda_id FROM Oda WHERE Oda.id = NEW.oda_id FOR UPDATE;
        SELECT OdaTipi.kapasite INTO oda_kapasitesi FROM Oda JOIN OdaTipi ON OdaTipi.id = Oda.oda_tipi_id WHERE Oda.id = NEW.oda_id;
 
        IF oda_kapasitesi IS NOT NULL AND (NEW.kisi_sayisi < 1 OR NEW.kisi_sayisi > oda_kapasitesi) THEN
            SET hata_mesaji = CONCAT('Kişi sayısı geçersiz. Bu oda tipinin kapasitesi: ', oda_kapasitesi);
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002, MESSAGE_TEXT = hata_mesaji;
        END IF;

        -- Oda değişiyorsa ya da iptal edilmiş rezervasyon yeniden açılıyorsa bakım kontrolü yap
        IF NEW.oda_id <> OLD.oda_id OR OLD.durum = 'iptal' THEN
            SELECT Oda.durum INTO oda_durumu_rez FROM Oda WHERE Oda.id = NEW.oda_id;
            IF oda_durumu_rez = 'bakımda' THEN
                SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                    MESSAGE_TEXT = 'Oda bakımda olduğu için rezervasyon yapılamaz.';
            END IF;
        END IF;

        SELECT COUNT(*) INTO cakisan_sayisi
        FROM Rezervasyon
        WHERE oda_id = NEW.oda_id
          AND durum <> 'iptal'
          AND id <> NEW.id
          AND giris_tarihi < NEW.cikis_tarihi
          AND cikis_tarihi > NEW.giris_tarihi;
 
        IF cakisan_sayisi > 0 THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45001,
                MESSAGE_TEXT = 'Oda seçilen tarihlerde dolu (çakışan rezervasyon var).';
        END IF;
    END IF;
END$$

-- 3) CHECK-IN ÖNCESİ KONTROL
DROP TRIGGER IF EXISTS trg_konaklama_checkin_kontrol_bi$$
CREATE TRIGGER trg_konaklama_checkin_kontrol_bi
BEFORE INSERT ON Konaklama
FOR EACH ROW
BEGIN
    DECLARE rez_durumu VARCHAR(20);
    DECLARE rez_oda_id INT;
    DECLARE oda_durumu VARCHAR(20);
    DECLARE rez_giris DATE;
    DECLARE rez_cikis DATE;
 
    IF NEW.gercek_cikis_zamani IS NULL THEN
        SELECT durum, oda_id, giris_tarihi, cikis_tarihi
          INTO rez_durumu, rez_oda_id, rez_giris, rez_cikis
          FROM Rezervasyon WHERE id = NEW.rezervasyon_id;
 
        IF rez_durumu IS NULL OR rez_durumu <> 'onaylı' THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                MESSAGE_TEXT = 'Check-in yapılamaz: rezervasyon onaylı durumda değil.';
        END IF;

        -- Giriş tarihinden önce ya da çıkış tarihinden sonra check-in yapılamaz
        IF DATE(NEW.gercek_giris_zamani) < rez_giris THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                MESSAGE_TEXT = 'Check-in yapılamaz: rezervasyonun giriş tarihi henüz gelmedi.';
        END IF;
        IF DATE(NEW.gercek_giris_zamani) > rez_cikis THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45002,
                MESSAGE_TEXT = 'Check-in yapılamaz: rezervasyonun çıkış tarihi geçmiş.';
        END IF;
 
        SELECT durum INTO oda_durumu FROM Oda WHERE id = rez_oda_id;
 
        IF oda_durumu <> 'boş' THEN
            SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45001,
                MESSAGE_TEXT = 'Check-in yapılamaz: oda şu anda boş değil.';
        END IF;
    END IF;
END$$

-- 4) CHECK-IN SONRASI ODAYI 'DOLU' YAP
DROP TRIGGER IF EXISTS trg_konaklama_checkin_ai$$
CREATE TRIGGER trg_konaklama_checkin_ai
AFTER INSERT ON Konaklama
FOR EACH ROW
BEGIN
    DECLARE v_oda_id INT;
    IF NEW.gercek_cikis_zamani IS NULL THEN
        SELECT oda_id INTO v_oda_id FROM Rezervasyon WHERE id = NEW.rezervasyon_id;
        UPDATE Oda SET durum = 'dolu' WHERE id = v_oda_id;
    END IF;
END$$

-- 5) CHECK-OUT SONRASI ODAYI 'TEMİZLİKTE', REZERVASYONU 'TAMAMLANDI' YAP
DROP TRIGGER IF EXISTS trg_konaklama_checkout_au$$
CREATE TRIGGER trg_konaklama_checkout_au
AFTER UPDATE ON Konaklama
FOR EACH ROW
BEGIN
    DECLARE v_oda_id INT;
    IF OLD.gercek_cikis_zamani IS NULL AND NEW.gercek_cikis_zamani IS NOT NULL THEN
        SELECT oda_id INTO v_oda_id FROM Rezervasyon WHERE id = NEW.rezervasyon_id;
        UPDATE Oda SET durum = 'temizlikte' WHERE id = v_oda_id;
        UPDATE Rezervasyon SET durum = 'tamamlandı' WHERE id = NEW.rezervasyon_id;
    END IF;
END$$

-- 6) TEMİZLİK TAMAMLANINCA ('temizlendi' veya 'onaylandı') TEMİZLİKTEKİ ODAYI 'BOŞ' YAP
--    Yalnızca 'temizlikte' durumundaki oda boşaltılır; dolu/bakımdaki oda etkilenmez.
--    'kontrol_bekliyor' henüz tamamlanmış sayılmaz.
DROP TRIGGER IF EXISTS trg_temizlik_kaydi_ai$$
CREATE TRIGGER trg_temizlik_kaydi_ai
AFTER INSERT ON TemizlikKaydi
FOR EACH ROW
BEGIN
    IF NEW.durum IN ('temizlendi', 'onaylandı') THEN
        UPDATE Oda SET durum = 'boş' WHERE id = NEW.oda_id AND durum = 'temizlikte';
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_temizlik_kaydi_au$$
CREATE TRIGGER trg_temizlik_kaydi_au
AFTER UPDATE ON TemizlikKaydi
FOR EACH ROW
BEGIN
    IF NEW.durum IN ('temizlendi', 'onaylandı') AND OLD.durum NOT IN ('temizlendi', 'onaylandı') THEN
        UPDATE Oda SET durum = 'boş' WHERE id = NEW.oda_id AND durum = 'temizlikte';
    END IF;
END$$

-- 7) SEZON FİYATI TARİH ÇAKIŞMASI KONTROLÜ (TEST 14 İÇİN)
DROP TRIGGER IF EXISTS trg_sezon_fiyati_cakisma_bi$$
CREATE TRIGGER trg_sezon_fiyati_cakisma_bi
BEFORE INSERT ON SezonFiyati
FOR EACH ROW
BEGIN
    DECLARE cakisan_sezon INT DEFAULT 0;
    SELECT COUNT(*) INTO cakisan_sezon
    FROM SezonFiyati
    WHERE oda_tipi_id = NEW.oda_tipi_id
      AND baslangic_tarihi <= NEW.bitis_tarihi
      AND bitis_tarihi >= NEW.baslangic_tarihi;

    IF cakisan_sezon > 0 THEN
        SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45001,
            MESSAGE_TEXT = 'Bu oda tipi için seçilen tarih aralığında zaten bir sezon fiyatı tanımlı.';
    END IF;
END$$

DROP TRIGGER IF EXISTS trg_sezon_fiyati_cakisma_bu$$
CREATE TRIGGER trg_sezon_fiyati_cakisma_bu
BEFORE UPDATE ON SezonFiyati
FOR EACH ROW
BEGIN
    DECLARE cakisan_sezon INT DEFAULT 0;
    SELECT COUNT(*) INTO cakisan_sezon
    FROM SezonFiyati
    WHERE oda_tipi_id = NEW.oda_tipi_id
      AND id <> NEW.id
      AND baslangic_tarihi <= NEW.bitis_tarihi
      AND bitis_tarihi >= NEW.baslangic_tarihi;

    IF cakisan_sezon > 0 THEN
        SIGNAL SQLSTATE '45000' SET MYSQL_ERRNO = 45001,
            MESSAGE_TEXT = 'Bu oda tipi için seçilen tarih aralığında zaten bir sezon fiyatı tanımlı.';
    END IF;
END$$

-- 8) İŞLEM LOG TRIGGER'LARI
DROP TRIGGER IF EXISTS trg_log_rezervasyon_ai$$
CREATE TRIGGER trg_log_rezervasyon_ai
AFTER INSERT ON Rezervasyon
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Rezervasyon', 'INSERT', NEW.id, NULL,
            JSON_OBJECT('misafir_id', NEW.misafir_id, 'oda_id', NEW.oda_id,'giris_tarihi', NEW.giris_tarihi, 'cikis_tarihi', NEW.cikis_tarihi,'kisi_sayisi', NEW.kisi_sayisi, 'durum', NEW.durum),
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$
 
DROP TRIGGER IF EXISTS trg_log_rezervasyon_au$$
CREATE TRIGGER trg_log_rezervasyon_au
AFTER UPDATE ON Rezervasyon
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Rezervasyon', 'UPDATE', NEW.id,
            JSON_OBJECT('misafir_id', OLD.misafir_id, 'oda_id', OLD.oda_id,'giris_tarihi', OLD.giris_tarihi, 'cikis_tarihi', OLD.cikis_tarihi,'kisi_sayisi', OLD.kisi_sayisi, 'durum', OLD.durum),
            JSON_OBJECT('misafir_id', NEW.misafir_id, 'oda_id', NEW.oda_id,'giris_tarihi', NEW.giris_tarihi, 'cikis_tarihi', NEW.cikis_tarihi,'kisi_sayisi', NEW.kisi_sayisi, 'durum', NEW.durum),
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$
 
DROP TRIGGER IF EXISTS trg_log_rezervasyon_ad$$
CREATE TRIGGER trg_log_rezervasyon_ad
AFTER DELETE ON Rezervasyon
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Rezervasyon', 'DELETE', OLD.id,
            JSON_OBJECT('misafir_id', OLD.misafir_id, 'oda_id', OLD.oda_id,'giris_tarihi', OLD.giris_tarihi, 'cikis_tarihi', OLD.cikis_tarihi,'kisi_sayisi', OLD.kisi_sayisi, 'durum', OLD.durum),
            NULL,
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$
 
DROP TRIGGER IF EXISTS trg_log_odeme_ai$$
CREATE TRIGGER trg_log_odeme_ai
AFTER INSERT ON Odeme
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Odeme', 'INSERT', NEW.id, NULL,
            JSON_OBJECT('konaklama_id', NEW.konaklama_id, 'tutar', NEW.tutar, 'odeme_turu', NEW.odeme_turu),
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$
 
DROP TRIGGER IF EXISTS trg_log_odeme_au$$
CREATE TRIGGER trg_log_odeme_au
AFTER UPDATE ON Odeme
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Odeme', 'UPDATE', NEW.id,
            JSON_OBJECT('konaklama_id', OLD.konaklama_id, 'tutar', OLD.tutar,'odeme_turu', OLD.odeme_turu),
            JSON_OBJECT('konaklama_id', NEW.konaklama_id, 'tutar', NEW.tutar,'odeme_turu', NEW.odeme_turu),
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$
 
DROP TRIGGER IF EXISTS trg_log_odeme_ad$$
CREATE TRIGGER trg_log_odeme_ad
AFTER DELETE ON Odeme
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Odeme', 'DELETE', OLD.id,
            JSON_OBJECT('konaklama_id', OLD.konaklama_id, 'tutar', OLD.tutar, 'odeme_turu', OLD.odeme_turu),
            NULL,
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$
 

DROP TRIGGER IF EXISTS trg_log_konaklama_ai$$
CREATE TRIGGER trg_log_konaklama_ai
AFTER INSERT ON Konaklama
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Konaklama', 'INSERT', NEW.id, NULL,
            JSON_OBJECT('rezervasyon_id', NEW.rezervasyon_id, 'gercek_giris_zamani', NEW.gercek_giris_zamani, 'gercek_cikis_zamani', NEW.gercek_cikis_zamani, 'toplam_tutar', NEW.toplam_tutar),
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$

DROP TRIGGER IF EXISTS trg_log_konaklama_au$$
CREATE TRIGGER trg_log_konaklama_au
AFTER UPDATE ON Konaklama
FOR EACH ROW
BEGIN
    INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
    VALUES ('Konaklama', 'UPDATE', NEW.id,
            JSON_OBJECT('gercek_cikis_zamani', OLD.gercek_cikis_zamani, 'toplam_tutar', OLD.toplam_tutar),
            JSON_OBJECT('gercek_cikis_zamani', NEW.gercek_cikis_zamani, 'toplam_tutar', NEW.toplam_tutar),
            LEFT(COALESCE(@app_user, 'SISTEM'), 50));
END$$

DROP TRIGGER IF EXISTS trg_log_oda_au$$
CREATE TRIGGER trg_log_oda_au
AFTER UPDATE ON Oda
FOR EACH ROW
BEGIN
    IF NOT (OLD.durum <=> NEW.durum) THEN
        INSERT INTO IslemLog (tablo_adi, islem_turu, kayit_id, eski_deger, yeni_deger, kullanici)
        VALUES ('Oda', 'UPDATE', NEW.id,
                JSON_OBJECT('durum', OLD.durum),
                JSON_OBJECT('durum', NEW.durum),
                LEFT(COALESCE(@app_user, 'SISTEM'), 50));
    END IF;
END$$
 
DELIMITER ;
