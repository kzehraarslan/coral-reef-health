import type { ClassificationMode, ClassificationState } from './state.ts';

const percent = (score: number) => score.toLocaleString('tr-TR', {
  style: 'percent', maximumFractionDigits: 2,
});
const labels = { healthy: 'Sağlıklı sınıfı', bleached: 'Beyazlaşmış', dead: 'Ölü' } as const;

export function ClassificationPanel({ state, mode, disabled, onAnalyze, onModeChange }: {
  state: ClassificationState;
  mode: ClassificationMode;
  disabled: boolean;
  onAnalyze: () => void;
  onModeChange: (mode: ClassificationMode) => void;
}) {
  const running = state.phase === 'running';
  const result = state.phase === 'done' ? state.result : null;
  const scores = result ? [
    { key: 'healthy' as const, score: result.score_healthy },
    { key: 'bleached' as const, score: result.score_bleached },
    ...('score_dead' in result ? [{ key: 'dead' as const, score: result.score_dead }] : []),
  ] : [];
  return (
    <section className="classification-panel glass" aria-labelledby="classification-title" aria-busy={running}>
      <div className="classification-heading">
        <div>
          <h2 id="classification-title">Mercan sağlığı analizi</h2>
          <p>Orijinal fotoğraf · EfficientNet-B3 · {mode === 'bhd' ? 'BHD' : 'BHD + NOAA'}</p>
        </div>
        <button type="button" className="button button-aqua" onClick={onAnalyze} disabled={disabled || running}>
          {running ? 'Analiz ediliyor…' : 'Mercanı analiz et'}
        </button>
      </div>
      <fieldset className="comparison-switch classification-mode">
        <legend className="visually-hidden">Analiz modu</legend>
        <button type="button" aria-pressed={mode === 'bhd'} disabled={disabled || running} onClick={() => onModeChange('bhd')}>Üç sınıflı sağlık</button>
        <button type="button" aria-pressed={mode === 'binary'} disabled={disabled || running} onClick={() => onModeChange('binary')}>İkili beyazlaşma</button>
      </fieldset>
      {result && (
        <div className="classification-result" role="status">
          <div className="classification-verdict">
            <span>Modelin tahmini</span>
            <strong className={`class-${result.label}`}>{labels[result.label]}</strong>
          </div>
          <div className="classification-scores">
            <p className="classification-score-label">Kalibre edilmemiş model skorları</p>
            {scores.map(({ key, score }) => (
              <div key={key} className={`classification-score class-${key}`}>
                <div><span>{labels[key]}</span><strong>{percent(score)}</strong></div>
                {/* biome-ignore lint/a11y/useSemanticElements: native meter ignores custom class colors in Safari; the ARIA meter preserves semantics. */}
                <div className="classification-track" role="meter" aria-valuemin={0} aria-valuemax={1} aria-valuenow={score} aria-label={labels[key]}>
                  <span className="classification-fill" style={{ width: `${score * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
      {running && <p role="status" className="classification-note">Model yükleniyor ve orijinal görüntü analiz ediliyor…</p>}
      {state.phase === 'error' && <p role="alert" className="upload-error">{state.message}</p>}
      <p className="classification-note">{mode === 'bhd' ? 'BHD ile eğitilmiş üç sınıflı araştırma modeli; farklı kaynaklarda genellemesi sınırlıdır.' : 'BHD + NOAA ile eğitilmiş ikili araştırma modeli; ölü mercan sınıfını tanımaz.'} Skorlar kalibre edilmemiştir ve biyolojik teşhis değildir.</p>
    </section>
  );
}
