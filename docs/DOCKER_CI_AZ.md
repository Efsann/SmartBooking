# Docker və CI

Docker image tətbiqin işləməsi üçün faylları və asılılıqları saxlayan şablondur. Konteyner həmin image əsasında işləyən proses mühitidir.

## Image-lər

Frontend Dockerfile əvvəl Node 24 mərhələsində `npm ci` və `npm run build` işlədir. Son mərhələ Nginx üzərinə `dist` fayllarını köçürür və 8080 portunu elan edir. Bu, çoxmərhələli build nümunəsidir.

Backend Python 3.13 image-ində asılılıqları, tətbiqi və Alembic miqrasiyalarını yerləşdirir. Uvicorn 8000 portunda işləyir. Backend bir build mərhələsindən istifadə edir.

## Compose

Lokal Compose `db`, `migrate`, `api`, `web` xidmətlərini başladır. PostgreSQL məlumatı `db-data` həcmində saxlayır. Lokal web portu standart olaraq 127.0.0.1:8080, DB portu 127.0.0.1:5432-dir. İstehsalda DB VM2-dədir. VM1-də API, web, tunnel və Kuma işləyir. Miqrasiya ops profili ilə başladılır.

İstehsalda `app` şəbəkəsi API ilə web arasında əlaqə yaradır. `ingress` tunnel və web üçün, `monitor` isə web və Kuma üçün ayrılıb. Nginx statik faylları verir və `/api/` sorğularını `api:8000` ünvanına yönləndirir.

Lokal mühitdə `APP_ORIGIN`, `BUSINESS_SLUG`, `DB_HOST`, `DB_NAME`, `DB_USER` və `DB_PASSWORD` backend konfiqurasiyasına təsir edir. İstehsalda `RELEASE_TAG`, `DB_PRIVATE_ADDRESS` və runtime env faylı istifadə olunur. Məxfi dəyərləri Git-ə əlavə etməyin.

## GitHub Actions

CI push və pull request zamanı PostgreSQL testlərini, frontend testlərini, build və Playwright qəbul yoxlamalarını işlədir. Konteyner job-u AMD64 üçün ubuntu-24.04, ARM64 üçün ubuntu-24.04-arm runner-də Compose konfiqurasiyasını və image build-lərini yoxlayır.

CI dəyişiklikləri yoxlayır. CD təsdiqlənmiş buraxılışı çatdırır. Deploy workflow əl ilə başladılır və main üçün CI-ni təkrar çağırır. Sonra mənbə arxivi SSH ilə VM1-ə göndərilir. Qəbul skripti arxivin checksum dəyərini yoxlayır və release qovluğuna açır. Aktivləşdirmə skripti image-ləri qurur, miqrasiyanı işlədir və readiness yoxlamasından sonra cari release göstəricisini yeniləyir. Bu sənədin hazırlanması zamanı deploy başladılmayıb.
