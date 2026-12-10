# Değişiklikler (v2)

Bu sürüm, kod incelemesinde bulunan hataların tamamını giderir. Doğrulama durumu: **48 otomatik test geçiyor**
(`backend/tests`); SQL değişiklikleri (trigger/şema/seed) bu ortamda **MySQL çalıştırılamadığı için canlıda denenmedi**
— teslimden önce aşağıdaki "Doğrulama listesi"ni çalıştırın.

## Kritik düzeltmeler
| # | Sorun | Düzeltme |
|---|---|---|
| 1 | `konaklama_controller` serviste olmayan metotları çağırıyordu (check-in/out çalışmıyordu) | Controller servisle hizalandı; `gunluk_liste`, `gecmis` yazıldı; eksik `hizmet_sil` ve ödeme ekleme route'ları eklendi. Regresyon testi: controller'ların çağırdığı her servis metodu var mı? |
| 2 | `GET /api/odalar` → `TypeError` (`Oda` `kapasite` kabul etmiyordu) | Entity'ler `Entity` tabanına taşındı; fazladan sütun artık çökertmiyor |
| 3 | `GET /api/oda-tipleri` → `TypeError` (`ad/taban_fiyat` ≠ tablo `tip_adi/temel_fiyat`) | `OdaTipi` ve repository tablo sütunlarına göre yeniden yazıldı |
| 4 | Oda `temizlikte` kalınca `boş` olamıyordu (temizlik API'si yok) | `/api/temizlik` eklendi |
| 5 | `PUT /rezervasyonlar` eksik alanı sıfırlıyordu (`durum→beklemede`, `kisi→1`) | Kısmi güncelleme (gönderilmeyen alan korunur) |
| 6 | Seed şifresi bilinmiyordu | 13 hesap, her biri ayrı tuzla `Demo2026!` ile yeniden hash'lendi |
| 7 | misafir/oda/oda tipi/rezervasyon controller'ları yetkisizdi | Rol matrisi uygulandı (bkz. README); misafir yalnızca kendi kaydını görür |

## İş mantığı
- Bakımdaki odaya rezervasyon (trigger + servis), geçmiş tarihe rezervasyon, geliştirilmiş tarih/süre doğrulaması.
- Check-in tarih kontrolü (trigger): giriş tarihinden önce / çıkış tarihinden sonra yapılamaz.
- Rezervasyon durum makinesi; `tamamlandı` yalnızca check-out ile (API + trigger); check-in'li rezervasyon iptal edilemez.
- Temizlik trigger'ı yalnızca `temizlikte` odayı boşaltır; `onaylandı` da tamamlanmış sayılır; `kontrol_bekliyor` sayılmaz.
- `hizmet_sil` check-out sonrası engellendi; `birim_fiyat` istemciden alınmaz; ödeme borcu aşamaz.
- Personel görev değişince `Kullanici.rol` senkronlanır; kat görevlisine hesap açılamaz; yönetici kendini silemez.
- Oda durumu: `dolu` elle atanamaz / dolu oda elle değiştirilemez.

## Hata yönetimi, güvenlik, kalite
- Tüm hatalar `{"hata": ...}` JSON; FK/NOT NULL/CHECK/tip hataları 400/409; şema bilgisi sızmaz.
- Gövde yok/hatalı JSON, `int()`/`float()`/`KeyError` kaynaklı 500'ler 400'e çevrildi (`http_utils.py`).
- Şifre politikası, kullanıcı adı/e-posta/telefon/TC doğrulaması, giriş kilidi, zamanlama eşitleme.
- `JWT_SECRET_KEY` zayıf varsayılanı kaldırıldı; `debug` artık `FLASK_DEBUG` ile; `GET /api/auth/profil`, `PUT /api/auth/sifre` eklendi.
- Denetim günlüğü: işlem yapan kullanıcı artık tüm repository/servislerde `@app_user` olarak yazılır; `Konaklama` ve `Oda.durum` için log trigger'ları eklendi; `/api/loglar`, `/api/raporlar/aylik` eklendi.
- Tek `get_db_connection` (4 kopya kaldırıldı); tüm yazmalarda rollback.
- Swagger: tüm 59 uç noktaya YAML dokümantasyon + Bearer; Postman koleksiyonu üretildi.

## Veri tabanı
- `schema.sql` yeniden çalıştırılabilir; CHECK kısıtları (tutar, adet, kapasite, fiyat, kişi sayısı, konaklama zamanı); gereksiz indeksler kaldırıldı, yenileri eklendi.
- `DB_NAME` varsayılanı `Otel_DB` ile hizalandı. `migration_v2.sql` mevcut veri tabanını yükseltir.
- Seed sonunda oda 5 `bakımda`, oda 10 `temizlikte` olarak sabitlenir.

## Repo
- `app.py` (deneme dosyası) ve izlenen `.pyc` dosyaları kaldırıldı; görseller `docs/` altına taşındı
  (`Hastane otomasyonu odevi.png` başka bir projeye ait görünüyor — silmek size kalmış).

## Bilinçli olarak değiştirilmeyen davranış
Faturalama rezervasyon gecelerine göre yapılır (erken çıkış iadesi yok). Bu bir iş kuralı kararıdır; erken çıkış/uzatma için
rezervasyonun `cikis_tarihi` güncellenmelidir (README'de belirtildi).

## Doğrulama listesi (MySQL'de bir kez çalıştırın)
1. `schema.sql` → `triggers.sql` → `procedures.sql` → `views.sql` → `seed_data.sql` hatasız tamamlanmalı.
2. `SELECT id, durum FROM Oda WHERE id IN (5,10,14,20);` → `5 bakımda, 10 temizlikte, 14 dolu, 20 dolu`.
3. `admin / Demo2026!` ile giriş → `GET /api/odalar` ve `GET /api/oda-tipleri` 200.
4. Check-out: `POST /api/konaklamalar/<id>/check-out` → oda `temizlikte`, rezervasyon `tamamlandı`; sonra `POST /api/temizlik` ile oda `boş`.
5. `UPDATE Rezervasyon SET durum='tamamlandı' WHERE id=198;` → `45002` hatası vermeli.
