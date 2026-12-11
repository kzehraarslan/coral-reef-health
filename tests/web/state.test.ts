import assert from 'node:assert/strict';
import { test } from 'node:test';
import { initialState, statusMessage, workspaceReducer as reduce } from '../../apps/web/src/state.ts';
import type { ImageAsset, WorkspaceState } from '../../apps/web/src/state.ts';

const asset: ImageAsset = { blob: new Blob(['pixels'], { type: 'image/png' }), url: 'blob:source', width: 227, height: 227, name: 'coral.png' };
function ready(): WorkspaceState {
  return reduce(reduce(initialState, { type: 'upload', id: 1 }), { type: 'loaded', id: 1, source: asset });
}
function done(): WorkspaceState {
  return reduce(reduce(ready(), { type: 'process', id: 2 }), { type: 'processed', id: 2, result: { ...asset, url: 'blob:result' } });
}

test('valid preparation and processing retain actual metadata and enable only the current result', () => {
  const state = done();
  assert.equal(state.phase, 'done');
  assert.equal(state.source, asset);
  assert.equal(state.result?.width, 227);
  assert.match(statusMessage(state), /PNG hazır/);
});

test('WB 0.25 invalidates output and download without replacing source pixels', () => {
  const state = reduce(done(), { type: 'parameter', id: 3, value: 0.25 });
  assert.equal(state.strength, 0.25);
  assert.equal(state.source, asset);
  assert.equal(state.result, null);
  assert.equal(state.phase, 'changed');
});

test('late success and late error cannot overwrite newer processing or unlock it', () => {
  let state = reduce(ready(), { type: 'process', id: 2 });
  state = reduce(state, { type: 'parameter', id: 3, value: 0.25 });
  state = reduce(state, { type: 'process', id: 4 });
  assert.equal(reduce(state, { type: 'processed', id: 2, result: asset }), state);
  assert.equal(reduce(state, { type: 'failed', id: 2, message: 'old failure' }), state);
  assert.equal(state.phase, 'processing');
});

test('replacement ignores the previous upload and previous result', () => {
  const state = reduce(done(), { type: 'upload', id: 3 });
  assert.equal(state.source, null);
  assert.equal(state.result, null);
  assert.equal(reduce(state, { type: 'loaded', id: 1, source: asset }), state);
  assert.equal(reduce(state, { type: 'processed', id: 2, result: asset }), state);
  assert.equal(state.phase, 'uploading');
});

test('reset during work restores 0.5 and prevents cancelled result resurrection', () => {
  const changed = reduce(ready(), { type: 'parameter', id: 2, value: 0.25 });
  const pending = reduce(changed, { type: 'process', id: 3 });
  const reset = reduce(pending, { type: 'reset', id: 4 });
  assert.equal(reset.strength, 0.5);
  assert.equal(reset.phase, 'ready');
  assert.equal(reset.source, asset);
  assert.equal(reset.result, null);
  assert.equal(reduce(reset, { type: 'processed', id: 3, result: asset }), reset);
});

test('clear leaves no downloadable output and ignores outstanding work', () => {
  const state = reduce(done(), { type: 'clear', id: 3 });
  assert.equal(state.source, null);
  assert.equal(state.result, null);
  assert.equal(state.phase, 'empty');
  assert.equal(reduce(state, { type: 'failed', id: 2, message: 'cancelled' }), state);
});

test('invalid numeric state transitions are rejected; errors permit a genuine retry', () => {
  const state = ready();
  for (const value of [NaN, Infinity, -Infinity, -0.1, 1.1]) {
    assert.equal(reduce(state, { type: 'parameter', id: 2, value }), state);
  }
  const failed = reduce(reduce(state, { type: 'process', id: 2 }), { type: 'failed', id: 2, message: 'safe message' });
  assert.equal(failed.source, asset);
  assert.equal(failed.result, null);
  assert.equal(statusMessage(failed), 'safe message');
  assert.equal(reduce(failed, { type: 'process', id: 3 }).phase, 'processing');
});
