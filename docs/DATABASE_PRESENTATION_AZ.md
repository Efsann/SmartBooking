# Verilənlər bazası təqdimatı — müəllim sualları və çıxış

## Ehtimal olunan 15 sual və cavab

1. **Niyə PostgreSQL istifadə edirsiniz?** PostgreSQL transaction, constraint və indeksləri dəstəkləyən əlaqəli DBMS-dir. SmartBooking-də görüş toqquşmasını DB səviyyəsində dayandıran GiST constraint vacib üstünlükdür.
2. **Primary key nədir?** Hər sətri unikal müəyyən edən açardır. Əsas cədvəllərdə UUID, audit cədvəlində bigint identity istifadə olunur.
3. **Foreign key nə üçündür?** Əlaqəli sətrin mövcudluğunu təmin edir və yetim məlumatın yaranmasının qarşısını alır.
4. **Tenant separation necə qorunur?** Biznes məlumatları `business_id` daşıyır. Composite FK-lər `(business_id,id)` cütünü yoxlayır, sorğular da biznes ID-si ilə süzülür.
5. **Reservation toqquşmasını nə önləyir?** API əməkdaşı kilidləyib iş saatını və ixtisası yoxlayır. `reservation_overlap` GiST exclusion constraint-i eyni əməkdaşın aktiv intervallarının kəsişməsini qadağan edir.
6. **`[start,end)` intervalı nə deməkdir?** Başlanğıc daxildir, son an daxil deyil. Bir görüş bitdiyi anda növbəti görüş başlaya bilər.
7. **İndeks nə üçün lazımdır?** Tez-tez işlənən filtrləri və sıralamaları sürətləndirir. Reservation, payment, queue, expense və audit sorğuları üçün indekslər var.
8. **Pul niyə integer qəpiklə saxlanır?** Floating-point yuvarlaqlaşdırma xətasından qaçmaq üçün. 100 qəpik 1 AZN-dir.
9. **Xidmətin qiyməti dəyişsə köhnə görüşə nə olur?** Reservation və queue ticket yaradılan andakı qiyməti snapshot kimi saxlayır.
10. **Gəlir necə hesablanır?** Faktiki gəlir `payment.amount` cəmidir və `paid_at` vaxtına aid edilir. Gələcək görüşün qiyməti forecast-dır, ödəniş sayılmır.
11. **Backup necə işləyir?** `backup.sh` custom-format dump götürür, `pg_restore --list` ilə yoxlayır, SHA-256 checksum yaradır və 14 günlük lokal saxlama qaydası tətbiq edir.
12. **Restore-u niyə ayrıca bazada yoxlayırsınız?** Backup faylının olması bərpanın işləyəcəyini sübut etmir. `restore.sh` yeni izolyasiya olunmuş DB-yə bərpa edib checksum, migration revision və biznes sayını yoxlayır.
13. **TLS nəyi qoruyur?** VM1–VM2 trafikini şifrələyir; `verify-full` CA-nı və server adını yoxlayaraq serverin kimliyini təsdiqləyir.
14. **5432 portunun rolu nədir?** PostgreSQL-in TCP portudur. Repo konfiqurasiyası VM2-də yalnız VM1-in özəl mənbə ünvanından giriş nəzərdə tutur.
15. **VM1 və VM2 necə əlaqə qurur?** VM1-dəki FastAPI VM2-nin özəl hostname/IP ünvanına TCP 5432 və TLS `verify-full` ilə qoşulur. Bu sessiyada canlı VM bağlantısı yoxlanmayıb.

## Üç dəqiqəlik təqdimat mətni

Salam. SmartBooking layihəsinin verilənlər bazası mühəndisliyi üzrə real sxemə əsaslanan SQL hesabatları, ER diaqramı və Azərbaycan dilində texniki sənədlər hazırladım.

Əvvəlcə `backend/app/`, üç Alembic migration-ını, VM2 PostgreSQL nümunə konfiqurasiyalarını və backup/restore skriptlərini araşdırdım. Repozitoriyada ayrıca ORM model faylı yoxdur. FastAPI SQLAlchemy connection üzərindən parametrli SQL işlədir, Alembic migration-ları isə PostgreSQL cədvəl, constraint və indekslərini müəyyən edir.

Əsas cədvəllərə biznes, əməkdaş, xidmət, müştəri, reservation, queue ticket, payment, expense və audit event daxildir. Bizneslər `business_id` ilə ayrılır. Composite foreign key-lər başqa biznesin əməkdaşını və ya xidmətini görüşə bağlamağa imkan vermir. Əlavə etdiyim bütün hesabat sorğuları tenant ID ilə süzülür və müştərinin adı, telefonu kimi şəxsi sahələri çıxarmır.

Reservation toqquşmalarına API və DB iki səviyyədə nəzarət edir. API əməkdaş sətrini kilidləyir, cədvəl şərtlərini, iş saatını və xidmət ixtisasını yoxlayır. PostgreSQL-in `reservation_overlap` GiST exclusion constraint-i eyni əməkdaşın aktiv intervallarının kəsişməsini qadağan edir. `[start,end)` intervalına görə görüş bitən anda növbəti görüş başlaya bilər.

Pul integer qəpiklə saxlanır. Görüş və queue bileti yaradıldığı andakı qiyməti snapshot kimi qoruyur; xidmətin qiyməti dəyişsə də tarixi dəyər dəyişmir. Faktiki gəlir qeydə alınmış ödənişlərdən hesablanır, gələcək görüşlərin forecast-i isə ayrıca göstərilir.

Tapşırıqda göstərilən quruluşa əsasən VM1 `192.168.50.10`, VM2 `192.168.50.20`, PostgreSQL 16 isə TCP 5432 istifadə edir. Tətbiq bağlantısı TLS `verify-full` ilə CA və server adını yoxlamalıdır. Backup skripti dump və checksum yaradır, restore skripti yeni izolyasiya olunmuş DB-yə bərpa edib yoxlayır. Bunlar repo-da sənədləşdirilən deployment məlumatlarıdır; bu iş zamanı canlı VM və production bağlantısı yoxlanmayıb.

Mən `DATABASE_GUIDE_AZ.md`, migration-lara əsaslanan `DATABASE_ERD.md`, yalnız SELECT işlədən `reports.sql` və bu təqdimat bələdçisini əlavə etdim. Cari Windows mühitində lokal PostgreSQL və Docker olmadığından SQL-i təcrid olunmuş DB-də icra edə bilmədim. Production-a qoşulmadım, migration-ları və tətbiqin biznes məntiqini dəyişmədim. Təşəkkür edirəm.
