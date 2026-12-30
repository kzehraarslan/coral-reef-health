import { useRef, useState } from 'react';
import type { ChangeEvent, CSSProperties, DragEvent, FormEvent, ReactNode } from 'react';
import { ClassificationPanel } from './ClassificationPanel.tsx';
import { Icon } from './Icon.tsx';
import { Modal } from './Modal.tsx';
import type { ImageAsset } from './state.ts';
import { MAX_PIXELS, MAX_UPLOAD_BYTES, statusMessage } from './state.ts';
import { useWorkspace } from './useWorkspace.ts';

const examples = [
  { file: 'reef-430.png', label: 'Örnek 1', description: 'Dallı mercanlar ve balıklar' },
  { file: 'reef-540.png', label: 'Örnek 2', description: 'Kırmızı mercanlar ve resif' },
  { file: 'reef-410.png', label: 'Örnek 3', description: 'Mavi sularda mercan resifi' },
] as const;

const dimensions = (image: ImageAsset) => `${image.width} × ${image.height} piksel`;

function Photograph({
  title,
  image,
  placeholder,
  neutral,
  onExpand,
  children,
  ratio,
}: {
  title: string;
  image: ImageAsset | null;
  placeholder?: string;
  neutral: boolean;
  onExpand: () => void;
  children?: ReactNode;
  ratio?: number;
}) {
  return (
    <figure className="photo-group">
      <div className="photo-caption">
        <figcaption>{title}</figcaption>
        <div className="photo-tools">
          {image && (
            <button
              type="button"
              className="icon-button"
              aria-label={`${title} görüntüyü büyüt`}
              onClick={onExpand}
            >
              <Icon name="expand" />
            </button>
          )}
          {children}
        </div>
      </div>
      <div className={`photo-stage${neutral ? ' neutral-stage' : ''}`}>
        {image ? (
          <img
            src={image.url}
            alt={`${title} fotoğraf`}
            width={image.width}
            height={image.height}
          />
        ) : (
          <div className="result-placeholder" style={{ aspectRatio: ratio }}>
            <Icon name="compare" />
            <p>{placeholder}</p>
            <span>Renk dengesi ve kontrast</span>
          </div>
        )}
      </div>
      <div className="photo-meta">
        {image && (
          <>
            <span>{dimensions(image)}</span>
            <span className="filename" title={image.name}>
              {image.name}
            </span>
          </>
        )}
      </div>
    </figure>
  );
}

export default function App() {
  const { state, upload, uploadSample, process, classify, setClassificationMode, setStrength, setEnhancementMode, reset, clear } = useWorkspace();
  const [view, setView] = useState<'welcome' | 'workspace'>('workspace');
  const [dragging, setDragging] = useState(false);
  const [mode, setMode] = useState<'side' | 'slider'>('side');
  const [comparison, setComparison] = useState(50);
  const [neutral, setNeutral] = useState(false);
  const [method, setMethod] = useState(false);
  const [viewer, setViewer] = useState<'source' | 'result' | null>(null);
  const [sampleError, setSampleError] = useState('');
  const fileInput = useRef<HTMLInputElement>(null);
  const dragDepth = useRef(0);
  const loading = state.phase === 'uploading';
  const busy = state.phase === 'processing';
  const classifying = state.classification.phase === 'running';
  const classifierVisible = import.meta.env.VITE_PUBLIC_DEMO !== '1';
  const adaptive = state.enhancementMode === 'adaptive';
  const selectedMethod = state.result?.adaptive;
  const workspace = state.source !== null && view === 'workspace';
  const displayedImage =
    viewer === 'source' ? state.source : viewer === 'result' ? state.result : null;

  function takeFile(file?: File) {
    if (!file) return;
    setSampleError('');
    setViewer(null);
    setView('workspace');
    setMode('side');
    setComparison(50);
    void upload(file);
  }
  function onFile(event: ChangeEvent<HTMLInputElement>) {
    takeFile(event.currentTarget.files?.[0]);
    event.currentTarget.value = '';
  }
  function onDrop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    dragDepth.current = 0;
    if (event.dataTransfer.files.length !== 1) {
      setSampleError('Lütfen tek bir fotoğraf seçin.');
      return;
    }
    takeFile(event.dataTransfer.files[0]);
  }
  function sample(file: (typeof examples)[number]['file']) {
    setSampleError('');
    setViewer(null);
    setView('workspace');
    setMode('side');
    setComparison(50);
    void uploadSample(file);
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    setViewer(null);
    void process();
  }
  function changeStrength(value: number) {
    setViewer(null);
    setStrength(value);
  }

  return (
    <>
      <div className="ocean-environment" aria-hidden="true" />
      <div className="ocean-light" aria-hidden="true" />
      <a className="skip-link" href="#content">
        İçeriğe geç
      </a>
      <div className="app-shell">
        <header className="site-header">
          <button
            type="button"
            className="brand"
            onClick={() => setView('welcome')}
            aria-label="AquaEnhance başlangıç"
          >
            <svg className="brand-mark" viewBox="0 0 64 64" aria-hidden="true">
              <path d="M9 24C18 13 24 13 33 24s15 11 23 0M9 40c9-11 15-11 24 0s15 11 23 0" />
            </svg>
            <span>
              Aqua<span className="brand-light">Enhance</span>
              <span className="brand-point">.</span>
            </span>
          </button>
          <nav className="screen-nav" aria-label="Görünümler">
            <button
              type="button"
              aria-current={!workspace ? 'page' : undefined}
              onClick={() => setView('welcome')}
            >
              Başlangıç
            </button>
            {state.source && (
              <button
                type="button"
                aria-current={workspace ? 'page' : undefined}
                onClick={() => setView('workspace')}
              >
                Çalışma alanı
              </button>
            )}
          </nav>
          <button className="method-link" type="button" onClick={() => setMethod(true)}>
            <Icon name="info" />
            <span>Yöntem</span>
          </button>
        </header>
        <main id="content" tabIndex={-1}>
          {!workspace ? (
            <section className="screen welcome-screen" aria-labelledby="welcome-title">
              <div className="welcome-story">
                <p className="eyebrow">
                  <span className="small-rule" />
                  Su altı görüntü iyileştirme
                </p>
                <h1 id="welcome-title">
                  Su altına
                  <br />
                  <span>yeni bir bakış.</span>
                </h1>
                <p className="hero-description">
                  Fotoğraflarınızın renk ve kontrastını düzenleyin. Her değişikliği orijinaliyle yan
                  yana görün.
                </p>
                <section className="sample-gallery" aria-labelledby="sample-gallery-title">
                  <p className="sample-gallery-title" id="sample-gallery-title">Örnek görüntülerle deneyin</p>
                  <div className="sample-options">
                    {examples.map((example) => (
                      <button
                        key={example.file}
                        className="sample-option"
                        type="button"
                        onClick={() => sample(example.file)}
                        disabled={loading}
                        aria-label={`${example.label}: ${example.description}`}
                      >
                        <img src={`/assets/${example.file}`} alt="" width="227" height="227" />
                        <span>{example.label}</span>
                      </button>
                    ))}
                  </div>
                  <p style={{ fontSize: '11px', lineHeight: 1.5, color: '#cbe8ee', margin: '10px 0 0' }}>
                    Kaynak: <a href="https://www.kaggle.com/datasets/sonainjamil/bhd-corals" target="_blank" rel="noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>BHD Corals — Sonain Jamil</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer" style={{ color: 'inherit', textDecoration: 'underline' }}>CC BY 4.0</a>
                    {' · PNG biçimine dönüştürülmüştür.'}
                  </p>
                </section>
              </div>
              <div className="upload-pod glass" aria-busy={loading}>
                <div className="pod-heading">
                  <span className="pod-index">01</span>
                  <span>Fotoğrafınızla başlayın</span>
                  <span className="pod-dot" aria-hidden="true" />
                </div>
                <section
                  aria-label="Fotoğraf yükleme alanı"
                  className={`upload-target${dragging ? ' is-dragging' : ''}`}
                  onDragEnter={(event) => {
                    event.preventDefault();
                    dragDepth.current += 1;
                    setDragging(true);
                  }}
                  onDragLeave={(event) => {
                    event.preventDefault();
                    dragDepth.current -= 1;
                    if (dragDepth.current <= 0) setDragging(false);
                  }}
                  onDragOver={(event) => {
                    event.preventDefault();
                    event.dataTransfer.dropEffect = 'copy';
                  }}
                  onDrop={onDrop}
                >
                  <div className="upload-symbol" aria-hidden="true">
                    <Icon name="upload" />
                  </div>
                  <h2>{loading ? 'Fotoğraf hazırlanıyor…' : 'Okyanustan bir kare.'}</h2>
                  <p>
                    Fotoğrafınızı bu alana sürükleyin
                    <br />
                    veya cihazınızdan seçin.
                  </p>
                  <button
                    className="button button-aqua"
                    type="button"
                    onClick={() => fileInput.current?.click()}
                  >
                    Fotoğraf seç <Icon name="arrow" />
                  </button>
                </section>
                <div className="upload-formats">
                  <span>8 bit PNG veya JPEG</span>
                  <span>·</span>
                  <span>{MAX_PIXELS / 1_000_000} MP · {MAX_UPLOAD_BYTES / (1024 * 1024)} MiB</span>
                </div>
                {(state.error || sampleError) && (
                  <p className="upload-error" role="alert">
                    {sampleError || state.error}
                  </p>
                )}
                {loading && (
                  <button type="button" className="cancel-upload" onClick={clear}>
                    Yüklemeyi iptal et
                  </button>
                )}
              </div>
            </section>
          ) : (
            <section className="screen workspace-screen" aria-labelledby="workspace-title">
              <div className="workspace-heading">
                <div>
                  <p className="eyebrow">Görüntü çalışma alanı</p>
                  <h1 id="workspace-title">İki görünüm. Tek fotoğraf.</h1>
                </div>
                <div className="workspace-view-tools">
                  <label className="neutral-control">
                    <input
                      type="checkbox"
                      checked={neutral}
                      onChange={(event) => setNeutral(event.currentTarget.checked)}
                    />
                    Nötr çevre
                  </label>
                  <fieldset className="comparison-switch">
                    <legend className="visually-hidden">Karşılaştırma görünümü</legend>
                    <button
                      type="button"
                      aria-pressed={mode === 'side' || !state.result}
                      onClick={() => setMode('side')}
                    >
                      Yan yana
                    </button>
                    <button
                      type="button"
                      disabled={!state.result}
                      aria-pressed={mode === 'slider' && Boolean(state.result)}
                      onClick={() => setMode('slider')}
                    >
                      <Icon name="compare" />
                      Karşılaştır
                    </button>
                  </fieldset>
                </div>
              </div>
              {mode !== 'slider' || !state.result ? (
                <div className="photo-grid" aria-busy={busy}>
                  <Photograph
                    title="Orijinal"
                    image={state.source}
                    neutral={neutral}
                    onExpand={() => setViewer('source')}
                  >
                    <button
                      type="button"
                      className="icon-button"
                      aria-label="Fotoğrafı değiştir"
                      onClick={() => fileInput.current?.click()}
                    >
                      <Icon name="upload" />
                    </button>
                    <button
                      type="button"
                      className="icon-button"
                      aria-label="Fotoğrafı kaldır"
                      onClick={() => {
                        setViewer(null);
                        clear();
                      }}
                    >
                      <Icon name="close" />
                    </button>
                  </Photograph>
                  <Photograph
                    title="İyileştirilmiş"
                    ratio={state.source ? state.source.width / state.source.height : 1}
                    image={state.result}
                    neutral={neutral}
                    onExpand={() => setViewer('result')}
                    placeholder={
                      busy
                        ? 'Görüntü işleniyor…'
                        : state.phase === 'changed'
                          ? 'Yeni ayar, yeni görünüm.'
                          : 'Yeni görünüm burada.'
                    }
                  />
                </div>
              ) : (
                <div
                  className="slider-comparison"
                  style={{ '--compare-position': `${comparison}%` } as CSSProperties}
                >
                  <div className="comparison-labels">
                    <span>Orijinal</span>
                    <span>İyileştirilmiş</span>
                  </div>
                  <div className={`comparison-frame${neutral ? ' neutral-stage' : ''}`}>
                    <div className="compare-stage">
                      <img
                        src={state.source?.url}
                        alt="Karşılaştırmanın orijinal fotoğrafı"
                        width={state.source?.width}
                        height={state.source?.height}
                      />
                      <img
                        className="compare-enhanced"
                        src={state.result.url}
                        alt="Karşılaştırmanın iyileştirilmiş fotoğrafı"
                        width={state.result.width}
                        height={state.result.height}
                      />
                      <div className="compare-divider" aria-hidden="true">
                        <span>
                          <Icon name="compare" />
                        </span>
                      </div>
                    </div>
                  </div>
                  <label className="compare-range-label" htmlFor="compare-range">
                    Karşılaştırma çizgisi · %{comparison}
                    <input
                      id="compare-range"
                      type="range"
                      min="0"
                      max="100"
                      value={comparison}
                      onChange={(event) => setComparison(Number(event.currentTarget.value))}
                    />
                  </label>
                </div>
              )}
              <form className="processing-bar glass" onSubmit={submit}>
                <div className="enhancement-mode">
                  <span className="control-label">İyileştirme modu</span>
                  <fieldset className="comparison-switch">
                    <legend className="visually-hidden">İyileştirme modu</legend>
                    <button
                      type="button"
                      aria-pressed={!adaptive}
                      onClick={() => {
                        setViewer(null);
                        setEnhancementMode('manual');
                      }}
                    >
                      Manuel (V1)
                    </button>
                    <button
                      type="button"
                      aria-pressed={adaptive}
                      onClick={() => {
                        setViewer(null);
                        setEnhancementMode('adaptive');
                      }}
                    >
                      Adaptif (V2)
                    </button>
                  </fieldset>
                </div>
                {adaptive ? (
                  <div className="balance-control adaptive-summary" aria-live="polite">
                    {selectedMethod ? (
                      <>
                        <strong>Seçilen yöntem: {selectedMethod.method}</strong>
                        <span>
                          {selectedMethod.method === 'A05'
                            ? 'Maskeli beyaz dengesi + CLAHE'
                            : 'Renk düzeltme matrisi + CLAHE'}
                        </span>
                        <span>
                          Tahmini SSIM farkı (M2C − A05):{' '}
                          {selectedMethod.predictedDelta.toLocaleString('tr-TR', {
                            maximumSignificantDigits: 5,
                            signDisplay: 'exceptZero',
                          })}
                        </span>
                        <small>Ölçülmüş kalite skoru değildir.</small>
                      </>
                    ) : (
                      <>
                        <strong>Otomatik yöntem seçimi</strong>
                        <span>Random Forest, A05 ve M2C arasından görüntüye uygun yöntemi seçer.</span>
                      </>
                    )}
                  </div>
                ) : (
                  <div className="balance-control">
                    <div className="control-label">
                      <label htmlFor="wb-range">Beyaz dengesi</label>
                      <output htmlFor="wb-range">
                        {state.strength.toLocaleString('tr-TR', {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 2,
                        })}
                      </output>
                    </div>
                    <input
                      id="wb-range"
                      type="range"
                      min="0"
                      max="1"
                      step="0.05"
                      value={state.strength}
                      onChange={(event) => changeStrength(Number(event.currentTarget.value))}
                    />
                    <div className="range-ends" aria-hidden="true">
                      <span>Yumuşak</span>
                      <span>Güçlü</span>
                    </div>
                  </div>
                )}
                <div className={`processing-actions${adaptive ? ' adaptive-actions' : ''}`}>
                  <button
                    className="button button-aqua"
                    type="submit"
                    id="enhance-btn"
                    disabled={busy || classifying}
                  >
                    {busy ? 'İşleniyor…' : 'Görüntüyü iyileştir'}
                    <Icon name="arrow" />
                  </button>
                  {!adaptive && (
                    <button
                      className="icon-button reset-button"
                      type="button"
                      onClick={() => {
                        setViewer(null);
                        reset();
                      }}
                      aria-label="Beyaz dengesini sıfırla"
                    >
                      <Icon name="reset" />
                    </button>
                  )}
                  {state.result ? (
                    <a
                      className="button button-pearl"
                      href={state.result.url}
                      download="aquaenhance.png"
                    >
                      <Icon name="download" />
                      PNG indir
                    </a>
                  ) : (
                    <button className="button button-pearl" type="button" disabled>
                      <Icon name="download" />
                      PNG indir
                    </button>
                  )}
                </div>
              </form>
              {classifierVisible && (
                <ClassificationPanel state={state.classification} mode={state.classificationMode} onModeChange={setClassificationMode} disabled={busy} onAnalyze={() => void classify()} />
              )}
              <div className="workspace-footnote">
                <span>Önizleme büyür; dosya çözünürlüğü korunur.</span>
                <button type="button" onClick={() => fileInput.current?.click()}>
                  Başka fotoğraf seç <Icon name="arrow" />
                </button>
              </div>
              {(state.phase === 'error' || sampleError) && (
                <p className="upload-error" role="alert">
                  {sampleError || state.error}
                </p>
              )}
            </section>
          )}
          <input
            ref={fileInput}
            type="file"
            accept="image/png,image/jpeg"
            hidden
            onChange={onFile}
            aria-label="Fotoğraf dosyası"
          />
        </main>
        <p className="live-status" role="status" aria-live="polite" aria-atomic="true">
          {state.phase !== 'error' ? statusMessage(state) : ''}
        </p>
        <footer className="site-footer">
          <span className="footer-signature">
            AquaEnhance
            <span className="footer-dot" />
            Su altı görüntüleme
          </span>
          <button type="button" onClick={() => setMethod(true)}>
            Yöntem ve sınırlar <Icon name="arrow" />
          </button>
        </footer>
      </div>
      {method && (
        <Modal title="Yöntem ve sınırlar" onClose={() => setMethod(false)}>
          <p>
            Manuel (V1): Bilateral filtre (çap 9, sigma 75/75) → kısmi Gray World beyaz dengesi (varsayılan 0,50)
            → doğrudan gamma (0,85) → LAB-L CLAHE (limit 2, 8 × 8 ızgara).
          </p>
          <p>
            Adaptif (V2): dondurulmuş Random Forest modeli orijinal görüntünün 18 özelliğini
            kullanarak A05 (maskeli beyaz dengesi + CLAHE) veya M2C (renk düzeltme matrisi +
            CLAHE) yöntemini seçer. Tahmin edilen SSIM farkı iki aday arasındaki model
            tahminidir; ölçülmüş SSIM veya güven olasılığı değildir.
          </p>
          <p>
            İşlem renk ve kontrastı değiştirir. Fiziksel renk doğruluğu veya sınıflandırma başarısı
            artışı garanti edilmez. Mercan analizi yalnız orijinal görüntüyü kullanır; BHD üzerinde üç sınıflı (sağlıklı, beyazlaşmış, ölü) ve BHD + NOAA üzerinde iki sınıflı araştırma modelleri sunar. İki mod farklı etiket uzaylarına ve veri kaynaklarına sahiptir; skorlar kalibre edilmemiştir, biyolojik teşhis değildir. İnce dokular ve
            ayrıntılar azalabilir; bu etki kontrollü yöntem değerlendirmesi gerektirir.
          </p>
          <p>
            Görüntü yönü dosya bilgisine göre düzeltilir; şeffaf alanlar beyazla birleştirilir ve
            dosya 8 bit RGB olarak işlenir. Renk profili kalibrasyonu yapılmaz. Önizleme büyütmesi
            dosya çözünürlüğünü değiştirmez. Renk değerlendirmesi için nötr çevreyi
            kullanabilirsiniz.
          </p>
          <p>
            Atmosfer görseli AquaEnhance için üretilmiştir. Örnek mercan fotoğrafları yöntemin görsel olarak denenmesi içindir. Kaynak: <a href="https://www.kaggle.com/datasets/sonainjamil/bhd-corals" target="_blank" rel="noreferrer">BHD Corals — Sonain Jamil</a> (Bleached), <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>. Örnekler PNG biçimine dönüştürülmüştür; iyileştirilmiş sonuçlar AquaEnhance tarafından işlenir.
            Seçilen veya yüklenen görüntüler işleme servisine gönderilir.
          </p>
        </Modal>
      )}
      {displayedImage && (
        <Modal
          title={viewer === 'source' ? 'Orijinal' : 'İyileştirilmiş'}
          className={`viewer-dialog${neutral ? ' neutral-viewer' : ''}`}
          onClose={() => setViewer(null)}
        >
          <img
            src={displayedImage.url}
            alt={
              viewer === 'source'
                ? 'Orijinal fotoğrafın büyük görünümü'
                : 'İyileştirilmiş fotoğrafın büyük görünümü'
            }
            width={displayedImage.width}
            height={displayedImage.height}
          />
          <p className="photo-meta">{dimensions(displayedImage)}</p>
        </Modal>
      )}
    </>
  );
}
