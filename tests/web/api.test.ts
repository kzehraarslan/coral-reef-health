import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ApiError, requestImage } from '../../apps/web/src/api.ts';
import type { Fetcher } from '../../apps/web/src/api.ts';

const image = new Blob(['synthetic image bytes'], { type: 'image/png' });
function png(width = 227, height = 227) {
  return new Response(image, { headers: { 'Content-Type': 'image/png', 'X-Image-Width': `${width}`, 'X-Image-Height': `${height}` } });
}

test('request sends the actual blob and non-default WB; response retains original resolution', async () => {
  const fetcher: Fetcher = async (url, options) => {
    assert.equal(url, '/api/enhance?wb_strength=0.25');
    assert.equal(options?.method, 'POST');
    assert.equal(options?.body, image);
    assert.equal((options?.headers as Record<string, string>)['Content-Type'], 'image/png');
    return png(4000, 3000);
  };
  const result = await requestImage('enhance', image, 0.25, new AbortController().signal, fetcher);
  assert.equal(result.width, 4000);
  assert.equal(result.height, 3000);
  assert.equal(await result.blob.text(), await image.text());
});

test('malformed server metadata is rejected rather than displayed or downloaded', async () => {
  for (const response of [png(0, 12), png(4001, 3000), png(1.5, 2), new Response('wrong', { headers: { 'Content-Type': 'text/html' } })]) {
    await assert.rejects(requestImage('prepare', image, 0.5, new AbortController().signal, async () => response), (error: unknown) => error instanceof ApiError && error.code === 'invalid_response');
  }
});

test('known error codes have safe copy; arbitrary server details never become user text', async () => {
  const fetcher: Fetcher = async () => Response.json({ error: { code: 'internal', message: '/private/path traceback secret' } }, { status: 500 });
  await assert.rejects(requestImage('prepare', image, 0.5, new AbortController().signal, fetcher), (error: unknown) => error instanceof ApiError && !error.message.includes('private') && error.message.includes('yeniden'));
});

test('cancellation reaches fetch and remains cancellation, not a network error', async () => {
  const controller = new AbortController();
  let reached: AbortSignal | null = null;
  const fetcher: Fetcher = async (_url, options) => {
    reached = options?.signal ?? null;
    return new Promise((_resolve, reject) => options?.signal?.addEventListener('abort', () => reject(options.signal?.reason), { once: true }));
  };
  const pending = requestImage('enhance', image, 0.25, controller.signal, fetcher);
  controller.abort(new DOMException('cancelled', 'AbortError'));
  await assert.rejects(pending, { name: 'AbortError' });
  assert.equal((reached as AbortSignal | null)?.aborted, true);
});

test('busy cleanup is retried with a bounded count and no parameter substitution', async () => {
  let calls = 0;
  const fetcher: Fetcher = async url => {
    assert.equal(url, '/api/enhance?wb_strength=0.25');
    calls += 1;
    return calls === 1 ? Response.json({ error: { code: 'busy' } }, { status: 429 }) : png();
  };
  const result = await requestImage('enhance', image, 0.25, new AbortController().signal, fetcher);
  assert.equal(calls, 2);
  assert.equal(result.width, 227);
});

test('unsupported files and non-finite parameters never reach transport', async () => {
  const fetcher: Fetcher = async () => { assert.fail('transport must not run'); };
  await assert.rejects(requestImage('prepare', new Blob(['GIF'], { type: 'image/gif' }), 0.5, new AbortController().signal, fetcher), { code: 'media_type' });
  await assert.rejects(requestImage('enhance', image, NaN, new AbortController().signal, fetcher), { code: 'wb_strength' });
  await assert.rejects(requestImage('prepare', new Blob([], { type: 'image/png' }), 0.5, new AbortController().signal, fetcher), { code: 'empty_upload' });
});

test('persistent busy responses stop after three attempts', async () => {
  let calls = 0;
  const fetcher: Fetcher = async () => {
    calls += 1;
    return Response.json({ error: { code: 'busy' } }, { status: 429 });
  };
  await assert.rejects(requestImage('enhance', image, 0.5, new AbortController().signal, fetcher), { code: 'busy' });
  assert.equal(calls, 3);
});

test('cancellation during busy backoff prevents another transport request', async () => {
  let calls = 0;
  const controller = new AbortController();
  const fetcher: Fetcher = async () => {
    calls += 1;
    setTimeout(() => controller.abort(new DOMException('cancelled', 'AbortError')), 0);
    return Response.json({ error: { code: 'busy' } }, { status: 429 });
  };
  await assert.rejects(requestImage('prepare', image, 0.5, controller.signal, fetcher), { name: 'AbortError' });
  assert.equal(calls, 1);
});

test('adaptive API sends no WB parameter and accepts only verified method metadata', async () => {
  for (const [method, delta] of [['A05', '-0.03'], ['A05', '0'], ['M2C', '0.02']]) {
    const result = await requestImage('enhance/adaptive', image, 0.25, new AbortController().signal, async (url, options) => {
      assert.equal(url, '/api/enhance/adaptive');
      assert.equal(options?.body, image);
      const response = png();
      response.headers.set('X-Enhancement-Method', method);
      response.headers.set('X-Predicted-SSIM-Delta', delta);
      return response;
    });
    assert.deepEqual(result.adaptive, { method, predictedDelta: Number(delta) });
  }
});

test('adaptive response fails closed for missing, invalid or contradictory metadata', async () => {
  for (const [method, delta] of [[null, '0'], ['A05', null], ['A05', ''], ['M2C', 'NaN'], ['M2C', '0'], ['A05', '0.1'], ['unknown', '0'], ['M2C', 'Infinity']]) {
    const response = png();
    if (method !== null) response.headers.set('X-Enhancement-Method', method);
    if (delta !== null) response.headers.set('X-Predicted-SSIM-Delta', delta);
    await assert.rejects(requestImage('enhance/adaptive', image, 0.5, new AbortController().signal, async () => response), { code: 'invalid_response' });
  }
});

test('model unavailable is explicit and does not silently submit a manual request', async () => {
  let calls = 0;
  await assert.rejects(
    requestImage('enhance/adaptive', image, 0.5, new AbortController().signal, async (url) => {
      assert.equal(url, '/api/enhance/adaptive');
      calls += 1;
      return Response.json({ error: { code: 'adaptive_unavailable', message: '/private/model.json' } }, { status: 503 });
    }),
    (error: unknown) => error instanceof ApiError && error.code === 'adaptive_unavailable' && !error.message.includes('/private'),
  );
  assert.equal(calls, 1);
});
