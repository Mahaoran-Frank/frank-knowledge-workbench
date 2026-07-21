import os
from collections import Counter
import re

import pymupdf
from google import genai
from google.genai import types

from converter import ConversionError, PdfMetadata, build_material_markdown


DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")

FAITHFUL_CONVERSION_PROMPT = """你是一个原材料格式转换器。请把这份 PDF 忠实转换为 Markdown。

硬性要求：
1. 保留原文内容、原意和阅读顺序，不要总结、评价、改写或补写。
2. 尽量恢复标题层级、段落、列表和表格。
3. 保留页码线索，使用“## 第 N 页”标记页面；不能确认页码时明确说明。
4. 无法识别的文字或结构写成“[无法识别]”，不要猜测。
5. 下面的“本地文字底稿”是事实来源。日期、电话、邮箱、百分比、数量和正文文字必须逐字复制底稿；PDF 视觉只用于判断标题、表格、列表和阅读顺序。
6. 输出前逐项核对所有数字，禁止根据常识修正或补全日期。
7. 只输出 Markdown 正文，不输出 YAML 元数据，不解释转换过程。
"""


PROTECTED_PATTERNS = (
    re.compile(r"(?:19|20)\d{2}[./-]\d{2}\s*[–—-]\s*(?:(?:19|20)\d{2}[./-]\d{2}|至今)"),
    re.compile(r"\b1[3-9]\d{9}\b"),
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b\d+(?:\.\d+)?%"),
    re.compile(r"\b\d+(?:\.\d+)?(?:[Ww万])?\+"),
    re.compile(r"\b\d+(?:\.\d+)?\s*(?:个月|天|分钟|篇|倍)"),
)


def _normalize_protected_value(value: str) -> str:
    return (
        re.sub(r"\s+", "", value)
        .replace("—", "–")
        .replace("-", "–")
        .lower()
    )


def _protected_values(text: str) -> Counter[str]:
    stripped_text = text.lstrip()
    if stripped_text.startswith("---\n"):
        frontmatter_parts = stripped_text.split("---", 2)
        if len(frontmatter_parts) == 3:
            text = frontmatter_parts[2]

    values: list[str] = []
    for pattern in PROTECTED_PATTERNS:
        values.extend(_normalize_protected_value(match) for match in pattern.findall(text))
    return Counter(values)


def validate_protected_values(reference_text: str, model_text: str) -> list[str]:
    reference_values = _protected_values(reference_text)
    model_values = _protected_values(model_text)
    missing = list((reference_values - model_values).elements())
    unexpected = list((model_values - reference_values).elements())

    issues: list[str] = []
    if missing:
        issues.append("模型遗漏或改写了原文数值：" + "、".join(sorted(missing)))
    if unexpected:
        issues.append("模型新增了原文不存在的数值：" + "、".join(sorted(unexpected)))
    return issues


def convert_pdf_to_markdown_with_model(
    *,
    pdf_bytes: bytes,
    filename: str,
    metadata: PdfMetadata,
    model: str = DEFAULT_MODEL,
    api_key: str = "",
) -> tuple[str, int, list[str]]:
    if not pdf_bytes:
        raise ConversionError("PDF 内容为空，请重新选择文件。")
    resolved_api_key = api_key.strip() or os.environ.get("GEMINI_API_KEY", "")
    if not resolved_api_key:
        raise ConversionError(
            "没有找到 GEMINI_API_KEY。请先设置 Gemini API key，再使用模型转换。"
        )

    try:
        document = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        page_count = document.page_count
        reference_sections = [
            f"[第 {page_number} 页]\n{page.get_text('text').strip()}"
            for page_number, page in enumerate(document, start=1)
        ]
        reference_text = "\n\n".join(reference_sections).strip()
        document.close()
    except Exception as error:
        raise ConversionError(f"无法打开 PDF：{error}") from error

    client = genai.Client(api_key=resolved_api_key)
    try:
        response = client.models.generate_content(
            model=model,
            contents=[
                types.Part.from_bytes(
                    data=pdf_bytes,
                    mime_type="application/pdf",
                ),
                (
                    FAITHFUL_CONVERSION_PROMPT
                    + "\n\n以下是本地文字底稿：\n\n"
                    + reference_text
                ),
            ],
        )
        body = (response.text or "").strip()
        if not body:
            raise ConversionError("模型没有返回 Markdown 内容。")
    except ConversionError:
        raise
    except Exception as error:
        raise ConversionError(f"模型转换失败：{error}") from error

    validation_issues = validate_protected_values(reference_text, body)
    conversion_status = "needs_review" if validation_issues else "success"
    markdown = build_material_markdown(
        body=body,
        metadata=metadata,
        page_count=page_count,
        conversion_method="model",
        original_filename=filename,
        model=model,
        conversion_status=conversion_status,
        validation_status="failed" if validation_issues else "passed",
        validation_issues=validation_issues,
    )
    return markdown, page_count, validation_issues
