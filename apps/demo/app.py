"""Local research demo for underwater image enhancement."""

import gradio as gr
import numpy as np

from coral_reef.preprocessing.pipeline import (
    PreprocessingConfig,
    preprocess_underwater,
    validate_rgb_image,
)


def enhance(image: np.ndarray, wb_strength: float) -> np.ndarray:
    """Enhance an uploaded RGB image using the existing pipeline."""
    if image is None:
        raise gr.Error("Lütfen önce bir görüntü yükleyin.")

    try:
        validate_rgb_image(image)
    except (TypeError, ValueError) as exc:
        raise gr.Error(
            "Geçersiz görüntü: Boş olmayan, üç kanallı RGB uint8 biçiminde "
            "bir NumPy dizisi bekleniyor."
        ) from exc

    if image.shape[0] * image.shape[1] > 12_000_000:
        raise gr.Error("Görüntü en fazla 12 megapiksel olabilir.")

    try:
        config = PreprocessingConfig(wb_strength=wb_strength)
    except (TypeError, ValueError) as exc:
        raise gr.Error(
            "Geçersiz ön işleme parametresi: Beyaz dengesi gücü "
            "0 ile 1 arasında sonlu bir sayı olmalıdır."
        ) from exc

    return preprocess_underwater(image, config)


with gr.Blocks(title="AquaEnhance") as demo:
    gr.Markdown(
        """
        # AquaEnhance
        ### Underwater Image Enhancement Lab

        Bilateral Filter → White Balance → Gamma Correction → CLAHE

        Sualtı görüntülerini iyileştirin ve sonuçları karşılaştırın.
        """
    )

    with gr.Row():
        original = gr.Image(
            label="Orijinal Görüntü",
            type="numpy",
            image_mode="RGB",
            sources=["upload"],
        )
        enhanced = gr.Image(
            label="İyileştirilmiş Görüntü",
            format="png",
        )

    wb = gr.Slider(
        minimum=0.0,
        maximum=1.0,
        value=0.5,
        step=0.05,
        label="White Balance Strength",
    )

    run = gr.Button(
        "Görüntüyü İyileştir",
        variant="primary",
    )

    run.click(
        fn=enhance,
        inputs=[original, wb],
        outputs=enhanced,
    )

    gr.Markdown(
        "Araştırma prototipi • Sonuçlar deneysel olarak "
        "değerlendirilmelidir."
    )


if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        inbrowser=True,
        theme="soft",
    )
