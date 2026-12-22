# SmartBooking verilənlər bazası bələdçisi

## Əhatə və sübut səviyyəsi

Bu sənəd `backend/migrations/versions/0001_initial.py`–`0003_final_release.py`, `backend/app/` SQL sorğuları və repozitoriyadakı VM2/əməliyyat faylları ilə tutuşdurulub. Layihədə ayrıca ORM model faylı yoxdur: FastAPI SQLAlchemy `Connection` və parametrli SQL istifadə edir; sxemi Alembic migration-ları yaradır.

| Məlumat | Mənbə və status |
|---|---|
| VM1 Ubuntu 24.04 `192.168.50.10`, VM2 Ubuntu 24.04 `192.168.50.20`, PostgreSQL 16, TCP 5432 | Tapşırıqda verilmiş deployment məlumatıdır; bu iş zamanı VM-lərə qoşulub yoxlanmayıb. |
| TLS `verify-full`, Baku vaxtı, `btree_gist`, backup timer və restore qaydası | Repozitoriyadakı konfiqurasiya nümunələri və runbook-da sənədləşdirilib; cari canlı vəziyyət bu işdə ayrıca təsdiqlənməyib. |
| Cədvəllər, sütunlar, əlaqələr, məhdudiyyətlər, indekslər və tətbiq hesabat məntiqi | Repozitoriyanın mənbə kodu və Alembic migration-larından yoxlanıb. Bu, canlı bazanın introspeksiyası deyil. |
| Bu işdəki yeni SQL-in PostgreSQL-də icrası | Windows mühitində `psql`, `pg_isready`, Docker və işlək PostgreSQL xidməti tapılmadı; SQL izolyasiya olunmuş lokal DB-də icra edilməyib. Production-a qoşulmayıb. |

## Arxitektura və bağlantı

Təsvir olunan quruluşda VM1-də veb tətbiq və FastAPI, VM2-də PostgreSQL işləyir. FastAPI host, port, DB adı, istifadəçi, parol və TLS parametrlərini mühit dəyişənlərindən alır. Production konfiqurasiyası `DB_SSLMODE=verify-full` və `DB_SSLROOTCERT` CA sertifikatını tələb edir. TLS trafiki şifrələyir; `verify-full` CA-nı və server adını yoxlayaraq qarşı tərəfin kimliyini təsdiqləyir. VM2-nin `pg_hba.conf` nümunəsi və firewall runbook-u TCP 5432-yə yalnız VM1-in özəl ünvanından icazə verməyi nəzərdə tutur.

`sb_owner` sxemin sahibi, `sb_app` isə tətbiq üçün məhdud runtime roludur. Miqrasiyalar owner tərəfindən tətbiq olunur; tətbiqin runtime rolu sxemi idarə etmək üçün istifadə edilmir. Bu yanaşma `bootstrap.sql`, `runtime-grants.sql`, `postgresql.conf.example`, `pg_hba.conf.example` və production Compose konfiqurasiyasında təsvir edilib.

## Cədvəllər və təyinatı

| Cədvəl | Təyinatı |
|---|---|
| `business` | Biznes/tenant, slug, aktivlik, əlaqə məlumatı, açılış saatı və bildiriş parametrləri. |
| `admin_user`, `admin_session` | Biznesə bağlı owner/staff hesabları və vaxtı bitən admin sessiyaları. Şifrə hash, sessiya tokeni hash şəklindədir. |
| `rate_bucket` | Giriş cəhdlərini məhdudlaşdırmaq üçün vaxt pəncərəsi və sayğac. |
| `employee`, `employee_photo` | Mütəxəssislər, bio/title və məhdud ölçülü profil şəkli. |
| `service_category`, `service`, `employee_service` | Xidmət kateqoriyası, adı/təsviri, müddəti, qəpiklə qiyməti, aktivlik və əməkdaşın ixtisas əlaqəsi. |
| `work_shift` | Əməkdaşın həftə günü və dəqiqə ilə başlanğıc/son iş intervalı. |
| `customer` | Biznes daxilində ad, telefon, qeyd və yaradılma vaxtı. Telefon biznes daxilində təkrarlanmır. |
| `reservation` | Görüş və ya təqvim bloku (`appointment`/`block`), status, vaxt, qiymət snapshot-u və izləmə hash-i. |
| `queue_counter`, `queue_ticket` | Biznes və gün üzrə nömrə sayğacı, müştəri bileti, əməkdaş, xidmət, status və qiymət snapshot-u. |
| `payment` | Görüş və ya bilet üzrə faktiki ödəniş, üsul, məbləğ (qəpik), qeydiyyata alan əməkdaş və vaxt. |
| `audit_event` | Biznes üzrə əməliyyat auditi: istifadəçi, obyekt və vaxt metadatası. |
| `expense_category`, `expense` | Xərc kateqoriyası, Bakı biznes tarixi, məbləğ (qəpik) və təsvir. |
| `notification_event` | Görüş/bilet bildirişinin növü, çatdırılma statusu və vaxtı. |
| `demo_seed_version` | Hər biznes üzrə demo başlanğıc məlumatlarının versiyasını saxlayır. |

## Primary key, foreign key və əlaqələrin sayı

Əsas obyekt cədvəlləri UUID primary key istifadə edir. `audit_event.id` bigint identity-dir; `rate_bucket` `(scope, principal, bucket)`, `queue_counter` `(business_id, day)`, `employee_service` isə `(business_id, employee_id, service_id)` mürəkkəb primary key-lərinə malikdir. Ətraflı PK/FK və əlaqələr [DATABASE_ERD.md](DATABASE_ERD.md) faylındadır.

Bir biznesdə çoxlu əməkdaş, xidmət, müştəri, görüş, queue bileti, ödəniş, xərc, audit və admin hesabı ola bilər. `employee_service` əməkdaş və xidməti çoxdan-çoxa əlaqələndirir. Görüş biznes daxilində əməkdaş, müştəri və xidmətə bağlıdır. Queue bileti müştəri və xidmətə, varsa əməkdaşa bağlıdır. Ödəniş ya görüşə, ya da queue biletinə bağlanır; hər bir mənbə üzrə ən çox bir ödəniş mümkündür. `employee_photo` əməkdaşla seçimli birə-bir əlaqəlidir.

Bir çox FK `(business_id, id)` cütünü yoxlayır. Beləliklə, başqa tenant-ın əməkdaşını, xidmətini, müştərisini və ya admin hesabını əlaqələndirmək mümkün olmur. `service_category` üçün seçimli FK də biznes ID-sini birlikdə yoxlayır.

## Görüş toqquşmalarının qarşısı, constraint və indekslər

`reservation_overlap` GiST exclusion constraint eyni biznes və əməkdaş üçün `pending`, `confirmed`, `serving` və `blocked` intervalarının kəsişməsini qadağan edir. `[start,end)` intervalında bitmə anı daxil deyil, buna görə ardıcıl görüşlər yanaşı başlaya bilər. Migration `btree_gist` genişlənməsindən istifadə edir. API əlavə olaraq əməkdaş sətrini kilidləyib iş saatını, ixtisası və məşğul intervalları yoxlayır; DB constraint-i API yoxlamasından yayınan yazını da dayandırır.

`shift_overlap` üst-üstə düşən iş növbələrini qadağan edir. Müddət, qiymət, məbləğ, həftə günü, vaxt, status və görüşün başlanğıc/sonu üçün `CHECK` qaydaları var. Queue partial unique indeksləri bir əməkdaşda eyni vaxtda aktiv serving/called biletini və bir müştərinin həmin gündə aktiv biletini məhdudlaşdırır. Müştəri telefonu biznes daxilində, queue nömrəsi isə business/day/number üzrə unikaldır.

Əsas indekslər: `reservation_calendar(business_id, starts_at)`, `payment_report(business_id, paid_at)`, `queue_board(business_id, day, status, number)`, `employee_service_by_service`, `expense_day`, `notification_recent` və `audit_history`. Kateqoriya adı, admin e-poçtu və sessiyanın bitmə vaxtı üçün də constraint və indekslər var.

## Müştəri, queue və şəxsi məlumat

Müştəri biznes tenant-ı daxilində saxlanır və telefon nömrəsi biznes daxilində təkrarlanmır. Queue sayğacı biznes və Bakı günü üzrə artır. Biletdə xidmət, qiymət, müddət, status, gün/nömrə və lazım gəldikdə əməkdaş olur; `called` statusunun çağırış müddəti var. Gözləmə hesablaması iş növbəsi, ixtisas, mövcud görüş və digər biletləri nəzərə alır.

Tracking token-in ilkin dəyəri DB-də saxlanmır, yalnız `tracking_hash` saxlanır. Hesabat SQL-i müştəri adını və telefonunu göstərmir; müştəri statistikası toplu saylardır. Audit cədvəlində raw request body və tracking token yox, əməliyyat metadatası saxlanır.

## Gəlir və qiymət hesablaması

Pul integer qəpiklə saxlanır. Görüş və queue bileti yaradılarkən `price` snapshot edilir; xidmət qiyməti sonradan dəyişsə, tarixi məbləğ dəyişmir. Faktiki gəlir `paid_at` vaxtı üzrə `payment.amount` cəmidir. Ödənişsiz görüş faktiki gəlirə daxil deyil.

Forecast pending/confirmed/serving statuslı, hələ bitməmiş görüşlərin qiymət snapshot-undan ayrıca hesablanır. Xərc hesabat dövrünə Bakı biznesinin `day` sütunu ilə daxil olur. Layihənin finance məntiqində xalis nəticə = faktiki ödəniş − xərc; forecast faktiki gəlirə qatılmır.

`infra/vm2/reports.sql` ümumi və bugünkü görüşləri, tamamlanmış/ləğv edilmiş görüşləri, aylıq faktiki ödənişi, populyar xidmətləri, əməkdaş göstəricilərini, müştəri və queue toplu statistikasını çıxarır. Hər sorğu tenant ID parametrinə görə süzülür, yalnız SELECT işlədilir və müştərinin şəxsi sahələri göstərilmir.

## Məlumatın saxlanması və təhlükəsizlik

PostgreSQL görüş, queue, müştəri, ödəniş, xərc, admin sessiyası və audit üçün əsas davamlı saxlamadır. SQLAlchemy connection pool saxlanma bazası deyil. Sessiya və tracking secret-in digest-i saxlanır; parollar Argon2 hash-i ilə yoxlanır. API icazələri, tenant filtrləri, composite FK və məhdud DB runtime rolu əlavə müdafiə yaradır. Runtime rola sxem sahibliyi və DDL hüququ verilməməlidir.

Parol, TLS private key, tunnel credential, backup və dump faylları Git-ə əlavə edilmir. PostgreSQL nümunəsi TLS 1.2 və yuxarı, SCRAM-SHA-256, özəl listener və icazəli VM1 source address-ını göstərir. `DB_HOST` adı TLS sertifikatının SAN adı ilə uyğun olmalıdır.

## Ehtiyat nüsxə, bərpa və PostgreSQL xidməti

`infra/vm2/backup.sh` custom-format `pg_dump` alır, dump strukturunu `pg_restore --list` ilə yoxlayır, SHA-256 yaradır və 14 gündən köhnə lokal arxivləri silir. Repo-da `smartbooking-backup.timer` hər gün 02:30 Asia/Baku vaxtında `smartbooking-backup.service` başladacaq şəkildə qurulub. Bu iş zamanı VM2-də aktiv timer yoxlanmayıb.

`infra/vm2/restore.sh` checksum və dump-i yoxlayaraq yalnız yeni `smartbooking_restore_*` bazasına bərpa edir. Alembic revision və business sətrlərinin sayını yoxlayır. Bu, canlı DB-ni əvəz edən cutover deyil. Recovery-dən əvvəl ayrı bazada bərpa məşqi, yeni backup və təsdiqlənmiş texniki xidmət planı lazımdır.

Ubuntu VM2-də xidmət statusu `sudo systemctl status postgresql` ilə yoxlanır; səlahiyyətli operator lazım olduqda `sudo systemctl start|stop|restart postgresql` işlədə bilər. Sonra listener, VM1 readiness/TLS bağlantısı və systemd backup timer statusu yoxlanmalıdır. Bu işdə VM2-də xidmət əmri işlədilməyib.

## Bu işin yoxlanması

Sxem və Mermaid əlaqələri migration-larla, SQL məntiqi backend-in mövcud sorğuları ilə tutuşdurulub. Bu Windows mühitində lokal PostgreSQL client/xidməti və Docker olmadığı üçün yeni hesabat SQL-i ayrıca DB-də icra edilməyib. Production-da test aparılmayıb. Nəticə `TEST_RESULTS.md`-də qeyd olunub.
