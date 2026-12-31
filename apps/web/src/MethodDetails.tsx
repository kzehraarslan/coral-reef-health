import type { AdaptiveMetadata } from './state.ts';

export function MethodDetails({ classifierVisible, selectedMethod, technicalOpen }: {
  classifierVisible: boolean;
  selectedMethod?: AdaptiveMetadata;
  technicalOpen: boolean;
}) {
  return (
    <div className="method-content">
      <section>
        <h3>Görüntü iyileştirme</h3>
        <p>Manuel modda beyaz dengesini ayarlayabilir, otomatik modda yöntemi uygulamaya bırakabilirsiniz. Renk ve kontrast değişebilir; gerçek renklerin geri kazanılması garanti edilmez. İnce ayrıntılar azalabilir.</p>
      </section>
      {classifierVisible && (
        <section>
          <h3>Mercan sağlığı analizi</h3>
          <p>Genel sağlık analizi sağlıklı, beyazlaşmış ve ölü sınıflarını kapsar. Beyazlaşma analizi yalnızca sağlıklı ve beyazlaşmış sınıflarını ayırır. Her iki model de orijinal görüntüyü kullanır. Sonuçlar araştırma amaçlıdır; biyolojik teşhis değildir.</p>
          <p>Yalnızca mercan içeren görüntüler kullanın. Model, görüntüde mercan bulunup bulunmadığını doğrulamaz. Skorlar kalibre edilmemiştir ve gerçek doğruluk olasılıkları olarak yorumlanmamalıdır. Farklı veri kaynaklarında başarı değişebilir.</p>
        </section>
      )}
      <section>
        <h3>Gizlilik ve dosyalar</h3>
        <p>Seçilen veya yüklenen görüntüler işleme servisine gönderilir. Normal işlem sonunda geçici dosyalar silinir; beklenmedik sunucu kapanmalarında otomatik temizleme garanti edilemez. Çıktılar tarayıcıdan PNG olarak indirilebilir.</p>
        <p>Önizleme dosya çözünürlüğünü değiştirmez. Renk karşılaştırması için nötr arka planı kullanabilirsiniz.</p>
      </section>
      <details className="technical-details" open={technicalOpen}>
        <summary>Teknik ayrıntılar</summary>
        <p>Manuel (V1): Bilateral filtre (çap 9, sigma 75/75) → kısmi Gray World beyaz dengesi (varsayılan 0,50) → doğrudan gamma (0,85) → LAB-L CLAHE (limit 2, 8 × 8 ızgara).</p>
        <p>Adaptif (V2): Random Forest, orijinal görüntünün 18 özelliğini kullanarak A05 (maskeli beyaz dengesi + CLAHE) veya M2C (renk düzeltme matrisi + CLAHE) yöntemini seçer. Tahmin edilen SSIM farkı iki aday arasındaki model tahminidir; ölçülmüş SSIM veya güven olasılığı değildir.</p>
        {selectedMethod && (
          <div className="technical-result">
            <p>Son uygulanan yöntem: <strong>{selectedMethod.method}</strong></p>
            <p>Tahmini SSIM farkı (M2C − A05): {selectedMethod.predictedDelta.toLocaleString('tr-TR', { maximumSignificantDigits: 5, signDisplay: 'exceptZero' })}</p>
          </div>
        )}
        {classifierVisible && <p>EfficientNet-B3: üç sınıflı model BHD, ikili model BHD + NOAA ile eğitilmiştir. Etiket uzayları ve veri kaynakları farklıdır. İyileştirme sınıflandırma başarısını garanti etmez.</p>}
        <p>Görüntü yönü dosya bilgisine göre düzeltilir, şeffaf alanlar beyazla birleştirilir. Statik 8 bit PNG/JPEG, RGB olarak işlenir; renk profili kalibrasyonu yapılmaz.</p>
      </details>
      <section>
        <h3>Görsel kaynakları</h3>
        <p>Örnek mercan fotoğrafları: <a href="https://www.kaggle.com/datasets/sonainjamil/bhd-corals" target="_blank" rel="noreferrer">BHD Corals — Sonain Jamil (Kaggle)</a>, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>. Örnekler PNG biçimine dönüştürülmüştür; iyileştirilmiş sonuçlar AquaEnhance tarafından işlenir. Okyanus arka planı AquaEnhance için üretilmiştir.</p>
        <p>Veri kümesinin önerdiği akademik kaynak: <a href="https://doi.org/10.3390/bdcc5040053" target="_blank" rel="noreferrer">Jamil, S., Rahman, M. U. ve Haider, A. (2021). Bag of Features (BoF) Based Deep Learning Framework for Bleached Corals Detection. Big Data and Cognitive Computing, 5(4), 53.</a></p>
      </section>
    </div>
  );
}
