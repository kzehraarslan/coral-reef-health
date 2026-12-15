# AquaEnhance

**Su Altı Görüntülerinin İyileştirilmesi ve Mercan Resifi Sağlığının Derin Öğrenme ile Sınıflandırılması**

BIL401 bireysel akademik projesi. AquaEnhance, yerel görüntü işleme uygulaması ile görüntü iyileştirme ve mercan beyazlaşması araştırmalarını aynı depoda, ayrı sorumluluklarla bir araya getirir. **Final hedefi 10 Ocak 2027'dir.** Hedef takvim, gerçekleşmiş çalışma veya resmî BIL402 onayı anlamına gelmez.

## Güncel durum — 15 Aralık 2026

- V1 React/TypeScript arayüzü ve FastAPI servisi yerelde uygulanmıştır. Kaynak temeli: `f05e87ed5223df30332dbaf9068c6bf911acca1a`.
- 45 çıktı temizlenmiş notebook ve 18 deney raporundan 77 seçilmiş kanıt dosyası entegre edilmiştir.
- Adaptif RF/A05/M2C araştırması kayıtlıdır; **V2 servis/arayüz entegrasyonu yapılmamıştır**.
- Hibrit mimarinin tutarlı üstünlüğü ve yeni bağımsız dış kaynak doğrulaması gösterilmemiştir.
- Bu teslim yereldir. GitHub remote, gerçek Issues ve canlı site URL'si yapılandırılmadan yayın/teslim tamamlandı denemez.

## Mimari

| Bileşen | Sorumluluk |
| --- | --- |
| `src/coral_reef/preprocessing/` | Arayüzden bağımsız RGB uint8 bilimsel V1 işlem zinciri |
| `src/coral_reef/api/` | İçerik doğrulama, sınırlı işçi, timeout/iptal, geçici kaynak temizliği |
| `apps/web/` | React/TypeScript/Vite; gerçek API, yükleme, karşılaştırma, beyaz dengesi ve PNG indirme |
| `apps/demo/` | Korunan Gradio V1 referansı |
| `research/` | Tarihsel notebooklar, dışa aktarılmış deney kanıtları ve hash manifestleri |
| `site/` | Uygulamadan bağımsız, yalnız izin verilen statik tanıtım dosyaları |
| `project-management/` | Ana rapor Tablo 10 ile eşleşen WP1–WP8 ve yerel Issues taslakları |
| `scripts/`, `tests/` | Kanıt, yayın kapsamı ve kaynak arşivi kontrolleri |

V1 sırası: bilateral filtre (9, 75/75) → kısmi Gray World (0,5) → **doğrudan gamma 0,85** → LAB-L CLAHE (2, 8×8). Tarihsel inverse-gamma sürümüyle eşdeğerlik iddia edilmez. Görüntüleme ölçeği işlem/çıktı çözünürlüğünü değiştirmez.

## Kurulum

Python **3.12**, Node.js **24** ve npm **10** kullanın. Yeni kurulumlar proje yönetişimine göre yetkilendirilmelidir. Aşağıdakiler yeniden üretim yönergeleridir; notebooklar otomatik çalıştırılmaz.

~~~sh
python3.12 -m venv .venv-web
source .venv-web/bin/activate
python -m pip install --require-hashes --no-deps --only-binary=:all: -r requirements-web-macos-arm64-py312.lock
PYTHONPATH=src python -c "import coral_reef; print(coral_reef.__file__)"
cd apps/web
npm ci --ignore-scripts --no-audit --no-fund
npm run build
~~~

Python lockfile **macOS arm64 / Python 3.12** ortamına özgüdür; başka platforma aynı kilidin uygun olduğu varsayılmamalıdır. Paket bağımlılık sözleşmesi `pyproject.toml` içindedir: `dev`, `demo`, `api` ekleri korunur; `test` araştırma kesitinin pytest kurulum adlarıyla uyumluluk sağlar. Kilitli ortam Gradio dahil tam doğrulamayı destekler. Notebookların Colab araştırma ortamı ayrı ve daha geniştir; bu web lockfile'ı tüm notebook bağımlılıklarını kapsamaz.

## Kullanım

Repository kökünde, etkin ortamla:

~~~sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m uvicorn coral_reef.api.app:app --host 127.0.0.1 --port 8000 --workers 1 --limit-concurrency 8 --timeout-keep-alive 5 --no-access-log
~~~

Web build hazırsa `http://127.0.0.1:8000` adresini açın. Frontend geliştirmesi için ayrı terminalde `cd apps/web && npm run dev`; Vite yalnız `127.0.0.1:5173` üzerinde çalışır ve API'ye proxy yapar.

8 bit PNG/JPEG yükleyin (**12 MP / 40 MiB**), beyaz dengesini ayarlayıp işlemi başlatın. Yan yana/kaydırmalı karşılaştırma, nötr çevre, büyütme, sıfırlama ve gerçek tam çözünürlüklü PNG indirme uygulanmıştır. Sentetik örnek de gerçek API'den geçer. 16 bit ve animasyonlu PNG reddedilir; alfa beyazla birleştirilir, EXIF yönü uygulanır, ICC renk kalibrasyonu yapılmaz. Yerel Gradio referansı: `PYTHONPATH=src python -B apps/demo/app.py`.

Bağımsız tanıtım sitesi: `python -m http.server 8765 --bind 127.0.0.1 --directory site`. Yalnız `site/` yayın kapsamına alınabilir; `docs/`, `research/` veya repository kökü statik site olarak sunulmamalıdır.

## Veri kaynakları ve etiketler

| Kaynak | Görev / erişim |
| --- | --- |
| [UIEB](https://li-chongyi.github.io/proj_benchmark.html) | Raw/reference eşleşmeleri; referansa göre görüntü kalitesi |
| [BHD Corals](https://www.kaggle.com/datasets/sonainjamil/bhd-corals) | Tarihsel healthy/bleached/dead; ikili deneyde dead hariç |
| [NOAA](https://huggingface.co/datasets/NMFS-OSI/NOAA-PIFSC-ESD-CORAL-Bleaching-Dataset) | Beyazlaşma; kayıtlı revizyon `8175d66ef0346795ace415b8b3950ee612ae1463` |
| [Tayrona / MariMap](https://huggingface.co/datasets/marimap/marine-data) | Bleached/non-bleached patch; revizyon `34a3d74894f34701b942301ad262003317e5b075` |
| [ReefNet](https://huggingface.co/datasets/ReefNet/ReefNet-1.0) | RSG bentik/taksonomik sınıflar; sağlık sınıfı değildir |
| [AIMS](https://doi.org/10.25845/283c-qj93) | Anotasyon erişimi kayıtlı; görüntü kohortu oluşturulmamış |

Ham veri, gerçek split manifestleri, model ağırlıkları ve özel akademik PDF'ler dağıtılmaz. Kullanım koşulları ilgili sağlayıcıdan doğrulanmalıdır; bağlantı bulunması indirme/yayın yetkisi değildir.

## Kayıtlı araştırma sonuçları

Bu tablo **dışa aktarılmış sonuçları** özetler; bu teslimde yeniden eğitim/deney yapılmamıştır.

| Protokol | Kayıtlı bulgu | Kanıt |
| --- | --- | --- |
| UIEB dondurulmuş test, 133 çift | RF SSIM **0,8525**; A15 **0,7249**; A05 **0,8401**; M2C **0,8464** | `research/evidence/uieb_final/` |
| BHD/NOAA ikili MIXED, üç seed | Tarihsel test BA **%99,50 / %88,72** | `research/evidence/binary_test/` |
| Tayrona ilk kaynak dışı değerlendirme | 504 fotoğraf / 725 patch; EfficientNet BA **%71,88** | `research/evidence/tayrona_initial/` |
| Son mimari ablasyon | BHD/NOAA validation; Tayrona keşifsel. Hibritin tutarlı üstünlüğü yok | `research/evidence/architecture/` |

Mimari karşılaştırma (üç seed BA %, **test tablosuyla birleştirilmemeli**):

| Mimari | BHD validation | NOAA validation | Tayrona keşifsel |
| --- | ---: | ---: | ---: |
| EfficientNet-B3 | 99,83 | 86,80 | 71,88 |
| Swin-Tiny | 99,49 | 87,81 | 68,50 |
| Concatenation | 98,81 | 86,16 | 69,31 |
| Cross-Attention | 99,15 | 85,98 | 71,59 |

Photometric, MixStyle, eşik ve SupCon denemeleri sınanan konfigürasyonlarda devam kriterini karşılamadı; başarılı genellenebilirlik çözümleri olarak sunulmaz.

## Bilimsel sınırlılıklar

UIEB referansları fiziksel renk doğruluğu değildir. Hash/pHash gruplama saha/sahne bağımsızlığını garanti etmez. BHD/NOAA tarihsel testleri yeniden kullanılmıştır; MIXED her iki alanı eğitimde görmüştür. Tayrona ilk değerlendirmeden sonra araştırmayı yönlendirdiğinden sonraki sonuçları bağımsız final test değildir. Yüksek saflıklı patch seçimi, fotoğraf içi bağımlılık ve yalnız üç sabit seed genellemeyi sınırlar. **Non-bleached genel sağlık değildir.**

Paket seçilmiş özetleri içerir; tüm örnek tahminleri, checkpoint'ler ve ham manifestler mevcut değildir. Hash eşleşmesi dosya bütünlüğünü doğrular, deneyin bağımsız yeniden üretimini veya dış doğruluğunu değil. Görüntü kalitesindeki kazanım sınıflandırma kazanımı anlamına gelmez. Uygulama biyolojik teşhis aracı değildir.

## İş planı ve kabul

[İş paketleri](project-management/ISSUES.md) son onaylanan ana raporun Tablo 10 planını izler. WP6: 16–23 Aralık adaptif servis; WP7: 24–31 Aralık sistem entegrasyonu/test; WP8: 1–10 Ocak son doğrulama/rapor. Bunlar **plan**; bu teslim V2 geliştirmesini başlatmaz. Danışman görüşmesi ve konu onayı kullanıcı tarafından tamamlandı olarak bildirilmiştir; resmî belge varsayılmaz.

## Doğrulama ve kaynak teslimi

~~~sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -B -m pytest -q -rs -p no:cacheprovider tests
python -B -m ruff check --no-cache .
node --test tests/test_workspace_drag.cjs
cd apps/web
npm test
npm run lint
npm run typecheck
npm run build
cd ../..
python -B scripts/verify_bil401.py
python -B scripts/prepare_site.py /tmp/aquaenhance-site-preview
~~~

Son temiz commit için `python -B scripts/export_bil401_submission.py ../BIL401_Kaynak_Kod_Son_Teslim.zip` kullanın. Hedef yeni ve depo dışında olmalı; ZIP **20.000.000 bayttan küçük**, son commit'e bağlı ve güvenlik kontrolünden geçmiş olmalıdır. Bu arşiv kaynakları içerir, tam veri/model ortamını değil.

[Dağıtım sınırları](docs/DISTRIBUTION.md), [araştırma envanteri](research/README.md), [API sözleşmesi](docs/API.md), [web kullanımı](docs/WEB_APP.md). Gerçek remote/Issues/Pages URL'si doğrulanmadan bağlantı uydurulmaz. Kamuya açık yayın, mevcut Git geçmişi ve varlık hakları için ayrıca değerlendirme gerektirir; bu görev push/merge/yayın yetkisi vermez.
