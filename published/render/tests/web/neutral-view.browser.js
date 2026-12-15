/* Read-only browser regression: run with neutral mode enabled in each view. */
(() => {
  const dialog = document.querySelector('.viewer-dialog');
  const comparison = document.querySelector('.comparison-frame');
  const frames = dialog
    ? [dialog]
    : comparison
      ? [comparison]
      : [...document.querySelectorAll('.photo-stage')];
  const mode = dialog ? 'enlarged' : comparison ? 'slider' : 'side';
  if (!frames.length) throw new Error('Load and process an image first.');
  const results = frames.map((frame) => {
    const background = getComputedStyle(frame).backgroundColor;
    if (background !== 'rgb(128, 128, 128)') throw new Error('Neutral surround is not enabled.');
    const outer = frame.getBoundingClientRect();
    const images = [...frame.querySelectorAll('img')];
    if (!images.length) throw new Error('Missing comparison photograph.');
    const bounds = images.map((image) => {
      const rect = image.getBoundingClientRect();
      const style = getComputedStyle(image);
      const gutters = [rect.left - outer.left, outer.right - rect.right,
        rect.top - outer.top, outer.bottom - rect.bottom];
      if (gutters.some((value) => value < 8)) throw new Error('Neutral background is hidden behind the image.');
      if (style.opacity !== '1' || style.objectFit !== 'contain' || style.filter !== 'none') {
        throw new Error('Photograph presentation changed its opacity, crop or color.');
      }
      if (!image.naturalWidth || !image.naturalHeight) throw new Error('Image not decoded.');
      return { x: rect.x, y: rect.y, width: rect.width, height: rect.height,
        natural: [image.naturalWidth, image.naturalHeight], gutters };
    });
    if (mode === 'slider') {
      for (const key of ['x', 'y', 'width', 'height']) {
        if (Math.abs(bounds[0][key] - bounds[1][key]) > 0.1) throw new Error('Comparison images are not registered.');
      }
    }
    return bounds;
  });
  return { mode, results };
})()
