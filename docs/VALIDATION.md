# TASK 12 doğrulama kaydı

## Kapsam ve mimari

Worktree: `/Users/zehraarslan/.codex/worktrees/aquaenhance-web/coral-reef-health`.
Dal: `feature/aquaenhance-web`. Başlangıç ve mevcut HEAD:
`8bdcf94e5c9c0f0a0121905309d43d23e462b06c`.

React/TypeScript/Vite frontend, onaylı Ocean Signature tasarımını kullanır.
FastAPI yalnız HTTP, doğrulama ve kaynak yaşam döngüsünü yönetir. Bilimsel
hesaplama değiştirilmemiş `coral_reef.preprocessing` paketindedir. Legacy Gradio
uygulaması ve tasarım prototipi ayrı, değiştirilmemiş referanslar olarak taşındı.
Üretim frontend’inde önceden hesaplanmış iyileştirilmiş görüntü bulunmaz.

Gerçek PNG/JPEG yükleme, API ile hazırlama ve iyileştirme, WB kontrolü, sıfırlama,
temizleme/değiştirme, yan yana/sürgülü karşılaştırma, büyük görünüm, nötr çevre,
PNG indirme, gerçek boyutlar ve durum/hata bildirimleri uygulanmıştır. Analiz veya
sınıflandırma navigasyonu gösterilmez. Drag/drop olayı uygulanmıştır; işletim
sisteminden yerel dosya sürükleme bu oturumda tarayıcıda doğrulanmamıştır.

## Ortam ve onaylı kurulum

Python 3.12.16, ayrı `.venv-web`; Node 24.22.3, mevcut araç çalışma zamanı;
npm 10.8.2. Kullanıcı 2026-12-09 tarihinde metadata erişimini ve ardından kesin
paket listesinin yalnız proje ortamlarına kurulmasını ayrı ayrı onayladı.

57 SHA-256 kilitli Python wheel’i ve yerel Python’dan pip 26.2.2 kuruldu.
`pip check`: **No broken requirements found**. npm 29 uygun paket kurdu;
83 kayıtlı lock dosyası diğer platformlara ait isteğe bağlı paketleri de içerir.
Kurulum betikleri, audit ve global kurulum kullanılmadı. Kesin sürümler ve tüm
geçişli bağımlılıklar [bağımlılık kaydında](DEPENDENCIES.md) bulunur.
Özgün repository’nin Python ortamına paket kurulmadı.

## Çalıştırılan kontroller ve gerçek sonuçlar

Komutlar yeni worktree’de çalıştırıldı. Bytecode ve pytest/Ruff cache kapalıydı.
Legacy testler için `GRADIO_ANALYTICS_ENABLED=False`, `HF_HUB_OFFLINE=1`,
`HF_HUB_DISABLE_TELEMETRY=1`, `HF_HUB_DISABLE_IMPLICIT_TOKEN=1` kullanıldı.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" .venv-web/bin/python -B -m pytest -q -rs -p no:cacheprovider tests
PYTHONDONTWRITEBYTECODE=1 .venv-web/bin/python -B -m ruff check --no-cache src apps/demo/app.py tests
node --test tests/test_workspace_drag.cjs
```

- Son tam Python çalışması: **235 passed in 9.40s**, atlanan test yok.
- Korunan legacy Python kapsamı: **208 test**, kaynak/assertion değişikliği yok.
- Yeni API kapsamı: **27 test**. PNG/JPEG, hatalı içerik/MIME, sonlu WB aralığı,
  byte/piksel sınırları, EXIF/alpha, PNG8/animasyon sözleşmesi, sayısal eşdeğerlik,
  gerçek eşzamanlı istek reddi, timeout, iptal ve geçici kaynak temizliği içerir.
- Korunan legacy JavaScript kapsamı: **7/7 geçti**, atlanan test yok.
- Ruff: **All checks passed!**

`apps/web` içinde, PATH mevcut Node 24 çalıştırıcısını gösterecek şekilde:

```sh
npm run typecheck
npm run lint
npm test
npm run build
node node_modules/@biomejs/biome/bin/biome format src vite.config.ts
```

- TypeScript: geçti; frontend, Vite ayarı ve yeni TS testleri dahil.
- Yeni frontend testleri: **15/15 geçti**, atlanan test yok.
- Biome lint ve biçim kontrolü: **9 dosya, hata/uyarı yok**.
- Üretim derlemesi: geçti. JS 239.39 kB (gzip 74.77 kB), CSS 19.05 kB
  (gzip 4.97 kB). Bunlar derleme çıktısı boyutlarıdır, performans iddiası değildir.
- `git diff --check`: geçti. Staging/commit yapılmadı.

İlk kontrollerde CSS import türü ve semantik erişilebilirlik sorunları bulundu ve
çözüldü. Tarayıcıda doğrulanan pencere sonrası odak kaybı da düzeltildi; Escape
sonrası odak açan `Yöntem` düğmesine döndü. Son kaynak incelemesinde işçi sürecin
bitişiyle kanal yanıtı arasında yarış bulundu. Deterministik test önce eski kodda
başarısız oldu; ikinci kanal kontrolüyle düzeltildi ve son 235 teste dahildir.

## Sayısal regresyon ve gerçek indirme

API’nin varsayılan WB 0.5 ve WB 0.25 sonuçları mevcut frozen direct-gamma
referanslarıyla piksel düzeyinde eşittir: **en büyük fark 0**.
Tarayıcıda gerçek dosya seçimiyle yüklenen 32×24 sentetik görüntü WB 0.25 ile
Enter üzerinden işlendi. İndirme bağlantısına tıklanarak PNG diske indirildi.
Bu dosya ayrıca diskten okundu: **32×24**, frozen WB 0.25 referansına karşı
**en büyük piksel farkı 0**. Kullanıcının önceki indirmeleri üzerine yazılmadı.

Bunlar yazılım regresyon sonuçlarıdır. Görüntü kalitesi, fiziksel renk doğruluğu,
mercan sağlığı sınıflandırması veya tarihsel inverse-gamma eşdeğerliği kanıtı
oluşturmazlar. İnce mercan dokusundaki kayıp, sonraki kontrollü yöntem
karşılaştırması için açık araştırma sorunu olarak kaydedildi; algoritma değişmedi.

## Gerçek tarayıcı incelemesi

Codex in-app Chromium tarayıcısında gerçek üretim derlemesi ve FastAPI kullanıldı.
Kullanıcı ajanının sürüm metnine DOM ölçüm arayüzünden erişilemedi; Safari sonucu
olarak yorumlanmadı. CSS viewport, DPR ve doğal/rendered boyutlar ayrıştırıldı.

| Durum | CSS viewport | Doğal görüntü | Gerçek img öğesi |
| --- | --- | --- | --- |
| Kare örnek, masaüstü | 1440×900 | 227×227 | İkisi de 480×480 CSS px |
| Kare örnek, mobil | 390×844 | 227×227 | İkisi de 354×354 CSS px |
| Sentetik yatay örnek | 1440×900 | 32×24 | İkisi de 480×360 CSS px |

Masaüstünde DPR **1**, visual viewport scale **1**. Fotoğraflarda opacity **1**,
object-fit **contain**; kaynak/işleme/indirme çözünürlüğü değiştirilmedi.
320×780 ve 390×844 denetimlerinde scrollWidth viewport genişliğine eşitti.

Gerçek tarayıcı akışları: PNG seçimi, örnek görüntüyü API ile işleme, WB 0.25 ve
hemen Enter, hızlı ardışık WB/Enter, sonuç geçersizleştirme, sıfırlama, temizleme,
yeniden yükleme, nötr çevre, karşılaştırma çizgisi uç değeri, büyük görünüm,
Escape, yöntem penceresi, bozuk PNG hatası ve ardından JPEG ile toparlanma.
Başarılı ana akış sonrası konsolda hata/uyarı görülmedi; sonraki bozuk dosya
reddi kontrollü 422 durumudur. Otomatik stale-response birim testleri gerçek
browser ağ zamanlamalarının tüm olasılıklarını tüketmez.

Gerçek ekranlar `artifacts/qa/task12/` altında:
`desktop-empty.jpg`, `desktop-processed.jpg`, `mobile-empty.jpg`,
`mobile-processed.jpg`. Masaüstü JPEG’ler 1440×900; mobil kayıtlar 390×844
viewport’un tam sayfa görüntüleridir. Ekranlar arayüz fotoğrafı olup kaynak veri
veya bilimsel deney sonucu değildir.

Safari uygulama seçimi iki kez zaman aşımına uğradı. **WebKit doğrulanmadı.**
[Somut Safari tanılama prosedürü](SAFARI_VALIDATION.md) hazırlandı; güvenlik ayarı
veya Apple Events JavaScript izni değiştirilmedi. İşletim sisteminden native
drag/drop ve kapsamlı ekran okuyucu/WCAG denetimi de tamamlanmış sayılmaz.

## API sınırları ve yerel smoke testi

`GET /api/health`, `POST /api/prepare`, `POST /api/enhance?wb_strength=…`.
İstek gövdesi doğrudan PNG/JPEG byte’larıdır. [API sözleşmesi](API.md) ayrıntıları
ve hata kodlarını içerir. 40 MiB upload, 12 MP decode, 30 s upload/processing
süresi, tek aktif istek ve öldürülebilen alt süreç uygulanmıştır. Dosya içeriği
formatla doğrulanır; kullanıcı yolu kabul edilmez. İstek başına özel geçici
klasör, cleanup, güvenli hatalar, Host/Origin denetimi ve same-origin CSP vardır.

127.0.0.1:8000 üzerinde gerçek sentetik sınır testi:

- 4000×3000: **200**, PNG gerçekten 4000×3000, yeniden boyutlandırma yok.
- 4000×3001: **413**.
- 40 MiB + 1 bildirilen uzunluk: **413**; gövde alınmadan reddedildi.
- Bu tek renk sentetik örnek 1.22 s sürdü. ~100 ms aralıklarla örneklenen API alt
  süreçlerinin en yüksek RSS toplamı **740,576 KiB ≈ 723 MiB** idi. Ana süreç,
  tarayıcı/GPU ve tüm işletim sistemi belleği dahil değildir. Bu bir worst-case
  sınırı veya genel performans garantisi değildir; daha ayrıntılı bütçe ölçümü
  yayın öncesi gereklidir. Süreç gözetiminin son yarış düzeltmesi hesaplama
  algoritmasını veya bu testte kullanılan kaynak sınırlarını değiştirmedi.

Geçici sunucu yalnız 127.0.0.1’e bağlandı. PID 5537 normal SIGTERM ile kapatıldı;
uygulama shutdown tamamlandı. Public tunnel veya deployment yapılmadı.

## Koruma, son durum ve kalan sınırlar

Önceki UI worktree’sinin 42, özgün main’in 16, foundation’ın 16 önceden
kaydedilmiş ilgili dosyası SHA-256/mtime ile kontrol edildi. HEAD, dal, status ve
index karşılaştırmaları değişiklik göstermedi. Son Git envanteri: 4 tracked
dosya değişikliği, 61 untracked kaynak/referans dosyası; staging alanı boş. Taşınan 27 korunan referans dosya
README dışındaki içerikleriyle aynı; README yalnız yeni web belgeleriyle genişledi.
Bilimsel preprocessing kaynağı ve üç frozen fixture foundation ile aynı kaldı.
Tüm tarihsel araştırma ve kurtarma materyalleri yerinde korundu.

Doğrulama JSON’ları ve transfer/preservation manifestleri yalnız ignored QA
alanındadır. Ortamlar, node_modules, dist, cache ve yüklemeler Git kapsamı dışında.
Bağımsız inceleme ve ürün kabulü beklenir; staging, commit, push veya merge yok.

Yayın öncesi kalan işler: Safari/WebKit ve native drag/drop kabulü, kapsamlı
accessibility/kontrast denetimi, örnek fotoğrafın kamusal dağıtım hakkının teyidi,
RAM bütçesi/çok kullanıcılı servis tehdit değerlendirmesi. API bu aşamada yalnız
local geliştirme içindir; authentication/TLS/production işletimi uygulanmış veya
dağıtıma onaylanmış sayılmaz. 16-bit/animasyonlu PNG ve ICC kalibrasyonu desteklenmez.
Sert OS/process çökmesinde geçici dosya temizliği garanti edilmez.
