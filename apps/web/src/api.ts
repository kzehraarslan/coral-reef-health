import type { AdaptiveMetadata, ClassificationMode, ClassificationResult } from './state.ts';
import { MAX_PIXELS, MAX_UPLOAD_BYTES } from './state.ts';

const messages: Record<string, string> = {
  explanation_unavailable: 'Bu görüntü için anlamlı bir odak haritası oluşturulamadı.',
  classifier_unavailable: 'Mercan sınıflandırma modeli şu anda kullanılamıyor.',
  adaptive_unavailable: 'Adaptif model şu anda kullanılamıyor. Manuel modu seçebilir veya daha sonra yeniden deneyebilirsiniz.',
  busy: 'Başka bir işlem sürüyor. Biraz sonra yeniden deneyin.',
  upload_limit: `Dosya en fazla ${MAX_UPLOAD_BYTES / (1024 * 1024)} MiB olabilir.`,
  empty_upload: 'Dosya boş. Başka bir PNG veya JPEG seçin.',
  pixel_limit: `Görüntü en fazla ${MAX_PIXELS / 1_000_000} megapiksel olabilir.`,
  invalid_image: 'Görüntü okunamadı. Sağlam bir PNG veya JPEG dosyası seçin.',
  format_mismatch: 'Dosya içeriği PNG veya JPEG türüyle eşleşmiyor.',
  media_type: 'Yalnız PNG ve JPEG dosyaları destekleniyor.',
  animated_image: 'Hareketli PNG desteklenmiyor.',
  bit_depth: 'Lütfen 8 bit PNG veya JPEG kullanın.',
  wb_strength: 'Beyaz dengesi 0 ile 1 arasında olmalı.',
  timeout: 'İşlem zaman aşımına uğradı. Daha küçük bir görüntü deneyin.',
  processing_timeout: 'İşlem zaman aşımına uğradı. Daha küçük bir görüntü deneyin.',
  classification_timeout: 'Model yükleme veya analiz zaman aşımına uğradı. Biraz sonra yeniden deneyin.',
  upload_timeout: 'Yükleme zaman aşımına uğradı. Yeniden deneyin.',
  network: 'Uygulamaya ulaşılamadı. Bağlantıyı kontrol edip yeniden deneyin.',
  invalid_response: 'Görüntü sonucu alınamadı. Lütfen yeniden deneyin.',
};
export class ApiError extends Error {
  readonly code: string;
  constructor(code: string) {
    super(messages[code] ?? 'İşlem tamamlanamadı. Lütfen yeniden deneyin.');
    this.code = code;
  }
}
export type ImageResponse = { blob: Blob; width: number; height: number; adaptive?: AdaptiveMetadata };
export type Fetcher = typeof fetch;

function wait(milliseconds: number, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal.aborted) {
      reject(signal.reason);
      return;
    }
    const abort = () => {
      clearTimeout(timer);
      reject(signal.reason);
    };
    const timer = setTimeout(() => {
      signal.removeEventListener('abort', abort);
      resolve();
    }, milliseconds);
    signal.addEventListener('abort', abort, { once: true });
  });
}

export async function requestImage(
  endpoint: 'prepare' | 'enhance' | 'enhance/adaptive' | 'classify/bhd/gradcam',
  image: Blob,
  strength: number,
  signal: AbortSignal,
  fetcher: Fetcher = fetch,
  expected?: ClassificationResult,
): Promise<ImageResponse> {
  if (image.size === 0) throw new ApiError('empty_upload');
  if (image.size > MAX_UPLOAD_BYTES) throw new ApiError('upload_limit');
  if (!['image/png', 'image/jpeg'].includes(image.type)) throw new ApiError('media_type');
  if (endpoint !== 'enhance/adaptive' && (!Number.isFinite(strength) || strength < 0 || strength > 1)) throw new ApiError('wb_strength');
  const query = endpoint === 'enhance' ? `?wb_strength=${strength}` : '';
  const controller = new AbortController();
  const forwardAbort = () => controller.abort(signal.reason);
  if (signal.aborted) forwardAbort();
  signal.addEventListener('abort', forwardAbort, { once: true });
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, endpoint === 'classify/bhd/gradcam' ? 105_000 : 70_000);
  try {
    let response: Response | undefined;
    for (let attempt = 0; attempt < 3; attempt += 1) {
      response = await fetcher(`/api/${endpoint}${query}`, {
        method: 'POST',
        body: image,
        headers: { 'Content-Type': image.type },
        signal: controller.signal,
        cache: 'no-store',
        credentials: 'same-origin',
      });
      // Cancellation cleanup can briefly retain the single backend slot.
      if (response.status !== 429 || attempt === 2) break;
      await response.body?.cancel();
      await wait(1000, controller.signal);
    }
    if (!response?.ok) {
      const body = await response?.json().catch(() => null);
      throw new ApiError(
        typeof body?.error?.code === 'string' ? body.error.code : 'invalid_response',
      );
    }
    const width = Number(response.headers.get('X-Image-Width'));
    const height = Number(response.headers.get('X-Image-Height'));
    if (
      !Number.isInteger(width) ||
      !Number.isInteger(height) ||
      width < 1 ||
      height < 1 ||
      width * height > MAX_PIXELS ||
      !response.headers.get('Content-Type')?.startsWith('image/png')
    )
      throw new ApiError('invalid_response');
    if (endpoint === 'classify/bhd/gradcam' && (
      expected?.model_id !== 'efficientnet_b3_bhd_raw_seed42_epoch6' ||
      response.headers.get('X-Model-ID') !== expected.model_id ||
      response.headers.get('X-Target-Class') !== expected.label ||
      Math.max(width, height) > 768
    )) throw new ApiError('invalid_response');
    let adaptive: AdaptiveMetadata | undefined;
    if (endpoint === 'enhance/adaptive') {
      const method = response.headers.get('X-Enhancement-Method');
      const rawDelta = response.headers.get('X-Predicted-SSIM-Delta');
      const predictedDelta = Number(rawDelta);
      if (
        (method !== 'A05' && method !== 'M2C') ||
        !rawDelta?.trim() ||
        !Number.isFinite(predictedDelta) ||
        method !== (predictedDelta > 0 ? 'M2C' : 'A05')
      ) throw new ApiError('invalid_response');
      adaptive = { method, predictedDelta };
    }
    const blob = await response.blob();
    if (!blob.size || blob.size > MAX_UPLOAD_BYTES) throw new ApiError('invalid_response');
    return adaptive ? { blob, width, height, adaptive } : { blob, width, height };
  } catch (error) {
    if (timedOut) throw new ApiError(endpoint === 'classify/bhd/gradcam' ? 'classification_timeout' : 'timeout');
    if (signal.aborted || error instanceof ApiError) throw error;
    throw new ApiError('network');
  } finally {
    clearTimeout(timer);
    signal.removeEventListener('abort', forwardAbort);
  }
}

export async function requestClassification(
  image: Blob,
  signal: AbortSignal,
  fetcher: Fetcher = fetch,
  mode: ClassificationMode = 'binary',
): Promise<ClassificationResult> {
  if (!image.size) throw new ApiError('empty_upload');
  if (image.size > MAX_UPLOAD_BYTES) throw new ApiError('upload_limit');
  if (!['image/png', 'image/jpeg'].includes(image.type)) throw new ApiError('media_type');
  const controller = new AbortController();
  const forwardAbort = () => controller.abort(signal.reason);
  if (signal.aborted) forwardAbort();
  signal.addEventListener('abort', forwardAbort, { once: true });
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; controller.abort(); }, 105_000);
  try {
    let response: Response | undefined;
    for (let attempt = 0; attempt < 3; attempt += 1) {
      controller.signal.throwIfAborted();
      response = await fetcher(mode === 'bhd' ? '/api/classify/bhd' : '/api/classify', {
        method: 'POST', body: image, headers: { 'Content-Type': image.type },
        signal: controller.signal, cache: 'no-store', credentials: 'same-origin',
      });
      if (response.status !== 429 || attempt === 2) break;
      await response.body?.cancel();
      await wait(1000, controller.signal);
    }
    if (!response?.ok) {
      const body = await response?.json().catch(() => null);
      throw new ApiError(typeof body?.error?.code === 'string' ? body.error.code : 'invalid_response');
    }
    if (!response.headers.get('Content-Type')?.startsWith('application/json'))
      throw new ApiError('invalid_response');
    const body = await response.json().catch(() => null);
    if (mode === 'bhd') {
      const scores = [body?.score_bleached, body?.score_dead, body?.score_healthy];
      const labels = ['bleached', 'dead', 'healthy'];
      if (body?.model_id !== 'efficientnet_b3_bhd_raw_seed42_epoch6' ||
        !scores.every(v => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 1) ||
        Math.abs(scores.reduce((sum, v) => sum + v, 0) - 1) > 1e-6 ||
        !labels.includes(body?.label) || scores[labels.indexOf(body.label)] !== Math.max(...scores))
        throw new ApiError('invalid_response');
      return { model_id: body.model_id, label: body.label, score_bleached: scores[0], score_dead: scores[1], score_healthy: scores[2] };
    }
    const a = body?.score_bleached;
    const b = body?.score_healthy;
    if (
      body?.model_id !== 'efficientnet_b3_mixed_seed42_epoch8' ||
      typeof a !== 'number' || typeof b !== 'number' ||
      !Number.isFinite(a) || !Number.isFinite(b) ||
      a < 0 || a > 1 || b < 0 || b > 1 || Math.abs(a + b - 1) > 1e-6 ||
      (body.label !== 'bleached' && body.label !== 'healthy') ||
      (body.label === 'bleached' ? a < b : b < a)
    ) throw new ApiError('invalid_response');
    return { model_id: body.model_id, label: body.label, score_bleached: a, score_healthy: b };
  } catch (error) {
    if (timedOut) throw new ApiError('classification_timeout');
    if (signal.aborted || error instanceof ApiError) throw error;
    throw new ApiError('network');
  } finally {
    clearTimeout(timer);
    signal.removeEventListener('abort', forwardAbort);
  }
}
