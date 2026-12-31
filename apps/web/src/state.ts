export const DEFAULT_STRENGTH = 0.5;
const publicDemo = import.meta.env?.VITE_PUBLIC_DEMO === '1';
export const MAX_UPLOAD_BYTES = (publicDemo ? 8 : 40) * 1024 * 1024;
export const MAX_PIXELS = publicDemo ? 2_000_000 : 12_000_000;

export type ClassificationMode = 'bhd' | 'binary';

export type ClassificationResult = {
  model_id: 'efficientnet_b3_mixed_seed42_epoch8';
  label: 'bleached' | 'healthy';
  score_bleached: number;
  score_healthy: number;
} | {
  model_id: 'efficientnet_b3_bhd_raw_seed42_epoch6';
  label: 'bleached' | 'dead' | 'healthy';
  score_bleached: number;
  score_dead: number;
  score_healthy: number;
};
export type ClassificationState =
  | { phase: 'idle' }
  | { phase: 'running' }
  | { phase: 'done'; result: ClassificationResult }
  | { phase: 'error'; message: string };

export type ExplanationState =
  | { phase: 'idle' | 'running' }
  | { phase: 'done'; image: ImageAsset }
  | { phase: 'error'; message: string };

export type EnhancementMode = 'manual' | 'adaptive';
export type AdaptiveMetadata = { method: 'A05' | 'M2C'; predictedDelta: number };

export type ImageAsset = {
  blob: Blob;
  url: string;
  width: number;
  height: number;
  name: string;
  adaptive?: AdaptiveMetadata;
};
export type Phase = 'empty' | 'uploading' | 'ready' | 'processing' | 'done' | 'changed' | 'error';
export type WorkspaceState = {
  phase: Phase;
  requestId: number;
  source: ImageAsset | null;
  result: ImageAsset | null;
  strength: number;
  enhancementMode: EnhancementMode;
  error: string | null;
  classification: ClassificationState;
  explanation: ExplanationState;
  classificationMode: ClassificationMode;
};
export const initialState: WorkspaceState = {
  phase: 'empty',
  requestId: 0,
  source: null,
  result: null,
  strength: DEFAULT_STRENGTH,
  enhancementMode: 'manual',
  error: null,
  classification: { phase: 'idle' },
  explanation: { phase: 'idle' },
  classificationMode: 'bhd',
};
export type Action =
  | { type: 'upload'; id: number }
  | { type: 'loaded'; id: number; source: ImageAsset }
  | { type: 'process'; id: number }
  | { type: 'processed'; id: number; result: ImageAsset }
  | { type: 'failed'; id: number; message: string }
  | { type: 'mode'; id: number; value: EnhancementMode }
  | { type: 'parameter'; id: number; value: number }
  | { type: 'reset'; id: number }
  | { type: 'classificationMode'; id: number; value: ClassificationMode }
  | { type: 'classify'; id: number }
  | { type: 'classified'; id: number; result: ClassificationResult }
  | { type: 'classificationFailed'; id: number; message: string }
  | { type: 'explain'; id: number }
  | { type: 'explained'; id: number; image: ImageAsset }
  | { type: 'explanationFailed'; id: number; message: string }
  | { type: 'hideExplanation'; id: number }
  | { type: 'clear'; id: number };

export function workspaceReducer(state: WorkspaceState, action: Action): WorkspaceState {
  if (action.id < state.requestId) return state;
  switch (action.type) {
    case 'upload':
      return {
        ...initialState,
        strength: state.strength,
        enhancementMode: state.enhancementMode,
        classificationMode: state.classificationMode,
        phase: 'uploading',
        requestId: action.id,
      };
    case 'loaded':
      if (action.id !== state.requestId || state.phase !== 'uploading') return state;
      return { ...state, source: action.source, phase: 'ready', error: null };
    case 'process':
      if (!state.source || state.classification.phase === 'running' || state.explanation.phase === 'running') return state;
      return { ...state, requestId: action.id, result: null, phase: 'processing', error: null };
    case 'processed':
      if (action.id !== state.requestId || state.phase !== 'processing') return state;
      return { ...state, result: action.result, phase: 'done', error: null };
    case 'failed':
      if (action.id !== state.requestId) return state;
      return { ...state, result: null, phase: 'error', error: action.message };
    case 'classificationMode':
      if (state.phase === 'processing' || state.phase === 'uploading' || state.classification.phase === 'running' || state.explanation.phase === 'running' || action.value === state.classificationMode) return state;
      return { ...state, requestId: action.id, classificationMode: action.value, classification: { phase: 'idle' }, explanation: { phase: 'idle' } };
    case 'classify':
      if (!state.source || state.phase === 'processing' || state.classification.phase === 'running' || state.explanation.phase === 'running') return state;
      return { ...state, requestId: action.id, classification: { phase: 'running' }, explanation: { phase: 'idle' } };
    case 'classified':
      if (action.id !== state.requestId || state.classification.phase !== 'running') return state;
      return { ...state, classification: { phase: 'done', result: action.result } };
    case 'classificationFailed':
      if (action.id !== state.requestId || state.classification.phase !== 'running') return state;
      return { ...state, classification: { phase: 'error', message: action.message } };
    case 'explain':
      if (!state.source || state.phase === 'processing' || state.classification.phase !== 'done' || state.classificationMode !== 'bhd' || state.explanation.phase === 'running') return state;
      return { ...state, requestId: action.id, explanation: { phase: 'running' } };
    case 'explained':
      if (action.id !== state.requestId || state.explanation.phase !== 'running') return state;
      return { ...state, explanation: { phase: 'done', image: action.image } };
    case 'explanationFailed':
      if (action.id !== state.requestId || state.explanation.phase !== 'running') return state;
      return { ...state, explanation: { phase: 'error', message: action.message } };
    case 'hideExplanation':
      return { ...state, requestId: action.id, explanation: { phase: 'idle' } };
    case 'mode':
      if (action.value === state.enhancementMode) return state;
      return {
        ...state,
        requestId: action.id,
        enhancementMode: action.value,
        result: null,
        explanation: state.explanation.phase === 'running' ? { phase: 'idle' } : state.explanation,
        classification: state.classification.phase === 'running' ? { phase: 'idle' } : state.classification,
        phase: state.source ? 'changed' : 'empty',
        error: null,
      };
    case 'parameter':
      if (state.enhancementMode !== 'manual') return state;
      if (!Number.isFinite(action.value) || action.value < 0 || action.value > 1) return state;
      return {
        ...state,
        requestId: action.id,
        strength: action.value,
        result: null,
        explanation: state.explanation.phase === 'running' ? { phase: 'idle' } : state.explanation,
        classification: state.classification.phase === 'running' ? { phase: 'idle' } : state.classification,
        phase: state.source ? 'changed' : 'empty',
        error: null,
      };
    case 'reset':
      return {
        ...state,
        requestId: action.id,
        strength: DEFAULT_STRENGTH,
        result: null,
        explanation: state.explanation.phase === 'running' ? { phase: 'idle' } : state.explanation,
        classification: state.classification.phase === 'running' ? { phase: 'idle' } : state.classification,
        phase: state.source ? 'ready' : 'empty',
        error: null,
      };
    case 'clear':
      return { ...initialState, requestId: action.id };
  }
}

export function statusMessage(state: WorkspaceState): string {
  switch (state.phase) {
    case 'empty':
      return '';
    case 'uploading':
      return 'Fotoğraf yükleniyor ve doğrulanıyor…';
    case 'ready':
      return 'Fotoğraf hazır. İşleme başlayabilirsiniz.';
    case 'processing':
      return 'Görüntü işleniyor…';
    case 'done':
      return 'İşlem tamamlandı. PNG hazır.';
    case 'changed':
      return 'Ayar değişti. Yeni sonucu görmek için görüntüyü iyileştirin.';
    case 'error':
      return state.error ?? 'İşlem tamamlanamadı.';
  }
}
