# Təqdimat üçün suallar və çıxış

## 15 sual

1. **Docker nədir?** Tətbiqləri asılılıqları ilə birlikdə konteynerdə işlətməyə kömək edən platformadır.
2. **Image nədir?** Konteyner yaratmaq üçün istifadə edilən dəyişməz şablondur.
3. **Konteyner nədir?** Image əsasında yaradılan proses mühitidir.
4. **Multi-stage build nədir?** Build və son işləmə mərhələlərini ayırır. Frontend Node ilə qurulur, Nginx ilə təqdim edilir.
5. **Backend hansı portda işləyir?** Uvicorn konteynerdə 8000 portunda işləyir.
6. **Compose nə edir?** Xidmətləri, şəbəkələri və həcmləri birlikdə idarə edir.
7. **Docker şəbəkəsi nədir?** Konteynerlərin xidmət adları ilə əlaqə qurmasına imkan verir.
8. **Nginx nə edir?** Statik faylları verir və API sorğularını backend-ə ötürür.
9. **HTTP 200 nədir?** Sorğu uğurla cavablandırılıb.
10. **HTTP 503 nədir?** Xidmət hazırda sorğunu yerinə yetirə bilmir.
11. **Health və readiness nə ilə fərqlənir?** Health API-nin cavab verməsini, readiness isə tələb olunan DB versiyasını və aktiv biznesi yoxlayır.
12. **Uptime Kuma nədir?** Xidmətlərin əlçatanlığını izləmək üçün monitorinq vasitəsidir.
13. **CI nədir?** Dəyişikliklərin avtomatik test və build yoxlamalarından keçməsidir.
14. **CD nədir?** Yoxlanmış buraxılışın hədəf mühitə çatdırılması prosesidir.
15. **GitHub Actions nə edir?** Workflow faylları əsasında CI və əl ilə başladılan deploy işlərini icra edir.

## Təxminən üç dəqiqəlik çıxış

Salam. Mən SmartBooking layihəsində DevOps və monitorinq hissəsini izah edəcəyəm. Bu layihədə istifadəçi xidmət seçə, görüş üçün vaxt tapa və canlı növbəyə baxa bilər. Mənim işimin məqsədi xidmətlərin işləməsini başa düşmək və əlçatanlığı ölçmək idi.

Frontend Docker image-i iki mərhələdə hazırlanır. Birinci mərhələdə Node ilə tətbiq qurulur. İkinci mərhələdə hazır faylları Nginx təqdim edir. Backend Python və Uvicorn ilə işləyir. Docker Compose xidmətlərin birlikdə başlamasını və şəbəkə əlaqələrini təşkil edir. Nginx API sorğularını backend-ə yönləndirir.

Monitorinq üçün iki əsas ünvan var. Health API-nin sorğuya cavab verdiyini göstərir. Readiness verilənlər bazasının gözlənilən versiyada olmasını və aktiv biznesin mövcudluğunu yoxlayır. Docker healthcheck bu nəticələrə əsasən konteynerin vəziyyətini göstərir. Uptime Kuma da istehsal konfiqurasiyasında mövcuddur. Onun canlı monitor ayarlarını yoxlamadım.

Python ilə bir dəfə işləyən yoxlama proqramı hazırladım. Proqram HTTP statusunu və cavab müddətini göstərir, JSON nəticəsini yoxlayır və uğursuzluqda çıxış kodu verir. Dörd mock testi keçdi. Curl ilə ictimai səhifələr və API ünvanları 200 qaytardı. Python yoxlaması isə 403 aldı. Bunun səbəbi təsdiqlənməyib.

Brauzerdə rezervasiya və növbə səhifələrini açdım. Azərbaycan və ingilis dillərini, açıq və tünd mövzuları yoxladım. Dar ekranda növbə forması şaquli düzülürdü. Heç bir rezervasiya yaratmadım.

GitHub Actions CI zamanı testləri və AMD64 ilə ARM64 konteyner build-lərini yoxlayır. Deploy workflow ayrıca əl ilə başladılır. Bu işdə deploy etmədim. Sənədləri və test nəticələrini ayrıca branch-də hazırladım. Diqqətiniz üçün təşəkkür edirəm.
