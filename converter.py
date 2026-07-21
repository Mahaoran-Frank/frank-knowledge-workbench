from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re

import pymupdf
import pymupdf.layout
import pymupdf4llm


class ConversionError(Exception):
    """Raised when a PDF cannot be converted into useful Markdown."""


@dataclass(frozen=True)
class PdfMetadata:
    title: str
    author: str = ""
    source: str = ""


def _yaml_value(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ")
    return f'"{escaped}"'


def _safe_filename(title: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", title).strip(" .")
    return cleaned or "untitled"


def _markdown_heading(value: str) -> str:
    """Escape Markdown punctuation when a filename is used as a heading."""
    return re.sub(r"([\\`*_{}\[\]()#+.!|>-])", r"\\\1", value)


def build_material_markdown(
    *,
    body: str,
    metadata: PdfMetadata,
    page_count: int,
    conversion_method: str,
    original_filename: str,
    extraction_mode: str = "",
    model: str = "",
    conversion_status: str = "success",
    validation_status: str = "",
    validation_issues: list[str] | None = None,
) -> str:
    """Wrap converted content in the shared stage-one material record."""
    fields = [
        "---",
        f"title: {_yaml_value(metadata.title)}",
        f"source: {_yaml_value(metadata.source)}",
        f"author: {_yaml_value(metadata.author)}",
        f"created_at: {_yaml_value(datetime.now().astimezone().isoformat(timespec='seconds'))}",
        'input_type: "pdf"',
        f"page_count: {page_count}",
        f"conversion_method: {_yaml_value(conversion_method)}",
        f"conversion_status: {_yaml_value(conversion_status)}",
        f"original_filename: {_yaml_value(original_filename)}",
    ]
    if extraction_mode:
        fields.append(f"extraction_mode: {_yaml_value(extraction_mode)}")
    if model:
        fields.append(f"model: {_yaml_value(model)}")
    if validation_status:
        fields.append(f"validation_status: {_yaml_value(validation_status)}")
    if validation_issues:
        fields.append("validation_issues:")
        fields.extend(f"  - {_yaml_value(issue)}" for issue in validation_issues)
    fields.append("---")

    cleaned_body = body.strip()
    return (
        "\n".join(fields)
        + f"\n\n# {_markdown_heading(metadata.title)}\n\n"
        + cleaned_body
        + "\n"
    )


def convert_pdf_to_markdown(
    pdf_bytes: bytes,
    metadata: PdfMetadata,
    original_filename: str = "source.pdf",
    force_ocr: bool = False,
) -> tuple[str, int]:
    if not pdf_bytes:
        raise ConversionError("PDF 内容为空，请重新选择文件。")

    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as error:
        raise ConversionError(f"无法打开 PDF：{error}") from error

    analysis_document = document
    page_count = document.page_count

    if force_ocr:
        from pymupdf4llm.ocr import rapidocr_api

        analysis_document = pymupdf.open()
        for source_page in document:
            pixmap = source_page.get_pixmap(dpi=200, alpha=False)
            target_page = analysis_document.new_page(
                width=source_page.rect.width,
                height=source_page.rect.height,
            )
            target_page.insert_image(
                target_page.rect,
                stream=pixmap.tobytes("png"),
            )

    try:
        try:
            page_chunks = pymupdf4llm.to_markdown(
                analysis_document,
                page_chunks=True,
                use_ocr=force_ocr,
                force_ocr=force_ocr,
                ocr_function=rapidocr_api.exec_ocr if force_ocr else None,
                ocr_dpi=200,
                show_progress=False,
            )
        except Exception as error:
            raise ConversionError(f"PDF 结构化解析失败：{error}") from error

        page_sections: list[str] = []
        extracted_characters = 0

        for page_number, chunk in enumerate(page_chunks, start=1):
            page_text = chunk.get("text", "").strip()
            extracted_characters += len(page_text)
            if page_text:
                page_sections.append(f"## 第 {page_number} 页\n\n{page_text}")
            else:
                page_sections.append(f"## 第 {page_number} 页\n\n> 本页未提取到文本。")

        if extracted_characters == 0:
            raise ConversionError(
                "这份 PDF 没有提取到文本。它可能是扫描件，"
                "第一版暂不支持 OCR。"
            )

        markdown = build_material_markdown(
            body="\n\n".join(page_sections),
            metadata=metadata,
            page_count=page_count,
            conversion_method="local",
            original_filename=original_filename,
            extraction_mode="ocr" if force_ocr else "layout",
        )
        return markdown, page_count
    finally:
        if analysis_document is not document:
            analysis_document.close()
        document.close()


def save_markdown(
    markdown: str,
    title: str,
    output_dir: Path,
    conversion_method: str,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{_safe_filename(title)}_{conversion_method}.md"
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def save_original_pdf(pdf_bytes: bytes, filename: str, output_dir: Path) -> Path:
    if not pdf_bytes:
        raise ConversionError("PDF 内容为空，请重新选择文件。")
    output_dir.mkdir(parents=True, exist_ok=True)
    original_name = Path(filename).name
    stem = _safe_filename(Path(original_name).stem)
    output_path = output_dir / f"{stem}.pdf"
    output_path.write_bytes(pdf_bytes)
    return output_path
