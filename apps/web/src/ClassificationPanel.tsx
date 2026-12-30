import type { ClassificationState } from './state.ts';

const percent = (score: number) => score.toLocaleString('tr-TR', {
  style: 'percent', maximumFractionDigits: 2,
});

export function ClassificationPanel({ state, disabled, onAnalyze }: {
  state: ClassificationState;
  disabled: boolean;
  onAnalyze: () => void;
}) {
  const running = state.phase === 'running';
  return (
    <section className="classification-panel glass" aria-labelledby="classification-title" aria-busy={running}>
      <div className="classification-heading">
        <div>
          <h2 id="classification-title">Mercan sağlığı analizi</h2>
          <p>Orijinal fotoğraf · EfficientNet-B3</p>
        </div>
        <button type="button" className="button button-aqua" onClick={onAnalyze} disabled={disabled || running}>
          {running ? 'Analiz ediliyor…' : 'Mercanı analiz et'}
        </button>
      </div>
      {state.phase === 'done' && (
        <div className="classification-result" role="status">
          <div className="classification-verdict">
            <span>Modelin tahmini</span>
            <strong>{state.result.label === 'bleached' ? 'Beyazlaşmış' : 'Sağlıklı sınıfı'}</strong>
          </div>
          <div className="classification-scores">
            <p className="classification-score-label">Kalibre edilmemiş model skorları</p>
            {([
              ['Beyazlaşmış', state.result.score_bleached],
              ['Sağlıklı sınıfı', state.result.score_healthy],
            ] as const).map(([label, score]) => (
              <div key={label} className="classification-score">
                <div><span>{label}</span><strong>{percent(score)}</strong></div>
                <meter min={0} max={1} value={score} aria-label={label} />
              </div>
            ))}
          </div>
        </div>
      )}
      {state.phase === 'error' && <p role="alert" className="upload-error">{state.message}</p>}
      <p className="classification-note">Araştırma prototipi. İki sınıfla sınırlıdır; model skorları kalibre edilmemiştir ve biyolojik teşhis değildir. İyileştirmenin sınıflandırma başarısına etkisi ayrıca değerlendirilmektedir.</p>
    </section>
  );
}
