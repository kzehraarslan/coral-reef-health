import assert from 'node:assert/strict';
import { test } from 'node:test';
import { requestClassification } from '../../apps/web/src/api.ts';
import { initialState, workspaceReducer } from '../../apps/web/src/state.ts';
import type { ClassificationResult, ImageAsset } from '../../apps/web/src/state.ts';

const blob = new Blob(['example'], { type: 'image/png' });
const source: ImageAsset = { blob, url: 'blob:original', width: 227, height: 227, name: 'image.png' };
const result: ClassificationResult = { model_id: 'efficientnet_b3_mixed_seed42_epoch8', label: 'bleached', score_bleached: 0.7, score_healthy: 0.3 };
test('classification sends the original blob and accepts the frozen model result', async () => {
  const actual = await requestClassification(blob, new AbortController().signal, async (url, options) => {
    assert.equal(url, '/api/classify');
    assert.equal(options?.body, blob);
    return Response.json(result);
  });
  assert.deepEqual(actual, result);
});
test('malformed, contradictory or unknown classifier results fail closed', async () => {
  for (const body of [{ ...result, label: 'healthy' }, { ...result, score_bleached: 2 }, { ...result, score_healthy: 0.1 }, { ...result, model_id: 'other' }, null]) {
    await assert.rejects(requestClassification(blob, new AbortController().signal, async () => Response.json(body)), { code: 'invalid_response' });
  }
});
test('unavailable model is explicit', async () => {
  await assert.rejects(requestClassification(blob, new AbortController().signal, async () => Response.json({ error: { code: 'classifier_unavailable' } }, { status: 503 })), { code: 'classifier_unavailable' });
});
test('classification preserves enhanced output and invalidates old results on replacement', () => {
  let s = workspaceReducer(initialState, { type: 'upload', id: 1 });
  s = workspaceReducer(s, { type: 'loaded', id: 1, source });
  s = workspaceReducer(s, { type: 'process', id: 2 });
  s = workspaceReducer(s, { type: 'processed', id: 2, result: source });
  s = workspaceReducer(s, { type: 'classify', id: 3 });
  assert.equal(s.result, source);
  assert.equal(workspaceReducer(s, { type: 'process', id: 4 }), s);
  s = workspaceReducer(s, { type: 'classified', id: 3, result });
  assert.equal(s.classification.phase, 'done');
  s = workspaceReducer(s, { type: 'mode', id: 4, value: 'adaptive' });
  assert.equal(s.classification.phase, 'done');
  s = workspaceReducer(s, { type: 'upload', id: 5 });
  assert.equal(s.classification.phase, 'idle');
  assert.equal(workspaceReducer(s, { type: 'classified', id: 3, result }), s);
});
test('changing settings cancels outstanding analysis without allowing stale response', () => {
  let s = workspaceReducer(initialState, { type: 'upload', id: 1 });
  s = workspaceReducer(s, { type: 'loaded', id: 1, source });
  s = workspaceReducer(s, { type: 'classify', id: 2 });
  s = workspaceReducer(s, { type: 'parameter', id: 3, value: 0.2 });
  assert.equal(s.classification.phase, 'idle');
  assert.equal(workspaceReducer(s, { type: 'classified', id: 2, result }), s);
});

test('BHD mode uses a separate endpoint, preserves the dead score and rejects wrong model', async () => {
  const bhd = { model_id: 'efficientnet_b3_bhd_raw_seed42_epoch6', label: 'dead', score_bleached: 0.1, score_dead: 0.8, score_healthy: 0.1 };
  const actual = await requestClassification(blob, new AbortController().signal, async (url, options) => {
    assert.equal(url, '/api/classify/bhd');
    assert.equal(options?.body, blob);
    return Response.json(bhd);
  }, 'bhd');
  assert.deepEqual(actual, bhd);
  for (const body of [result, {...bhd, label: 'healthy'}, {...bhd, score_dead: null}, {...bhd, score_dead: 0.5}, {...bhd, score_dead: 2}]) {
    await assert.rejects(requestClassification(blob, new AbortController().signal, async () => Response.json(body), 'bhd'), {code: 'invalid_response'});
  }
});

test('classification mode switch clears old results without clearing enhanced image', () => {
  let s = workspaceReducer(initialState, { type: 'upload', id: 1 });
  s = workspaceReducer(s, { type: 'loaded', id: 1, source });
  s = workspaceReducer(s, { type: 'process', id: 2 });
  s = workspaceReducer(s, { type: 'processed', id: 2, result: source });
  s = workspaceReducer(s, { type: 'classify', id: 3 });
  assert.equal(workspaceReducer(s, { type: 'classificationMode', id: 4, value: 'binary' }), s);
  s = workspaceReducer(s, { type: 'classified', id: 3, result });
  s = workspaceReducer(s, { type: 'classificationMode', id: 4, value: 'binary' });
  assert.equal(s.classification.phase, 'idle');
  assert.equal(s.classificationMode, 'binary');
  assert.equal(s.result, source);
  assert.equal(workspaceReducer(s, { type: 'classified', id: 3, result }), s);
});

test('classification timeout gives a model-specific retry message', async () => {
  for (const mode of ['binary', 'bhd'] as const) {
    await assert.rejects(requestClassification(blob, new AbortController().signal, async () =>
      Response.json({ error: { code: 'classification_timeout' } }, { status: 504 }), mode),
    { code: 'classification_timeout', message: 'Model yükleme veya analiz zaman aşımına uğradı. Biraz sonra yeniden deneyin.' });
  }
});

test('score labels avoid absolute certainty at the display extremes', async () => {
  const { formatModelScore } = await import('../../apps/web/src/display.ts');
  assert.equal(formatModelScore(0), '≤%0,01');
  assert.equal(formatModelScore(1), '≥%99,99');
  assert.equal(formatModelScore(0.000001), '≤%0,01');
  assert.equal(formatModelScore(0.999999), '≥%99,99');
  assert.equal(formatModelScore(0.676), '%67,6');
});

const bhdResult: ClassificationResult = {
  model_id: 'efficientnet_b3_bhd_raw_seed42_epoch6', label: 'dead',
  score_bleached: 0.1, score_dead: 0.8, score_healthy: 0.1,
};

test('Grad-CAM sends the original and requires matching class and model metadata', async () => {
  const { requestImage } = await import('../../apps/web/src/api.ts');
  const headers = {
    'Content-Type': 'image/png', 'X-Image-Width': '227', 'X-Image-Height': '227',
    'X-Target-Class': 'dead', 'X-Model-ID': bhdResult.model_id,
  };
  const response = await requestImage('classify/bhd/gradcam', blob, 0.5, new AbortController().signal, async (url, options) => {
    assert.equal(url, '/api/classify/bhd/gradcam');
    assert.equal(options?.body, blob);
    return new Response(blob, { headers });
  }, bhdResult);
  assert.equal(response.width, 227);
  for (const invalid of [
    { ...headers, 'X-Target-Class': 'healthy' },
    { ...headers, 'X-Model-ID': 'other' },
    { ...headers, 'X-Image-Width': '769' },
  ]) {
    await assert.rejects(requestImage('classify/bhd/gradcam', blob, 0.5, new AbortController().signal,
      async () => new Response(blob, { headers: invalid }), bhdResult), { code: 'invalid_response' });
  }
});

test('Grad-CAM preserves results, blocks concurrent work and rejects stale overlays', () => {
  let s = workspaceReducer(initialState, { type: 'upload', id: 1 });
  s = workspaceReducer(s, { type: 'loaded', id: 1, source });
  s = workspaceReducer(s, { type: 'process', id: 2 });
  s = workspaceReducer(s, { type: 'processed', id: 2, result: source });
  s = workspaceReducer(s, { type: 'classify', id: 3 });
  s = workspaceReducer(s, { type: 'classified', id: 3, result: bhdResult });
  const classified = s.classification;
  s = workspaceReducer(s, { type: 'explain', id: 4 });
  assert.equal(s.explanation.phase, 'running');
  assert.equal(workspaceReducer(s, { type: 'process', id: 5 }), s);
  s = workspaceReducer(s, { type: 'explained', id: 4, image: source });
  assert.equal(s.classification, classified);
  assert.equal(s.result, source);
  assert.equal(s.explanation.phase, 'done');
  s = workspaceReducer(s, { type: 'classificationMode', id: 5, value: 'binary' });
  assert.equal(s.explanation.phase, 'idle');
  assert.equal(workspaceReducer(s, { type: 'explained', id: 4, image: source }), s);
  const replaced = workspaceReducer(s, { type: 'upload', id: 6 });
  assert.equal(replaced.explanation.phase, 'idle');
});
