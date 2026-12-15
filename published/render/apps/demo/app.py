"""Local AquaEnhance imaging workspace built with Gradio."""

from html import escape
from pathlib import Path
from urllib.parse import quote

import gradio as gr
import numpy as np
from gradio import processing_utils

from coral_reef.preprocessing.pipeline import (
    PreprocessingConfig,
    preprocess_underwater,
    validate_rgb_image,
)
from coral_reef.workspace import (
    DEFAULT_WB_STRENGTH,
    MAX_IMAGE_PIXELS,
    encode_png,
    image_dimensions,
)


def _validate_workspace_image(image: np.ndarray) -> None:
    if image is None:
        raise gr.Error("Lütfen önce bir görüntü yükleyin.")
    try:
        validate_rgb_image(image)
    except (TypeError, ValueError) as exc:
        raise gr.Error(
            "Geçersiz görüntü: Boş olmayan, üç kanallı RGB uint8 biçiminde "
            "bir NumPy dizisi bekleniyor."
        ) from exc
    if image.shape[0] * image.shape[1] > MAX_IMAGE_PIXELS:
        raise gr.Error("Görüntü en fazla 12 megapiksel olabilir.")


def enhance(image: np.ndarray, wb_strength: float) -> np.ndarray:
    """Enhance RGB input while preserving the foundation callback contract."""
    _validate_workspace_image(image)
    try:
        config = PreprocessingConfig(wb_strength=wb_strength)
    except (TypeError, ValueError) as exc:
        raise gr.Error(
            "Geçersiz ön işleme parametresi: Beyaz dengesi gücü "
            "0 ile 1 arasında sonlu bir sayı olmalıdır."
        ) from exc
    return preprocess_underwater(image, config)


def _status_html(state: str, detail: str) -> str:
    titles = {
        "empty": "Görüntü bekleniyor",
        "ready": "İşlem için hazır",
        "processing": "Görüntü işleniyor",
        "success": "İşlem tamamlandı",
        "error": "İşlem tamamlanamadı",
    }
    return (
        f'<div class="status-line" data-state="{state}" role="status" aria-live="polite">'
        f"<div><strong>{titles[state]}</strong><span>{escape(detail)}</span></div>"
        "</div>"
    )


def _image_information(image: np.ndarray) -> str:
    width, height = image_dimensions(image)
    return f"**{width} × {height} piksel**"


def _result_updates(image: np.ndarray | None, state: str, detail: str) -> dict:
    return {
        source_image: gr.update(interactive=True),
        result_image: None,
        export_button: gr.update(value=None, interactive=False),
        workspace_status: _status_html(state, detail),
        result_info: "Henüz işlenmiş görüntü yok.",
        process_button: gr.update(interactive=image is not None),
        wb_control: gr.update(interactive=True),
        reset_button: gr.update(interactive=True),
    }


def prepare_image(image: np.ndarray | None) -> dict:
    """Accept an upload, clear stale results, and report actual dimensions."""
    if image is None:
        updates = _result_updates(
            None, "empty", "Görüntü yükleyerek başlayın."
        )
    else:
        try:
            _validate_workspace_image(image)
        except gr.Error as exc:
            updates = _result_updates(
                None, "error", getattr(exc, "message", str(exc))
            )
            image = None
        else:
            updates = _result_updates(
                image, "ready", ""
            )
    updates[source_image] = image
    updates[image_state] = image
    updates[source_info] = (
        _image_information(image) if image is not None else "PNG veya JPEG · En fazla 12 MP"
    )
    return updates


def clear_workspace() -> dict:
    """Clear image-dependent state without changing the parameter."""
    return prepare_image(None)


def invalidate_result(image: np.ndarray | None) -> dict:
    """Do not retain a downloadable result after a parameter change."""
    if image is None:
        return _result_updates(
            None, "empty", "Görüntü yükleyerek başlayın."
        )
    return _result_updates(
        image, "ready", "Parametre değişti. Güncel sonucu üretmek için yeniden işleyin."
    )


def reset_parameters(image: np.ndarray | None) -> dict:
    """Restore the validated default and invalidate the previous result."""
    updates = invalidate_result(image)
    updates[wb_control] = gr.update(value=DEFAULT_WB_STRENGTH, interactive=True)
    state = "ready" if image is not None else "empty"
    updates[workspace_status] = _status_html(
        state, "Beyaz dengesi 0,50 olarak sıfırlandı. İşlemek için bir görüntü seçin."
        if image is None
        else "Beyaz dengesi 0,50 olarak sıfırlandı. Görüntüyü yeniden işleyin."
    )
    return updates


def run_processing(image: np.ndarray | None, wb_strength: float):
    """Yield real processing and completion states; keep internal failures visible."""
    busy = _result_updates(
        image, "processing", "Görüntünüz hazırlanıyor."
    )
    for control in (source_image, wb_control, process_button, reset_button):
        busy[control] = gr.update(interactive=False)
    yield busy

    try:
        processed = enhance(image, wb_strength)
    except gr.Error as exc:
        yield _result_updates(
            image, "error", getattr(exc, "message", str(exc))
        )
        return

    png_data = encode_png(processed)
    png_path = processing_utils.save_bytes_to_cache(
        png_data, "aquaenhance.png", demo.GRADIO_CACHE
    )
    completed = _result_updates(
        image, "success", "PNG indirmeye hazır."
    )
    completed[result_image] = processed
    completed[export_button] = gr.update(value=png_path, interactive=True)
    strength_text = f"{wb_strength:.2f}".replace(".", ",")
    completed[result_info] = (
        f"{_image_information(processed)} · Beyaz dengesi {strength_text}"
    )
    yield completed


def on_processing_failure(image: np.ndarray | None) -> dict:
    """Restore controls after a processing exception reported by Gradio."""
    return _result_updates(
        image, "error", "Beklenmeyen bir işlem hatası oluştu. Yeniden deneyin."
    )


def launch_options() -> dict:
    """Serve one local scenic asset and bind the application to loopback only."""
    asset = Path(__file__).with_name("assets") / "ocean-environment-v1.webp"
    if not asset.is_file():
        raise FileNotFoundError(f"Required local ocean background is missing: {asset}")
    stylesheet = Path(__file__).with_name("workspace.css").read_text(encoding="utf-8")
    theme = gr.themes.Base(
        primary_hue="cyan",
        neutral_hue="slate",
        text_size="md",
        spacing_size="md",
        radius_size="md",
        font=["Avenir Next", "Segoe UI", "Arial", "sans-serif"],
        font_mono=["SFMono-Regular", "Consolas", "monospace"],
    )
    return {
        "server_name": "127.0.0.1",
        "server_port": 7860,
        "share": False,
        "inbrowser": False,
        "theme": theme,
        "css": stylesheet.replace("OCEAN_ASSET_PATH", quote(str(asset.resolve()))),
        "allowed_paths": [str(asset.resolve())],
        "footer_links": [],
        "show_error": False,
        "favicon_path": str(asset.with_name("favicon.png").resolve()),
        "js": Path(__file__).with_name("workspace.js").read_text(encoding="utf-8"),
    }


with gr.Blocks(
    title="AquaEnhance",
    analytics_enabled=False,
    fill_width=True,
    delete_cache=(3600, 3600),
) as demo:
    image_state = gr.State(None)
    with gr.Column(elem_id="workspace-shell"):
        gr.HTML(
            '<div aria-hidden="true"></div>',
            elem_id="ocean-environment",
            apply_default_css=False,
            elem_classes="workspace-html",
        )
        gr.HTML(
            '<header id="workspace-header">'
            '<div class="brand">'
            '<svg class="brand-symbol" viewBox="0 0 64 64" aria-hidden="true">'
            '<rect x="2" y="2" width="60" height="60" rx="14" fill="#075963"/>'
            '<path d="M14 26 C20 20 26 20 32 26 S44 32 50 26" '
            'fill="none" stroke="#C5F5E9" stroke-width="4" stroke-linecap="round"/>'
            '<path d="M14 38 C20 32 26 32 32 38 S44 44 50 38" '
            'fill="none" stroke="#C5F5E9" stroke-width="4" stroke-linecap="round"/>'
            "</svg><h1>Aqua<span>Enhance</span></h1>"
            "</div>"
            '<a href="#method-info">Yöntem</a>'
            "</header>",
            apply_default_css=False,
            elem_classes="workspace-html",
        )
        gr.HTML(
            '<section class="welcome-copy">'
            "<h2>Su altı fotoğrafınızla başlayın</h2>"
            "<p>Fotoğrafınızı yükleyin, sonucu orijinaliyle karşılaştırın.</p>"
            "</section>",
            elem_id="workspace-welcome",
            apply_default_css=False,
            elem_classes="workspace-html",
        )
        with gr.Row(elem_id="preview-row"):
            with gr.Column(scale=1, min_width=300, elem_id="source-panel"):
                gr.HTML(
                    "<h2>Orijinal</h2>",
                    elem_id="source-label",
                    apply_default_css=False,
                    elem_classes="workspace-html",
                )
                source_image = gr.Image(
                    label="Orijinal",
                    sources=["upload"],
                    type="numpy",
                    image_mode="RGB",
                    format="png",
                    height="auto",
                    container=False,
                    show_label=False,
                    buttons=["fullscreen"],
                    placeholder="Fotoğraf seçin veya buraya sürükleyin",
                    alt_text="Yüklenen orijinal görüntü",
                    elem_id="source-preview",
                )
                source_info = gr.Markdown(
                    "PNG veya JPEG · En fazla 12 MP", elem_id="source-info"
                )
            with gr.Column(scale=1, min_width=300, elem_id="result-panel"):
                gr.HTML(
                    "<h2>İyileştirilmiş</h2>",
                    elem_id="result-label",
                    apply_default_css=False,
                    elem_classes="workspace-html",
                )
                result_image = gr.Image(
                    label="İyileştirilmiş",
                    interactive=False,
                    type="numpy",
                    image_mode="RGB",
                    format="png",
                    height="auto",
                    container=False,
                    show_label=False,
                    buttons=["fullscreen"],
                    placeholder="İyileştirilmiş görüntü",
                    alt_text="Gerçek işlem hattının ürettiği iyileştirilmiş görüntü",
                    elem_id="result-preview",
                )
                gr.HTML(
                    '<div class="empty-result">'
                    '<span class="empty-eyebrow">Karşılaştırma alanı</span>'
                    "<p>Sonuç burada görünecek.</p>"
                    "</div>",
                    elem_id="result-empty",
                    apply_default_css=False,
                    elem_classes="workspace-html",
                )
                result_info = gr.Markdown(
                    "Henüz işlenmiş görüntü yok.", elem_id="result-info"
                )
        with gr.Row(elem_id="workspace-controls"):
            with gr.Column(scale=3, min_width=260, elem_id="balance-control"):
                gr.HTML(
                    '<span aria-hidden="true">Beyaz dengesi</span>',
                    elem_id="balance-label",
                    apply_default_css=False,
                    elem_classes="workspace-html",
                )
                wb_control = gr.Slider(
                    minimum=0.0,
                    maximum=1.0,
                    value=DEFAULT_WB_STRENGTH,
                    step=0.05,
                    label="Beyaz dengesi",
                    container=False,
                    buttons=[],
                    elem_id="wb-control",
                )
            with (
                gr.Column(scale=4, min_width=360, elem_id="action-controls"),
                gr.Row(elem_id="action-row"),
            ):
                process_button = gr.Button(
                    "Görüntüyü iyileştir",
                    variant="primary",
                    interactive=False,
                    min_width=200,
                    elem_id="process-button",
                )
                reset_button = gr.Button(
                    "Sıfırla", min_width=90, elem_id="reset-button"
                )
                export_button = gr.DownloadButton(
                    "PNG indir",
                    value=None,
                    interactive=False,
                    min_width=110,
                    elem_id="export-button",
                )
        workspace_status = gr.HTML(
            _status_html("empty", "Görüntü yükleyerek başlayın."),
            elem_id="workspace-status",
            apply_default_css=False,
            elem_classes="workspace-html",
        )
        with gr.Accordion("Yöntem ve sınırlar", open=False, elem_id="method-info"):
            gr.Markdown(
                "**İşlem sırası**\n\n"
                "Bilateral filtre (çap 9, sigma 75/75) → kısmi Gray World beyaz dengesi "
                "(varsayılan 0,50) → doğrudan gamma (0,85) → LAB-L CLAHE "
                "(limit 2, 8 × 8 ızgara).\n\n"
                "**Beyaz dengesi**\n\n"
                "0, renk dengesini değiştirmez; 1, tam Gray World uygular. "
                "Diğer iyileştirme adımları her iki durumda da çalışır.\n\n"
                "**Sınırlar**\n\n"
                "Renk ve kontrast değişir; fiziksel renk doğruluğu veya sınıflandırma "
                "başarısında artış garanti edilmez. Sonuçları orijinalle karşılaştırın. "
                "Bu araç mercan sağlığı sınıflandırması yapmaz.\n\n"
                "**Dosyalar**\n\n"
                "Önizlemenin ekranda büyütülmesi işleme veya indirme çözünürlüğünü "
                "değiştirmez. Saydam çevre renk algısını etkileyebilir; bilimsel renk "
                "değerlendirmesinde nötr bir görüntüleyiciyle karşılaştırın.\n\n"
                "Görüntüler RGB / 8 bit olarak işlenir. Orijinal dosya değiştirilmez. "
                "İndirilecek PNG geçici önbellekte tutulur; oturum kalıcı bir arşiv değildir."
            )

    common_outputs = [
        source_image, result_image, export_button, workspace_status, result_info,
        process_button, wb_control, reset_button,
    ]
    process_event = process_button.click(
        run_processing,
        inputs=[image_state, wb_control],
        outputs=common_outputs,
        api_name="process_image",
        concurrency_limit=1,
        show_progress="hidden",
    )
    process_event.failure(
        on_processing_failure,
        inputs=image_state,
        outputs=common_outputs,
        queue=False,
        api_name=False,
        show_progress="hidden",
    )
    source_image.upload(
        prepare_image,
        inputs=source_image,
        outputs=[*common_outputs, image_state, source_info],
        queue=False,
        cancels=[process_event],
        api_name="upload_image",
        show_progress="hidden",
    )
    source_image.clear(
        clear_workspace,
        outputs=[*common_outputs, image_state, source_info],
        queue=False,
        cancels=[process_event],
        api_name="clear_image",
        show_progress="hidden",
    )
    wb_control.input(
        invalidate_result,
        inputs=image_state,
        outputs=common_outputs,
        queue=False,
        cancels=[process_event],
        api_name=False,
        show_progress="hidden",
    )
    reset_button.click(
        reset_parameters,
        inputs=image_state,
        outputs=common_outputs,
        queue=False,
        cancels=[process_event],
        api_name="reset_parameters",
        show_progress="hidden",
    )
    demo.queue(default_concurrency_limit=1, max_size=8)


if __name__ == "__main__":
    demo.launch(**launch_options())
