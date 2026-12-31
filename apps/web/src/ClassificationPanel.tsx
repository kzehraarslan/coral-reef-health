import type { ClassificationMode, ClassificationState, ExplanationState } from './state.ts';

import { formatModelScore } from './display.ts';
const labels = { healthy: 'Sağlıklı', bleached: 'Beyazlaşmış', dead: 'Ölü' } as const;

export function ClassificationPanel({ state, mode, disabled, onAnalyze, onModeChange, explanation, onExplain, onHideExplanation }: {
  state: ClassificationState;
  mode: ClassificationMode;
  disabled: boolean;
  explanation: ExplanationState;
  onExplain: () => void;
  onHideExplanation: () => void;
  onAnalyze: () => void;
  onModeChange: (mode: ClassificationMode) => void;
}) {
  const running = state.phase === 'running';
  const explaining = explanation.phase === 'running';
  const result = state.phase === 'done' ? state.result : null;
  const scores = result ? [
    { key: 'healthy' as const, score: result.score_healthy },
    { key: 'bleached' as const, score: result.score_bleached },
    ...('score_dead' in result ? [{ key: 'dead' as const, score: result.score_dead }] : []),
  ] : [];
  return (
    <section className="classification-panel glass" aria-labelledby="classification-title" aria-busy={running || explaining}>
      <div className="classification-heading">
        <div>
          <h2 id="classification-title">Mercan sağlığı analizi</h2>
          <p>Analiz orijinal görüntü üzerinden yapılır.</p>
        </div>
        <button type="button" className="button button-aqua" onClick={onAnalyze} disabled={disabled || running || explaining}>
          {running ? 'Analiz ediliyor…' : 'Mercanı analiz et'}
        </button>
      </div>
      <fieldset className="comparison-switch classification-mode">
        <legend className="visually-hidden">Analiz modu</legend>
        <button type="button" aria-pressed={mode === 'bhd'} disabled={disabled || running || explaining} onClick={() => onModeChange('bhd')}>Genel sağlık</button>
        <button type="button" aria-pressed={mode === 'binary'} disabled={disabled || running || explaining} onClick={() => onModeChange('binary')}>Beyazlaşma</button>
      </fieldset>
      <p className="classification-mode-description">{mode === 'bhd' ? 'Sağlıklı, beyazlaşmış veya ölü.' : 'Sağlıklı veya beyazlaşmış; ölü sınıfını kapsamaz.'} Yalnızca mercan içeren görüntüler kullanın; model mercan varlığını doğrulamaz.</p>
      {result && (
        <div className="classification-result" role="status">
          <div className="classification-verdict">
            <span>Modelin tahmini</span>
            <strong className={`class-${result.label}`}>{labels[result.label]}</strong>
          </div>
          <div className="classification-scores">
            <p className="classification-score-label">Model skorları</p>
            {scores.map(({ key, score }) => (
              <div key={key} className={`classification-score class-${key}`}>
                <div><span>{labels[key]}</span><strong>{formatModelScore(score)}</strong></div>
                {/* biome-ignore lint/a11y/useSemanticElements: native meter ignores custom class colors in Safari; the ARIA meter preserves semantics. */}
                <div className="classification-track" role="meter" aria-valuemin={0} aria-valuemax={1} aria-valuenow={score} aria-valuetext={formatModelScore(score)} aria-label={labels[key]}>
                  <span className="classification-fill" style={{ width: `${score * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
      {result && mode === 'bhd' && (
        <div className="gradcam-panel">
          <div className="gradcam-heading">
            <div>
              <h3>Modelin odaklandığı bölgeler</h3>
              <p>Grad-CAM ile tahmini etkileyen görsel bölgeleri inceleyin.</p>
            </div>
            <button type="button" className="button button-quiet"
              disabled={disabled || explaining}
              onClick={explanation.phase === 'done' ? onHideExplanation : onExplain}
              aria-expanded={explanation.phase === 'done'}>
              {explaining ? 'Harita oluşturuluyor…' : explanation.phase === 'done' ? 'Haritayı gizle' : 'Odak haritasını göster'}
            </button>
          </div>
          {explaining && <p role="status" className="classification-note">Odak haritası hazırlanıyor…</p>}
          {explanation.phase === 'error' && <p role="alert" className="upload-error">{explanation.message}</p>}
          {explanation.phase === 'done' && (
            <figure className="gradcam-figure">
              <img src={explanation.image.url} width={explanation.image.width} height={explanation.image.height}
                alt={`Orijinal fotoğraf üzerinde ${labels[result.label]} tahmini için Grad-CAM odak haritası`} />
              <figcaption>
                <div className="gradcam-legend">
                  <span>Düşük</span><span className="gradcam-scale" aria-hidden="true" /><span>Yüksek</span>
                </div>
                <p>Sıcak renkler, tahmin edilen sınıf için daha güçlü göreli aktivasyonu gösterir. Mercan sınırlarını veya hasar oranını ölçmez.</p>
              </figcaption>
            </figure>
          )}
        </div>
      )}
      {running && <p role="status" className="classification-note">Orijinal görüntü analiz ediliyor. Bu işlem biraz sürebilir.</p>}
      {state.phase === 'error' && <p role="alert" className="upload-error">{state.message}</p>}
      <p className="classification-note">Araştırma amaçlıdır; biyolojik teşhis değildir. Model skorları kalibre edilmemiştir ve kesinlik göstermez.</p>
    </section>
  );
}
