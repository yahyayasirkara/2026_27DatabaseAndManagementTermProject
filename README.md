# Otel Rezervasyon ve Konaklama Yönetim Sistemi

Veri Tabanı Yönetim Sistemleri dersi 2026-2027 dönem projesi.

Bir otel işletmesinin rezervasyon, konaklama (check-in/out), ödeme, ek hizmet, temizlik ve personel süreçlerini yöneten; Flask (Python) REST API'si ve MySQL veri tabanından oluşan bir otomasyon sistemidir.

## Grup Üyeleri

| Ad Soyad | Öğrenci No |
|---|---|
| Yahya Yasir Kara | 455092 |
| Abdulellah Abdulhakeem | 450744 |

## Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python 3.10+, Flask 3 |
| Veri Tabanı | MySQL 8.0.16+ (CHECK kısıtları için) |
| Bağlantı | mysql-connector-python |
| Kimlik Doğrulama | JWT (Flask-JWT-Extended), rol bazlı yetkilendirme |
| Dokümantasyon | Swagger UI (`/apidocs/`) ve Postman koleksiyonu (`docs/postman_collection.json`) |

## Mimari

```
controller (HTTP, yetki, Swagger)  ->  service (iş kuralları, doğrulama)  ->  repository / SQL  ->  MySQL (trigger, prosedür, view)
```

İş kurallarının kritik kısmı veri tabanında da zorlanır (trigger/CHECK), böylece API dışından gelen yazmalar da korunur.

## Kurulum

1. **Veri tabanı** (sırayla; MySQL 8.0.16+):
   ```bash
   mysql -u root -p < database/schema.sql      # tablolar (yeniden çalıştırılabilir: tabloları siler!)
   mysql -u root -p < database/triggers.sql
   mysql -u root -p < database/procedures.sql
   mysql -u root -p < database/views.sql
   mysql -u root -p < database/seed_data.sql   # demo veri
   ```
   Mevcut bir veri tabanını **silmeden** yükseltmek için: `database/migration_v2.sql`, ardından `database/triggers.sql` çalıştırın.

2. **Backend**:
   ```bash
   python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   cp .env.example .env                                 # değerleri doldurun (JWT_SECRET_KEY zorunlu önerilir)
   python backend/run.py
   ```
   API: `http://127.0.0.1:5000` · Swagger: `http://127.0.0.1:5000/apidocs/`

3. **Testler** (MySQL gerekmez):
   ```bash
   cd backend && python -m unittest discover -s tests -t .
   ```

## Demo hesaplar (seed_data.sql)

Tüm demo hesapların şifresi **`Demo2026!`**'dir (yalnızca geliştirme içindir; canlıda değiştirin: `PUT /api/auth/sifre`).

| Kullanıcı adı | Rol |
|---|---|
| `admin` | yönetici |
| `resepsiyon1`, `resepsiyon2` | resepsiyon |
| `serkan.simsek`, `furkan.kara`, `deniz.aksoy` ... | misafir |

## Yetki matrisi

| Uç nokta grubu | Anonim | misafir | resepsiyon | yönetici |
|---|:-:|:-:|:-:|:-:|
| Kayıt / giriş, oda tipleri (GET), müsait odalar | ✓ | ✓ | ✓ | ✓ |
| Rezervasyon oluştur | – | kendi adına, `beklemede` | ✓ | ✓ |
| Rezervasyon görüntüle / iptal | – | yalnızca kendisininki | hepsi | hepsi |
| Rezervasyon güncelle, durum değiştir | – | – | ✓ | ✓ |
| Rezervasyon / misafir / oda silme | – | – | – | ✓ |
| Misafir, oda, konaklama, ödeme, ek hizmet, temizlik | – | – | ✓ | ✓ |
| Oda tipi / oda / sezon fiyatı / ek hizmet yönetimi, personel, raporlar, loglar | – | – | – | ✓ |
| Kendi konaklama geçmişi | – | ✓ | misafir_id ile | misafir_id ile |

## İş kuralları (özet)

- **Rezervasyon durumları:** `beklemede → onaylı | iptal`, `onaylı → iptal`, `iptal → beklemede`. `tamamlandı` yalnızca **check-out** ile oluşur (API'den atanamaz, trigger de engeller). Tamamlanmış rezervasyon değiştirilemez.
- **Rezervasyon oluştururken:** geçmiş tarih, kapasite aşımı, çakışma ve **bakımdaki oda** reddedilir. Bir rezervasyon en fazla 365 gece olabilir.
- **Check-in:** rezervasyon `onaylı`, giriş tarihi gelmiş (çıkış tarihi geçmemiş) ve oda `boş` olmalıdır. Oda `dolu` olur.
- **Check-out:** `sp_checkout` tek transaction'da konaklamayı kapatır, kalan tutarı tahsil eder; oda `temizlikte`, rezervasyon `tamamlandı` olur.
- **Faturalama:** oda ücreti **rezervasyondaki geceler** üzerinden (sezon fiyatıyla) hesaplanır. Erken çıkış / uzatma için check-out öncesi rezervasyonun `cikis_tarihi` güncellenir (`PUT /api/rezervasyonlar/<id>`).
- **Ek hizmet:** birim fiyat her zaman `EkHizmet` tablosundan alınır; check-out sonrası kalem eklenemez/silinemez.
- **Ödeme:** açık konaklamada ön ödeme alınabilir; check-out sonrası ödeme kalan borcu aşamaz.
- **Oda durumu:** `dolu` yalnızca check-in ile olur; dolu oda elle değiştirilemez. Temizlik kaydı (`temizlendi`/`onaylandı`) **yalnızca `temizlikte` olan** odayı `boş` yapar.
- **Personel:** görev değişince bağlı giriş hesabının rolü de değişir (kat görevlisi olursa hesap kaldırılır). Yönetici kendini silemez / yetkisini düşüremez.
- **Güvenlik:** şifre en az 8 karakter (harf+rakam); 5 hatalı girişte 15 dk kilit (süreç içi); hata yanıtları şema bilgisi sızdırmaz; işlem yapan kullanıcı `IslemLog`'a yazılır.

## Uç noktalar

Tam liste ve istek örnekleri için Swagger UI'a (`/apidocs/`) bakın. Ana gruplar:
`/api/auth`, `/api/misafirler`, `/api/oda-tipleri`, `/api/odalar`, `/api/rezervasyonlar`, `/api/konaklamalar`
(check-in, check-out, hizmetler, ödemeler, tutar, bugün, geçmiş), `/api/ek-hizmetler`, `/api/sezon-fiyatlari`,
`/api/personel`, `/api/temizlik`, `/api/raporlar/aylik`, `/api/loglar`.

Postman koleksiyonunu yeniden üretmek için: `cd backend && python tools/postman_uret.py ../docs/postman_collection.json`

## Bilinen sınırlar

- Giriş kilidi süreç içi bellekte tutulur; birden çok sunucu/işlem çalıştırılırsa ortak bir depo (Redis vb.) gerekir.
- Her istek yeni bir MySQL bağlantısı açar (bağlantı havuzu yok); `@app_user` oturum değişkeni log için bu nedenle güvenle kullanılabilir. Havuz eklenirse oturum sıfırlaması düşünülmelidir.
- Frontend bu depoda yoktur; yalnızca REST API vardır.

## Lisans

Bu proje eğitim amaçlı geliştirilmiştir.
