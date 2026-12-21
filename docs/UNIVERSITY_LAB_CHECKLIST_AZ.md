# SmartBooking · Universitet nümayişi

Bu siyahı Windows-da iki lokal VirtualBox VM-i üçün hazırlanıb. [Sxem, giriş və əmrlər](VIRTUALBOX_AZ.md) bölməsini açın. Nümayişdə terminalda parol, sessiya məlumatı, müştəri məlumatı və şəxsi izləmə linkini göstərməyin.

| Tələb | Faktiki nəticə | Müəllimə göstəriləcək sübut |
|---|---|---|
| İki Ubuntu VM | Yerinə yetirilib | VirtualBox-da devops-vm (4096 MB) və smartbooking-db (2048 MB) |
| SSH və klonun fərqli kimliyi | Yerinə yetirilib | 2222 və 2223 ilə qoşulub `hostname`, `sha256sum /etc/machine-id` və `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` nəticələrini müqayisə edin |
| NAT və özəl şəbəkə | Yerinə yetirilib | Hər VM-də `ip -br a`, `ip route` və digər IP-yə `ping -c 2` |
| Docker Compose, Nginx və FastAPI | Yerinə yetirilib | VM1-də `docker compose version`, `docker ps`, `curl -fsS http://127.0.0.1:8080/api/ready` |
| Baza yalnız VM2-də | Yerinə yetirilib | VM2-də `pg_lsclusters` və `ss -lnt`. VM1-də PostgreSQL konteyneri yoxdur |
| UFW, TLS və rol bölgüsü | Yerinə yetirilib | VM2-də `sudo ufw status numbered`. Yalnız 192.168.50.10-dan 5432-yə icazə var. `pg_stat_ssl` ilə TLS bağlantısını göstərin |
| Miqrasiyalar | Yerinə yetirilib | VM2-də `sudo -u postgres psql -d smartbooking -c 'SELECT version_num FROM alembic_version'` nəticəsi 0003 |
| Rezervasiya və idarəetmə | Yerinə yetirilib | Demoda yeni vaxt seçin, təsdiqləyin, şəxsi linklə dəyişin və ləğv edin. Admin panelində ləğv tarixçəsini göstərin |
| Maliyyə | Yerinə yetirilib | Demo panelində aylıq gəlir, proqnoz, xərc və mənfəəti müqayisə edin. Ödəniş olmadan gəlir yaranmır |
| Elektron növbə | Qeydiyyat, mövqe, vaxt, izləmə və ləğv sınaqdan keçib | İş qrafikinin imkan verdiyi vaxt xidmət seçib bilet alın, şəxsi izləmə səhifəsi ilə ictimai ekranı müqayisə edin. Xidmətə çağırma və tamamlama bu VM sınağında yoxlanmayıb |
| Reboot və məlumatların saxlanması | Hər iki VM-də keçib | `uptime`, `systemctl is-enabled docker`, `systemctl is-enabled postgresql`, kataloq və təkrar giriş. Windows SSH tuneli yenidən açılır |
| Monitorinq | Üç monitor UP | [Kuma](http://127.0.0.1:13001/) panelində health, ready və ictimai HTTPS nəticələrini göstərin |
| Tunelin avtomatik açılışı | VM1 rebootundan sonra təsdiqlənib | `docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' smartbooking-tunnel-1` nəticəsi unless-stopped oldu. Lokal SSH tunelləri bağlı ikən ictimai ready cavabı bərpa olundu |
| AZ və EN, açıq və tünd rejim | Yerinə yetirilib | Dili və mövzunu dəyişib səhifəni yeniləyin. Mobil və masaüstü yoxlamaları Playwright-da keçib |
| Avtomatik ehtiyat nüsxə və bərpa | Yerinə yetirilib | VM2-də `systemctl list-timers smartbooking-backup.timer` və `sudo -u postgres psql -d smartbooking_restore_1797882657 -c 'SELECT version_num FROM alembic_version'` |
| GitHub CI | Əsas buraxılış üçün keçib | [8e55a2c üçün üç uğurlu yoxlama](https://github.com/Efsann/SmartBooking/actions/runs/50826983920). Son nəticəni [main üzrə CI](https://github.com/Efsann/SmartBooking/actions/workflows/ci.yml?query=branch%3Amain) səhifəsindən yoxlayın |
| GitHub-dan avtomatik yerləşdirmə | İcra edilməyib | Kod GitHub-dan VM1-ə klonlanıb və yerində yığılıb. Lokal SSH portlarını internetə açmayın |
| Xarici domen, Cloudflare Named Tunnel və HTTPS | Yerinə yetirilib | [Sayt](https://smartbooking.dpdns.org), [API](https://smartbooking.dpdns.org/api/ready), Cloudflare-də Proxied CNAME və VM1-də `docker ps` nəticəsini göstərin |
| İctimai tətbiq sınağı | Yerinə yetirilib | Chrome-da sahib hesabı və maliyyə paneli yoxlanılıb. Rezervasiya və növbə sınaqları HTTPS ilə aparılıb. Əvvəlki texniki test ləğvləri tarixçədə saxlanıb. Universitet üçün əlavə olunan 8 xidmət və 5 mütəxəssis aktivdir |
| Əlavə xərc | Ödəniş edilməyib | Mövcud kompüter, VirtualBox və pulsuz proqramlar işlədilib. Elektrik və internet xərcləri hesablanmayıb |

## Üç tələbənin çıxışı

1. **Komanda rəhbəri** GitHub buraxılışını, rezervasiyanı, dilləri və maliyyə fərqini göstərir. Demo ilə əsas bazanın niyə ayrıldığını izah edir.
2. **Tətbiq mühəndisi** VM1, Nginx, Docker Compose, SSH tuneli və sağlamlıq yoxlamalarını nümayiş etdirir. HTTPS üçün domenin hansı mərhələdə lazım olduğunu izah edir.
3. **Baza mühəndisi** VM2-də 5432 məhdudiyyətini, TLS-i, miqrasiyanı, ehtiyat nüsxə taymerini və bərpa olunmuş bazanı göstərir.
