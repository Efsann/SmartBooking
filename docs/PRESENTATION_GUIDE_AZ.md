# SmartBooking v1.2 təqdimat bələdçisi

## Təqdimatın gedişi

1. Birinci tələbə müştəri səhifəsini, xidmət və mütəxəssis seçimini, rezervasiyanı və şəxsi izləmə keçidini göstərir. Sonra administrator panelində dil və mövzu seçimini, növbəni və maliyyə qrafiklərini nümayiş etdirir.
2. İkinci tələbə VM1-də Nginx, React və FastAPI konteynerlərini, Docker Compose-u, GitHub Actions yoxlamalarını və Uptime Kuma monitorinqini izah edir. Faktiki yerləşdirmə varsa, xarici HTTPS və iki sağlamlıq endpointini göstərir.
3. Üçüncü tələbə VM2-də PostgreSQL-i, özəl şəbəkə və TLS-i, rezervasiya məhdudiyyətini, ehtiyat nüsxəni və ayrıca verilənlər bazasına bərpa əməliyyatını göstərir.

## Gözlənilən suallar

| Sual | Cavab |
|---|---|
| Niyə iki virtual maşın var? | VM1 veb tətbiqini və monitorinqi işlədir. VM2 verilənləri saxlayır. VM2-nin PostgreSQL portuna özəl şəbəkədə yalnız səlahiyyətli VM1 müraciət edir. |
| Tətbiq və verilənlər bazası necə əlaqə qurur? | FastAPI VM2-nin özəl ünvanına 5432 portu ilə qoşulur və TLS sertifikatının adını yoxlayır. Məlumatlar PostgreSQL-də qalır. |
| Eyni vaxtı iki nəfər seçsə nə baş verir? | Əməliyyat işçi sətrini kilidləyir. PostgreSQL-dəki GiST istisna məhdudiyyəti üst-üstə düşən aktiv rezervasiyanı ayrıca rədd edir. |
| Canlı növbə iş qrafikinə necə uyğunlaşır? | Müddət, fasilələr, işçi ixtisası və növbəti rezervasiya yoxlanılır. Vaxtı çatan rezervasiya üstünlük daşıyır. Çağırılmış bilet üçün beş dəqiqə ayrılır. |
| Gəlir necə hesablanır? | Faktiki gəlir ödənişlərdən, gözlənilən gəlir isə uyğun aktiv rezervasiyaların saxlanmış qiymətindən hesablanır. Xalis mənfəət faktiki gəlirdən xərclər çıxıldıqdan sonra alınır. |
| Şəxsi izləmə necə işləyir? | Təsadüfi kodun yalnız heşi bazada saxlanılır. Müştəri kodla rezervasiyanı idarə edir. İctimai ekranda bilet nömrəsi göstərilir. |
| `health` və `ready` arasında fərq nədir? | `health` API prosesinin cavab verdiyini göstərir. `ready` verilənlər bazasının, sxem versiyasının və aktiv biznesin hazır olmasını yoxlayır. |
| Ehtiyat nüsxə necə yoxlanılır? | Faylın SHA-256 xülasəsi yoxlanılır və nüsxə ayrıca bazaya bərpa edilir. Sxem və əsas cədvəllərin sayları müqayisə olunur. |
| 0 AZN mümkündürmü? | Universitetin VM-ləri və mövcud domenə aid alt domen təqdim olunarsa, ayrıca infrastruktur xərci olmaya bilər. İki yerli VM nümayiş üçün ehtiyat variantdır. |

## Nəticələri necə təqdim etməli

Yerli testləri `TEST_RESULTS.md` faylından oxuyun. İcazəli istehsal mühitində aparılacaq yoxlamaları `FINAL_CHECKLIST.md` faylından göstərin. Hər tələbə öz işini və icra etdiyi əmrlərin nəticələrini təqdim edir.
