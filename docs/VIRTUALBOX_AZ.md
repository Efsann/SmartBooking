# SmartBooking v1.2 · İki VM və Cloudflare Named Tunnel

[İctimai sayt](https://smartbooking.dpdns.org) və [idarəetmə paneli](https://smartbooking.dpdns.org/admin) eyni Windows kompüterindəki iki Ubuntu 24.04.5 LTS sistemi üzərində işləyir. İlkin buraxılış [main, 8e55a2c](https://github.com/Efsann/SmartBooking/commit/8e55a2c30aaa9c06d66c7f7f740711eaf46ac283) versiyasından yığılıb. Lokal demo ayrıca bazaya qoşulur.

```mermaid
flowchart TB
  user(["İstifadəçi · Windows brauzeri"])
  git["GitHub · Efsann/SmartBooking<br/>main"] -->|"git push"| ci["GitHub Actions<br/>Testlər · AMD64 · ARM64"]
  ci -->|"Yoxlanmış commit"| operator["Windows · Vite build · SHA-256"]
  public(["İnternet istifadəçisi"]) -->|"DNS"| dns["smartbooking.dpdns.org<br/>CNAME · Proxied<br/>b2e387ad-b151-4f4c-b721-ff575b226f57.cfargotunnel.com"]
  public -->|"HTTPS · 443"| cf["Cloudflare · Edge TLS"]
  dns -.-> cf
  subgraph win["Windows · VirtualBox · 12 GB RAM"]
    direction TB
    ssh["Windows OpenSSH · 127.0.0.1<br/>18080 demo · 8443 TLS · 13001 monitorinq"]
    subgraph app["VM1 · devops-vm / smartbooking-app · 4 GB · 192.168.50.10"]
      direction LR
      host["SSH :22 · Docker Engine<br/>Compose 2.40.3"]
      tls["Lokal Nginx · TLS :8443"]
      web["Nginx + React · web:8080<br/>172.30.243.3"]
      api["FastAPI :8000 · sb_app"]
      dw["Demo Nginx + React<br/>8081 → 8080"]
      da["Demo FastAPI :8000<br/>sb_demo_app"]
      kuma["Uptime Kuma :3001"]
      tunnel["cloudflared · smartbooking<br/>172.30.243.2"]
      host --> tls --> web --> api
      host --> dw --> da
      host --> kuma
      kuma -->|"GET /api/health · /api/ready"| web
      tunnel -->|"http://web:8080"| web
    end
    subgraph db["VM2 · smartbooking-db · 2 GB · 192.168.50.20"]
      dbssh["VM2 OpenSSH"]
      pg[("PostgreSQL 16.16 · TCP 5432<br/>smartbooking · smartbooking_demo")]
      backup["systemd · pg_dump + SHA-256<br/>02:30 · Asia/Baku"]
      pg --> backup
    end
    ssh -->|"2222 → 22"| host
    ssh -->|"2223 → 22 · inzibatçı"| dbssh
    dbssh --> pg
    api -->|"smartbooking-net · TLS 1.3"| pg
    da -->|"smartbooking-net · TLS 1.3"| pg
  end
  user --> ssh
  git -->|"git clone / fetch · HTTPS 443"| host
  operator -->|"SSH / SCP · 2222 → 22"| host
  tunnel <-->|"Named Tunnel · QUIC UDP 7844"| cf
  classDef real fill:#e6f6ee,stroke:#087553,color:#103f33
  classDef edge fill:#fff4db,stroke:#ad7300,color:#714900
  classDef data fill:#e9f0fc,stroke:#264d8d,color:#172f54
  class web,api,dw,da,host,ssh,tls,kuma real
  class dns,cf,tunnel,public edge
  class pg,backup,dbssh data
```

## Yalnız lokal demo üçün giriş

1. VirtualBox-da əvvəlcə **smartbooking-db**, sonra **devops-vm** işləməlidir. Ubuntu daxilində sistem xidmətləri özləri başlayır. Windows işə düşəndə VM-lərin avtomatik başladılması ayrıca konfiqurasiya edilməyib.
2. Lokal demo və monitorinq üçün Windows PowerShell-də layihənin qovluğuna keçin və SSH tunelini açın. İctimai sayt bu əmrdən asılı deyil.

```powershell
Set-Location C:\Projects\SmartBooking
.\infra\windows\Connect-Lab.ps1
```

3. [Demo sayt](http://127.0.0.1:18080/), [rezervasiya](http://127.0.0.1:18080/book), [növbə](http://127.0.0.1:18080/queue), [ekran](http://127.0.0.1:18080/display) və [idarəetmə panelini](http://127.0.0.1:18080/admin) bu kompüterdə açın. Brauzerdə ünvanı olduğu kimi işlədin. Sorğuların Origin yoxlaması host adına və porta həssasdır. Windows-da əvvəlki 8080 portu VirtualBox demosundan ayrıdır.

Ekran paylaşımı zamanı parolu, sessiya kukisini və şəxsi izləmə linklərini göstərməyin.

## İki mühitin sərhədi

VM1-də `~/SmartBooking` Git klonudur. `/opt/smartbooking/current` SHA ilə ayrılan buraxılışa keçiddir. Buraxılışın mənbə faylları 022 umask ilə çıxarılır ki, konteynerdə adi istifadəçi onları oxuya bilsin. Şifrə saxlayan fayllar 0600, onların qovluqları 0700 rejimindədir. Lokal buraxılışı mövcud Docker operatoru `efsan` idarə edir. GitHub-a VM açarı verilməyib.

| Parametr | Əsas mühit | Tədris demosu |
|---|---|---|
| Compose layihəsi | smartbooking | smartbooking-demo |
| Konfiqurasiya | /opt/smartbooking/state | /opt/smartbooking/demo |
| VM1 girişi | 127.0.0.1:8080 və lokal TLS 8443 | 127.0.0.1:8081 |
| VM2 bazası | smartbooking | smartbooking_demo |
| Tətbiq rolu | sb_app | sb_demo_app |
| Miqrasiya rolu | sb_owner | sb_demo_owner |
| Məlumat | 8 aktiv xidmət, 5 mütəxəssis | Nümunə kataloqu və sınaq qeydləri |

Əsas mühitdə `compose.production.yaml` işləyir. Lokal TLS üçün əlavə `state/local-https.yaml` konfiqurasiyası var. Docker şəbəkəsində Nginx sorğuları API-yə yönəldir. HTTPS sertifikatının açıq nüsxəsi Windows-da `.local/deployment/localhost.crt` faylıdır. Bu sertifikata yalnız sınaq sorğusunda etibar edilir. Brauzerdə sertifikat xəbərdarlığını keçməyin. Nümayiş üçün yuxarıdakı 18080 portundan istifadə edin.

Demo eyni Docker təsvirləri, ayrıca `demo/override.yaml`, ayrıca şəbəkə və demo rollarına uyğunlaşdırılmış icazələrlə qurulub. İlkin nümunələr yalnız bu bazada `demo`, `demo-v11`, `demo-v12` əmrləri ilə yaradılıb. Universitet nümayişi üçün ictimai kataloq ayrıca idarəetmə API-si ilə doldurulub. Səkkiz xidmət, beş uydurma mütəxəssis və doqquz ixtisas uyğunluğu aktivdir. Bütün iş qrafikləri həftənin yeddi günü Bakı vaxtı ilə 09:00–21:00-dır.

## Yoxlama əmrləri

Windows-da layihə qovluğundan aşağıdakı əmrləri işlədin. SSH açarının etibar yoxlamasını söndürməyin.

```powershell
$key = "$HOME\.ssh\devops-vm_ed25519"
ssh -i $key -o StrictHostKeyChecking=yes -p 2222 efsan@127.0.0.1 'hostname; ip -br a; docker ps; curl -fsS http://127.0.0.1:8080/api/ready'
ssh -i $key -o StrictHostKeyChecking=yes -o UserKnownHostsFile=.local/deployment/known_hosts -p 2223 efsan@127.0.0.1 'hostname; ip -br a; pg_lsclusters; ss -lnt | grep 5432; systemctl list-timers smartbooking-backup.timer'
Invoke-RestMethod http://127.0.0.1:18080/api/ready
```

Hər iki sistemdə `enp0s3` NAT vasitəsilə internetə, `enp0s8` isə `smartbooking-net` daxili şəbəkəsinə qoşulur. Netplan faylı `/etc/netplan/90-smartbooking.yaml`-dır. VM2-də `sudo ufw status numbered` və `sudo -u postgres psql -c "SELECT client_addr,ssl,version FROM pg_stat_activity JOIN pg_stat_ssl USING(pid) WHERE datname IN ('smartbooking','smartbooking_demo');"` əmrləri mənbə ünvanını və TLS-i göstərir.

Ehtiyat nüsxələr `/var/backups/smartbooking` qovluğundadır. Taymer əsas bazanı qoruyur. Eyni VM-də saxlandığına görə VM diskinin itirilməsindən ayrıca qoruma tələb olunur. Bərpa üçün [əməliyyat təlimatından](OPERATIONS.md) istifadə edin. DB sertifikatının son tarixi 21 dekabr 2027-dir. Açarlar, DPAPI faylları və VM parametrləri Git-ə daxil edilmir.

## Monitorinq və resurslar

[Uptime Kuma](http://127.0.0.1:13001/) panelində iki daxili və bir ictimai monitor var. Hər 60 saniyədə əsas veb konteyneri üzərindən `/api/health` və `/api/ready` yoxlanır. İkinci sorğu DB bağlantısını, sxem versiyasını və aktiv biznesi də yoxlayır. Üçüncü monitor ictimai HTTPS ünvanında /api/ready cavabını və sertifikatı yoxlayır. Monitorinqin öz tarixçəsi ayrıca Docker volume-da saxlanılır. Eyni VM-də monitorinq VM1-in tam dayanmasını kənardan xəbər verə bilmir.

VM1-də tunel quraşdırıldıqdan sonra sistem diskinin 90%-i dolu idi, təxminən 1,2 GB boş yer qalmışdı. Təkrar yığımdan əvvəl `df -h /` və `docker system df` ilə tutumu yoxlayın. Windows-da az boş RAM olduğu üçün açılış gecikə bilər. Docker təsvirlərini, volume-ları və ya digər layihələrin keşlərini toplu silməyin.

## Açılış sınağı

Əvvəlcə VM2, sonra VM1 `systemctl reboot` ilə yenidən başladılıb. Hər ikisində açılış identifikatoru dəyişib. Statik IP-lər, NAT, UFW, PostgreSQL, taymerlər və konteynerlər bərpa olunub. Windows SSH tuneli yenidən açıldıqdan sonra hər iki hesabla giriş, kataloq və maliyyə sorğuları təkrar yoxlanıb. Demo təqviminə və sifarişlərə yazılan sınaq məlumatları ayrıca bazadadır.

Cloudflare konnektoru quraşdırıldıqdan sonra VM1 təkrar başladıldı. Windows-da 18080, 8443 və 13001 portlarının heç biri açıq olmadığı vaxt ictimai HTTPS yoxlaması Bakı vaxtı ilə 01:08:43-də uğurla tamamlandı. Dörd QUIC bağlantısı qeydə alındı. Sonra özəl demo və monitorinq tuneli yenidən açıldı.

## İnternetə çıxış

| Parametr | Faktiki dəyər |
|---|---|
| Əsas domen | `smartbooking.dpdns.org` |
| DNS serverləri | `kayleigh.ns.cloudflare.com`, `jarred.ns.cloudflare.com` |
| CNAME hədəfi | `b2e387ad-b151-4f4c-b721-ff575b226f57.cfargotunnel.com` |
| Cloudflare DNS | Proxied, TTL Auto, tunelin adı `smartbooking` |
| Tətbiq | `APP_ORIGIN=https://smartbooking.dpdns.org` |
| Konteyner | `smartbooking-tunnel-1`, `cloudflare/cloudflared:2026.3.0`, `unless-stopped` |
| Veb marşrut | `http://web:8080` yalnız Docker daxilində. Digər domenlərə tunel 404 qaytarır |

İstifadəçi HTTPS ilə Cloudflare-ə qoşulur. VM1-dəki cloudflared internetə çıxan şifrəli bağlantılar yaradır. Routerdə giriş portu açılmır. Nginx müştərinin IP ünvanını yalnız 172.30.243.2 ünvanlı konnektordan qəbul edir. HTTP sorğuları 308 cavabı ilə sabit HTTPS ünvanına yönləndirilir. API yazma sorğularının Origin başlığını yoxlayır. Sessiya kukisi Secure, HttpOnly və SameSite=Strict atributlarını daşıyır. PostgreSQL bağlantısı ayrıca TLS və verify-full sertifikat yoxlamasından istifadə edir.

İctimai idarəetməyə yalnız əsas domenlə daxil olun. Lokal 8443 ünvanı artıq istehsalın yazma sorğuları üçün icazəli Origin deyil. 18080 demo, 13001 monitorinq və SSH portları Windows loopback ünvanında qalır.

VirtualBox VM-ləri, Windows kompüteri və internet işləməlidir. Kompüter yuxu rejiminə keçəndə xidmət dayanır. Kataloq universitet nümayişi üçündür. Nümayiş zamanı şəxsi məlumatlarınızı daxil etməyin. Ödəniş qeydi yaratmadan xidmət və saat seçimini göstərə bilərsiniz.

Yoxlama üçün [health](https://smartbooking.dpdns.org/api/health) və [ready](https://smartbooking.dpdns.org/api/ready) ünvanlarını açın. Cloudflare proksisi aktiv olduqda ictimai DNS sorğusunda Cloudflare IP-lərinin görünməsi normaldır. CNAME hədəfi və Proxied statusu Cloudflare DNS panelində yoxlanır. [Yerləşdirmə əmrləri](DEPLOYMENT.md) ayrıca saxlanılır.
