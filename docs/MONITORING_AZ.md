# SmartBooking monitorinqi

Monitorinq xidmətin işləməsini və cavab müddətini müntəzəm müşahidə etməkdir. İstifadəçi üçün əlçatanlıq saytın və API-nin sorğuya cavab verməsi ilə qiymətləndirilir.

## Yoxlamalar

- `/` əsas səhifəni qaytarır.
- `/api/health` FastAPI sorğunu emal edə bilirsə `{"status":"ok"}` qaytarır.
- `/api/ready` verilənlər bazasında gözlənilən Alembic versiyasını və aktiv biznesi yoxlayır. Hazır olduqda `{"status":"ready"}`, əks halda HTTP 503 qaytarır.
- HTTP 200 uğurlu cavab, 404 tapılmayan ünvan, 429 sorğu limiti, 500 server xətası, 503 isə xidmətin hazır olmaması deməkdir.

## Docker və Uptime Kuma

İstehsal Compose faylında API hər 10 saniyədə readiness ünvanını yoxlayır. Web həmin ünvanı Nginx üzərindən yoxlayır. API üçün başlanğıc müddəti 15 saniyə, hər iki xidmət üçün uğursuz cəhd həddi 12-dir. `unless-stopped` siyasəti dayanan konteyneri yenidən başladır. Təkcə unhealthy vəziyyəti Docker tərəfindən avtomatik restart demək deyil.

Uptime Kuma istehsal Compose faylında `127.0.0.1:3001` ünvanına bağlanır və məlumatını `kuma-data` həcmində saxlayır. Konfiqurasiya edilmiş monitorların vəziyyəti bu işdə yoxlanmayıb. Səlahiyyətli operator Kuma-da əsas səhifə və readiness üçün HTTP monitorları yarada bilər.

## Yoxlama və nasazlıq

Layihənin kökündə `python scripts/check_availability.py` bir dəfə üç GET sorğusu göndərir. `--base-url` və `--timeout` ilə ünvanı və gözləmə müddətini seçmək mümkündür. Uğursuz yoxlama çıxış kodunu 1 edir.

Səlahiyyətli VM1 operatoru uyğun Compose mühitində `docker compose -f compose.production.yaml ps` ilə vəziyyəti, `docker compose -f compose.production.yaml logs --tail 100 api web` ilə son qeydləri yoxlaya bilər. Bu əmrlər üçün layihənin mövcud release mühiti tələb olunur. Əvvəl ictimai HTTPS cavabını yoxlayın, sonra health və ready nəticələrini müqayisə edin. Health işləyib ready işləmirsə, operator verilənlər bazası bağlantısını və Alembic versiyasını yoxlamalıdır. Xətanın vaxtını qeyd edin və əməliyyat təlimatına müraciət edin. İstehsalda dəyişiklik bu yoxlamanın hissəsi deyil.
