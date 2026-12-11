# Safari / WebKit maintainer validation

Native Safari automation was attempted twice during TASK 12; both app-selection
calls timed out. No Safari setting or security permission was changed. The
Chromium in-app browser results do not establish WebKit compatibility.

With the locally built application running on `http://127.0.0.1:8000`:

1. Open a new Safari tab, use 100% page zoom, and record the Safari/macOS versions.
2. Upload the approved 227×227 example or a non-sensitive square photo.
3. Process at WB 0.5. Record the CSS viewport, DPR and visual viewport scale.
4. In Web Inspector's console, run the read-only diagnostic below. Do not enable
   Apple Events JavaScript automation or weaken browser protections.
5. Confirm both `rendered` image bounds are approximately 420–520 CSS pixels
   when the laptop viewport permits. Natural dimensions must remain unchanged.
   DPR converts CSS pixels to screenshot/device pixels; it is not source resolution.
6. Verify opacity 1, no filter/cropping, adjacent labels/dimensions, keyboard focus,
   Escape dismissal, rapid WB+Enter, reset, replace, native drag/drop and a genuine
   PNG download. Check exported dimensions/pixels separately from display size.
7. Capture empty and processed states with the diagnostic metadata. Repeat at a
   mobile-width viewport. Report any discrepancy with source/natural/rendered
   dimensions and the ancestor constraints instead of estimating from screenshots.

```js
({
  userAgent: navigator.userAgent,
  viewport: [innerWidth, innerHeight],
  dpr: devicePixelRatio,
  visualScale: visualViewport?.scale,
  scrollWidth: document.documentElement.scrollWidth,
  images: [...document.querySelectorAll('.photo-stage img')].map(image => {
    const box = image.getBoundingClientRect();
    const style = getComputedStyle(image);
    const ancestors = [];
    for (let parent = image.parentElement; parent && ancestors.length < 4; parent = parent.parentElement) {
      const rect = parent.getBoundingClientRect();
      const computed = getComputedStyle(parent);
      ancestors.push({
        className: parent.className,
        bounds: [rect.width, rect.height],
        display: computed.display,
        width: computed.width,
        height: computed.height,
        minWidth: computed.minWidth,
        maxWidth: computed.maxWidth,
        grid: computed.gridTemplateColumns,
        flex: computed.flex,
      });
    }
    return {
      natural: [image.naturalWidth, image.naturalHeight],
      rendered: [box.width, box.height],
      computed: { width: style.width, height: style.height, objectFit: style.objectFit,
        opacity: style.opacity, filter: style.filter },
      ancestors,
    };
  }),
})
```
