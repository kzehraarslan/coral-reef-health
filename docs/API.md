# Local processing API

Base address: `http://127.0.0.1:8000`. No authentication is provided for public
use. Bind only to loopback. One ASGI process (`--workers 1`) is required for the
documented global admission limit. Do not expose the local configuration to a LAN or tunnel. The separately
configured Render demo has stricter limits and a dedicated host/origin allowlist;
see [RENDER.md](RENDER.md) for release prerequisites.

## Endpoints

- `GET /api/health`: `{"status":"ok"}`. Does not disclose environment details.
- `POST /api/prepare`: validates and normalizes an original image, returning PNG.
- `POST /api/enhance?wb_strength=0.5`: validates and runs the unchanged pipeline,
  returning a full-resolution PNG. WB must be a finite number in `[0,1]`.
- `POST /api/enhance/adaptive`: optional V2 frozen RF selection between A05 and M2C.
  No query parameters; see [adaptive V2](ADAPTIVE_V2.md) for the private model setup.

POST bodies contain the **raw image bytes**, not JSON, a path or multipart data.
Set `Content-Type: image/png` or `image/jpeg`. Decoded content must match that
media type. Other query parameters, repeated WB fields and user paths are rejected.
There is no image storage/result-ID endpoint and no user-provided output path.

Example with an explicitly chosen local image:

```sh
curl --fail-with-body -H 'Content-Type: image/png' --data-binary @example.png 'http://127.0.0.1:8000/api/enhance?wb_strength=0.25' --output result.png
```

The command creates `result.png`; choose a new destination deliberately.

## Successful response

`200`, `Content-Type: image/png`, `Content-Disposition: attachment;
filename="aquaenhance.png"`. Headers `X-Image-Width`, `X-Image-Height` contain actual
oriented pixel dimensions. V1 enhancement also returns `X-WB-Strength`.
V2 instead returns `X-Enhancement-Method` (A05 or M2C) and
`X-Predicted-SSIM-Delta` (predicted SSIM(M2C) minus SSIM(A05), not a measured
image quality score or probability).
`X-Request-ID` is server generated; `Cache-Control: no-store` applies to image
responses. Metadata is not copied to output PNGs. Export dimensions equal the
normalized original; no display resampling enters processing.

Decode contract: positive dimensions, at most 12,000,000 pixels, static PNG8 or
JPEG converted to RGB uint8. Grayscale/palette images are converted; alpha is
composited on white. EXIF orientation is respected; ICC calibration is not
implemented. Animated PNG and 16-bit PNG are intentionally rejected.

## Bounds and lifecycle

- Maximum upload: 40 MiB, checked both against declared length and streamed bytes.
- Upload deadline: 30 seconds.
- Active uploads/processing: one; extra requests receive `429` and `Retry-After: 1`.
- Image processing deadline: 30 seconds, including a spawned worker's initialization.
- Local classification deadline: 60 seconds, including framework startup and
  checkpoint verification/loading. The browser allows 105 seconds including upload and retries.
- Worker decodes and processes in an isolated process; timeout or disconnect
  terminates it. The API does not rely on cancelling a CPU-bound thread.
- Each admitted request has a private, randomly named OS temporary directory.
  Only fixed internal filenames are used. Normal success/error/cancellation
  cleans the directory; hard crashes are not guaranteed to clean OS temporary files.
- No uploaded content or original filenames are logged. Unexpected failures log
  a generated request identifier/exception type, not client-visible tracebacks.
- No output is reused across requests or written to shared result directories.
- Host and Origin checks permit the documented loopback development origins only.
  There is no permissive CORS configuration.

Bounds limit exposure but are not an OS-level memory quota or permission to
publish this service. Use a single worker and the documented uvicorn connection
limit for local validation.

## Errors

Errors use `{"error":{"code":"…","message":"…","request_id":"…"}}` with safe
Turkish messages. Typical statuses:

- `400`: unsupported parameters, malformed length, cancelled request.
- `403`: disallowed origin.
- `408`: upload timeout.
- `413`: upload bytes or decoded pixels exceed the limit.
- `415`: unsupported media type.
- `422`: corrupt/mismatched image, unsupported bit depth/animation, invalid WB.
- `429`: admission slot busy.
- `500`: unexpected processing failure, without implementation details.
- `503`: adaptive model missing, unreadable or fails integrity validation; no V1 fallback.
- `504`: image processing deadline (`processing_timeout`) or classifier
  startup/inference deadline (`classification_timeout`).

Intentional browser cancellation invalidates the request and is not presented
as a processing failure. A late response must be ignored by the client. The
frontend retries a busy slot at most twice to allow cancelled-worker cleanup.

## Local-only classifier (WP7)

`POST /api/classify` uses the same raw PNG/JPEG request contract, decoding,
admission limit, isolated worker, cancellation, deadlines and temporary-file
cleanup as enhancement. It accepts no query parameters. Install the optional
classifier dependencies and set `AQUAENHANCE_CLASSIFIER_MODEL_PATH` to the
verified private checkpoint before starting the service on loopback. Without
the model or dependencies, or with an invalid checkpoint, it returns
`503 classifier_unavailable`; it is explicitly disabled for Render.
Successful JSON responses contain `model_id`, `label` (bleached or healthy),
`score_bleached` and `score_healthy`; no image or path is returned.
The scores are not calibrated probabilities. The application sends the
normalized original RGB image, never the enhancement output. The API does
not independently know the provenance of arbitrary submitted pixels.
See [CLASSIFIER_V1.md](CLASSIFIER_V1.md) for scope and local setup.

## Local BHD three-class mode

`POST /api/classify/bhd` is an additional local-only endpoint using the same
request and safety contract. It loads only the frozen byte-verified checkpoint
from `AQUAENHANCE_BHD_MODEL_PATH`. JSON has `model_id`
(`efficientnet_b3_bhd_raw_seed42_epoch6`), `label` (`bleached`, `dead`,
`healthy`) and `score_bleached`, `score_dead`, `score_healthy`. No fallback
to the binary model occurs. Both classifier endpoints are disabled on Render.
See [recovery results](BHD_THREE_CLASS_RECOVERY.md) for evaluation limits.
