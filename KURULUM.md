# BotSMS Instagram Otomasyonu - Kurulum (bir kez, yaklaşık 1 saat)

## Sistem ne yapar?
- Her gün 20:23 civarında (GitHub bazen geciktirir) içerik üretir ve paylaşır. Salı, Perşembe, Cumartesi Reels; diğer günler carousel.
- Paylaşımdan sonra son 30 gönderinin istatistiklerini `RAPOR.md` dosyasına yazar. İyi giden konuları daha sık seçer.
- Hata olursa GitHub e-posta gönderir (bildirimlerin açık olsun).

## 1. Instagram
1. Ayarlar > Hesap türü: **İşletme** veya İçerik Üretici.
2. İki adımlı doğrulamayı aç.

## 2. Meta geliştirici uygulaması
1. developers.facebook.com > Uygulamalarım > Uygulama oluştur.
2. Kullanım durumu: **Instagram'da mesajlaşma ve içerik yönetimi**.
3. "Instagram Login ile API kurulumu" bölümünde kendi hesabını ekle (gerekirse Uygulama rolleri > Instagram test kullanıcısı; daveti Instagram'dan kabul et).
4. İzinler: `instagram_business_basic`, `instagram_business_content_publish`, `instagram_business_manage_insights`.
5. **Generate token** de ve anahtarı kopyala. Kimseyle paylaşma (bana da gönderme).

Kendi hesabın için standart erişim yeterlidir. Meta ekran adlarını zaman zaman değiştirir.

## 3. GitHub
1. github.com hesabı aç, `botsms-instagram` adında **Public** depo oluştur. (Ücretsiz planda Pages için gerekir. Kodlar ve rapor herkese görünür; anahtarlar görünmez.)
2. Zip içindeki her şeyi yükle. `.github` klasörü gizlidir, yüklendiğini kontrol et. Gelmediyse "Add file > Create new file" ile `.github/workflows/gunluk.yml` ve `token.yml` oluşturup içeriği yapıştır.
3. Settings > Pages > Source: **GitHub Actions**.
4. Settings > Actions > General > Workflow permissions: **Read and write**.
5. Settings > Secrets and variables > Actions > New repository secret:
   - `IG_TOKEN`: 2. adımdaki anahtar
   - `GH_PAT`: GitHub > Settings > Developer settings > Fine-grained token; sadece bu depo, izin **Secrets: Read and write**. Süresi dolunca yenile.
   - `GEMINI_API_KEY` (isteğe bağlı): aistudio.google.com'dan alınır. Eklersen metinleri yapay zeka yazar; eklemezsen 10 hazır konu döner. Ücretsiz kota koşullarını kontrol et.

## 4. Test
1. Actions > Gunluk paylasim > Run workflow, **deneme işaretli**. Biten işin altından `onizleme` dosyasını indirip bak.
2. Beğendiysen deneme işaretini kaldırıp bir kez çalıştır. Instagram'da gönderiyi kontrol et.
3. Actions > Instagram anahtari yenile > Run workflow. Yeşil olmalı. (Yeni alınan anahtar ilk 24 saat yenilenemez.)

Bundan sonra kendiliğinden çalışır.

## Bakım
- Haftada bir `RAPOR.md` dosyasına ve son paylaşımlara bak. Yapay zeka metinleri yayından önce onaylanmaz.
- Konu eklemek için `data/icerikler.json`.
- Durdurmak için: Actions > Gunluk paylasim > Disable workflow.
- Yayınlandı ama kayıt adımı hata verdiyse aynı gün tekrar çalıştırma (çift paylaşım olur).

## Riskler
- Sanal numara hizmeti Meta kurallarına takılabilir; gönderi kaldırılabilir veya hesap kısıtlanabilir. Metinler gizlilik odaklı yazıldı ama garanti yoktur.
- Hizmetin yasal durumunu (BTK) bir avukata danış.
- Reels sessizdir (telif sorunu olmasın diye).
