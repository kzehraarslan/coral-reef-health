"""Decode at the HTTP boundary without changing enhancement mathematics."""

import warnings
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from coral_reef.api.contracts import SUPPORTED_FORMATS, ImageRequestError
from coral_reef.preprocessing.pipeline import validate_rgb_image


def decode_image(path: Path, media_type: str, max_pixels: int) -> np.ndarray:
    """Verify format/size before decoding, orient, and normalize to opaque RGB8.

    PNG alpha is composited over white. No ICC color calibration is performed.
    16-bit PNG and animated PNG are deliberately outside the RGB8 upload contract.
    Metadata is not copied into returned/exported images.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path, formats=["PNG", "JPEG"]) as probe:
                if probe.format != SUPPORTED_FORMATS.get(media_type):
                    raise ImageRequestError(
                        "format_mismatch",
                        "Dosya içeriği belirtilen PNG veya JPEG türüyle eşleşmiyor.",
                    )
                if probe.format == "PNG":
                    # Pillow RGB/RGBA modes conceal 16-bit source channels.
                    # IHDR's depth byte is fixed; read it before pixel loading.
                    with path.open("rb") as stream:
                        header = stream.read(29)
                    if header[24:25] == b"\x10":
                        raise ImageRequestError(
                            "bit_depth", "Lütfen 8 bit PNG veya JPEG kullanın."
                        )
                width, height = probe.size
                if width < 1 or height < 1 or width * height > max_pixels:
                    raise ImageRequestError(
                        "pixel_limit",
                        f"Görüntü en fazla {max_pixels / 1_000_000:g} megapiksel olabilir.",
                        413,
                    )
                if getattr(probe, "n_frames", 1) != 1:
                    raise ImageRequestError(
                        "animated_image", "Hareketli PNG desteklenmiyor."
                    )
                if probe.mode in {"I", "I;16", "I;16B", "I;16L", "F"}:
                    raise ImageRequestError(
                        "bit_depth", "Lütfen 8 bit PNG veya JPEG kullanın."
                    )
                probe.verify()
            with Image.open(path, formats=["PNG", "JPEG"]) as opened:
                oriented = ImageOps.exif_transpose(opened)
                if "A" in oriented.getbands() or "transparency" in oriented.info:
                    rgba = oriented.convert("RGBA")
                    background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                    rgb = Image.alpha_composite(background, rgba).convert("RGB")
                else:
                    rgb = oriented.convert("RGB")
                image = np.array(rgb, dtype=np.uint8, copy=True)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ImageRequestError(
            "pixel_limit",
            f"Görüntü en fazla {max_pixels / 1_000_000:g} megapiksel olabilir.",
            413,
        ) from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ImageRequestError(
            "invalid_image",
            "Görüntü okunamadı. Sağlam bir PNG veya JPEG dosyası seçin.",
        ) from exc
    validate_rgb_image(image)
    return image
