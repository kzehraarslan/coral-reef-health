import { useEffect, useReducer, useRef } from 'react';
import { ApiError, requestClassification, requestImage } from './api.ts';
import type { Action, ClassificationMode, EnhancementMode, ImageAsset } from './state.ts';
import { initialState, workspaceReducer } from './state.ts';

export function useWorkspace() {
  const [state, dispatch] = useReducer(workspaceReducer, initialState);
  const latest = useRef(initialState);
  const sequence = useRef(0);
  const pending = useRef<AbortController | null>(null);

  // Synchronous event state prevents an input+Enter in the same browser turn
  // from submitting the previous render's strength.
  function send(action: Action) {
    latest.current = workspaceReducer(latest.current, action);
    dispatch(action);
  }
  function invalidate() {
    pending.current?.abort();
    pending.current = null;
    sequence.current += 1;
    return sequence.current;
  }
  useEffect(
    () => () => {
      pending.current?.abort();
    },
    [],
  );
  const sourceUrl = state.source?.url;
  const resultUrl = state.result?.url;
  useEffect(
    () => () => {
      if (sourceUrl) URL.revokeObjectURL(sourceUrl);
    },
    [sourceUrl],
  );
  useEffect(
    () => () => {
      if (resultUrl) URL.revokeObjectURL(resultUrl);
    },
    [resultUrl],
  );

  const explanationUrl = state.explanation.phase === 'done' ? state.explanation.image.url : undefined;
  useEffect(() => () => {
    if (explanationUrl) URL.revokeObjectURL(explanationUrl);
  }, [explanationUrl]);

  async function beginUpload(getFile: (signal: AbortSignal) => Promise<File>) {
    const id = invalidate();
    const controller = new AbortController();
    pending.current = controller;
    send({ type: 'upload', id });
    try {
      const file = await getFile(controller.signal);
      if (id !== sequence.current || controller.signal.aborted) return;
      const response = await requestImage(
        'prepare',
        file,
        latest.current.strength,
        controller.signal,
      );
      if (id !== sequence.current || controller.signal.aborted) return;
      const source: ImageAsset = {
        ...response,
        name: file.name,
        url: URL.createObjectURL(response.blob),
      };
      send({ type: 'loaded', id, source });
    } catch (error) {
      if (id !== sequence.current || controller.signal.aborted) return;
      send({
        type: 'failed',
        id,
        message:
          error instanceof ApiError ? error.message : new ApiError('invalid_response').message,
      });
    } finally {
      if (id === sequence.current) pending.current = null;
    }
  }

  function upload(file: File) {
    return beginUpload(async () => file);
  }
  function uploadSample(file: 'reef-150.png' | 'reef-642.png' | 'reef-450.png') {
    return beginUpload(async (signal) => {
      const response = await fetch(`/assets/${file}`, { signal, cache: 'force-cache' });
      if (!response.ok) throw new ApiError('invalid_response');
      return new File([await response.blob()], file, { type: 'image/png' });
    });
  }

  async function process() {
    const current = latest.current;
    if (!current.source || current.phase === 'processing' || current.classification.phase === 'running' || current.explanation.phase === 'running') return;
    const id = invalidate();
    const controller = new AbortController();
    pending.current = controller;
    send({ type: 'process', id });
    try {
      const response = await requestImage(
        current.enhancementMode === 'adaptive' ? 'enhance/adaptive' : 'enhance',
        current.source.blob,
        current.strength,
        controller.signal,
      );
      if (id !== sequence.current || controller.signal.aborted) return;
      if (response.width !== current.source.width || response.height !== current.source.height)
        throw new ApiError('invalid_response');
      const result: ImageAsset = {
        ...response,
        name: 'aquaenhance.png',
        url: URL.createObjectURL(response.blob),
      };
      send({ type: 'processed', id, result });
    } catch (error) {
      if (id !== sequence.current || controller.signal.aborted) return;
      send({
        type: 'failed',
        id,
        message:
          error instanceof ApiError ? error.message : new ApiError('invalid_response').message,
      });
    } finally {
      if (id === sequence.current) pending.current = null;
    }
  }
  async function classify() {
    const current = latest.current;
    if (!current.source || current.phase === 'processing' || current.classification.phase === 'running' || current.explanation.phase === 'running') return;
    const id = invalidate();
    const controller = new AbortController();
    pending.current = controller;
    send({ type: 'classify', id });
    try {
      const result = await requestClassification(current.source.blob, controller.signal, fetch, current.classificationMode);
      if (id !== sequence.current || controller.signal.aborted) return;
      send({ type: 'classified', id, result });
    } catch (error) {
      if (id !== sequence.current || controller.signal.aborted) return;
      send({ type: 'classificationFailed', id, message: error instanceof ApiError ? error.message : new ApiError('invalid_response').message });
    } finally {
      if (id === sequence.current) pending.current = null;
    }
  }
  async function explain() {
    const current = latest.current;
    if (!current.source || current.phase === 'processing' || current.classification.phase !== 'done' || current.classificationMode !== 'bhd' || current.explanation.phase === 'running') return;
    const id = invalidate();
    const controller = new AbortController();
    pending.current = controller;
    send({ type: 'explain', id });
    try {
      const response = await requestImage('classify/bhd/gradcam', current.source.blob, current.strength, controller.signal, fetch, current.classification.result);
      if (id !== sequence.current || controller.signal.aborted) return;
      const scale = Math.min(1, 768 / Math.max(current.source.width, current.source.height));
      if (response.width !== Math.max(1, Math.round(current.source.width * scale)) ||
          response.height !== Math.max(1, Math.round(current.source.height * scale)))
        throw new ApiError('invalid_response');
      send({ type: 'explained', id, image: { ...response, name: 'gradcam.png', url: URL.createObjectURL(response.blob) } });
    } catch (error) {
      if (id !== sequence.current || controller.signal.aborted) return;
      send({ type: 'explanationFailed', id, message: error instanceof ApiError ? error.message : new ApiError('invalid_response').message });
    } finally {
      if (id === sequence.current) pending.current = null;
    }
  }
  function hideExplanation() {
    if (latest.current.phase === 'processing' || latest.current.classification.phase === 'running') return;
    send({ type: 'hideExplanation', id: invalidate() });
  }
  function setClassificationMode(value: ClassificationMode) {
    const current = latest.current;
    if (current.phase === 'processing' || current.phase === 'uploading' || current.classification.phase === 'running' || current.explanation.phase === 'running' || current.classificationMode === value) return;
    send({ type: 'classificationMode', id: invalidate(), value });
  }
  function setEnhancementMode(value: EnhancementMode) {
    if (value === latest.current.enhancementMode) return;
    send({ type: 'mode', id: invalidate(), value });
  }
  function setStrength(value: number) {
    if (latest.current.enhancementMode !== 'manual') return;
    if (!Number.isFinite(value) || value < 0 || value > 1 || value === latest.current.strength)
      return;
    send({ type: 'parameter', id: invalidate(), value });
  }
  function reset() {
    send({ type: 'reset', id: invalidate() });
  }
  function clear() {
    send({ type: 'clear', id: invalidate() });
  }
  return { state, upload, uploadSample, process, classify, explain, hideExplanation, setClassificationMode, setStrength, setEnhancementMode, reset, clear };
}
