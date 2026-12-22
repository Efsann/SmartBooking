# İctimai sayt üzrə QA hesabatı

Tarix 22 dekabr 2026, Bakı vaxtı.

## Nəticələr

- HTTPS GET ilə `/`, `/book`, `/queue`, `/api/health`, `/api/ready` üçün curl HTTP 200 qaytardı. TLS yoxlaması söndürülmədi.
- Brauzerdə ana səhifə, rezervasiya formasının xidmət seçimi və növbə səhifəsinin canlı göstəriciləri açıldı.
- Azərbaycanca və English düymələri ilə başlıqların və xidmət adlarının dəyişməsi müşahidə edildi.
- Açıq və tünd mövzu düymələri işləyirdi. 390 × 844 ölçüsündə növbə forması şaquli düzülürdü və sürüşdürmə mümkün idi.
- Növbənin yığcam və geniş hissələrində gözləmə müddətləri fərqli görünürdü. Birində 0 dəqiqə, digərində 23 dəqiqə göstərildi. Səbəb araşdırılmayıb.
- Python utility üçün dörd mock unittest testi keçdi. İctimai ünvanda standart Python sorğuları HTTP 403 aldı və utility 1 kodu ilə bitdi. Səbəb təsdiqlənməyib.

## Məhdudiyyətlər

Heç bir rezervasiya və ya növbə bileti yaradılmadı. Form göndərilmədi. Admin panelinə daxil olunmadı. Mobil yoxlama bir viewport ilə məhdud idi. Bütün tərcümələr və cihazlar ayrıca yoxlanmadı. Backend və frontend-in tam lokal test dəstləri, Docker build-ləri və GitHub Actions nəticələri bu QA zamanı icra edilmədi.
