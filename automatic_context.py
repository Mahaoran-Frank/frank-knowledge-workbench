from dataclasses import dataclass
import math
import os

from google import genai
from google.genai import types

from markdown_sections import (
    MarkdownSection,
    build_selected_context,
)


DEFAULT_EMBEDDING_MODEL = os.environ.get(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001",
)
AUTO_FULL_CONTEXT_MAX_CHARS = int(
    os.environ.get("AUTO_FULL_CONTEXT_MAX_CHARS", "8000")
)
AUTO_RETRIEVAL_TOP_K = int(os.environ.get("AUTO_RETRIEVAL_TOP_K", "3"))
EMBEDDING_DIMENSIONS = 768
MAX_SECTION_EMBED_CHARS = 3500


class AutomaticContextError(Exception):
    """Raised when automatic semantic context selection fails."""


@dataclass(frozen=True)
class EmbeddedSection:
    section_key: str
    title: str
    values: tuple[float, ...]


@dataclass(frozen=True)
class ContextSelection:
    context: str
    description: str
    selected_titles: tuple[str, ...]
    mode: str
    scores: tuple[float, ...] = ()


def build_section_index(
    *,
    markdown: str,
    sections: list[MarkdownSection],
    api_key: str,
    model: str = DEFAULT_EMBEDDING_MODEL,
) -> list[EmbeddedSection]:
    cleaned_key = api_key.strip() or os.environ.get("GEMINI_API_KEY", "").strip()
    if not cleaned_key:
        raise AutomaticContextError("没有找到 Gemini API key，无法执行自动语义检索。")
    if not sections:
        return []

    documents = []
    for section in sections:
        section_text = build_selected_context(markdown, sections, [section.key])
        documents.append(
            f"章节标题：{section.title}\n章节内容：{section_text[:MAX_SECTION_EMBED_CHARS]}"
        )

    client = genai.Client(api_key=cleaned_key)
    try:
        response = client.models.embed_content(
            model=model,
            contents=documents,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )
    except Exception as error:
        raise AutomaticContextError(f"建立章节语义索引失败：{error}") from error

    if len(response.embeddings) != len(sections):
        raise AutomaticContextError("章节语义索引数量与章节数量不一致。")

    return [
        EmbeddedSection(
            section_key=section.key,
            title=section.title,
            values=tuple(embedding.values),
        )
        for section, embedding in zip(sections, response.embeddings, strict=True)
    ]


def select_automatic_context(
    *,
    markdown: str,
    sections: list[MarkdownSection],
    question: str,
    history_messages: list[dict] | None,
    api_key: str,
    section_index: list[EmbeddedSection] | None = None,
    full_context_max_chars: int = AUTO_FULL_CONTEXT_MAX_CHARS,
    top_k: int = AUTO_RETRIEVAL_TOP_K,
    model: str = DEFAULT_EMBEDDING_MODEL,
) -> tuple[ContextSelection, list[EmbeddedSection] | None]:
    if len(markdown) <= full_context_max_chars or not sections:
        return (
            ContextSelection(
                context=markdown,
                description="自动：短材料，使用整篇",
                selected_titles=(),
                mode="full_document",
            ),
            section_index,
        )

    if section_index is None:
        section_index = build_section_index(
            markdown=markdown,
            sections=sections,
            api_key=api_key,
            model=model,
        )
    if not section_index:
        raise AutomaticContextError("当前材料没有可用于自动检索的章节。")

    history_lines = []
    for message in (history_messages or [])[-4:]:
        if message.get("is_error"):
            continue
        role = message.get("role", "")
        content = str(message.get("content", "")).strip()
        if role in {"user", "assistant"} and content:
            history_lines.append(f"{role}: {content}")
    retrieval_query = "\n".join(history_lines + [f"最新问题：{question.strip()}"])

    cleaned_key = api_key.strip() or os.environ.get("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=cleaned_key)
    try:
        query_response = client.models.embed_content(
            model=model,
            contents=retrieval_query,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=EMBEDDING_DIMENSIONS,
            ),
        )
    except Exception as error:
        raise AutomaticContextError(f"自动检索问题失败：{error}") from error
    if not query_response.embeddings:
        raise AutomaticContextError("自动检索没有返回问题向量。")

    query_values = tuple(query_response.embeddings[0].values)
    ranked = sorted(
        (
            (_cosine_similarity(query_values, item.values), item)
            for item in section_index
        ),
        key=lambda pair: pair[0],
        reverse=True,
    )
    selected_pairs = ranked[: max(1, min(top_k, len(ranked)))]
    selected_keys = [item.section_key for _, item in selected_pairs]
    selected_titles = tuple(item.title for _, item in selected_pairs)
    selected_context = build_selected_context(markdown, sections, selected_keys)
    if not selected_context:
        raise AutomaticContextError("自动检索选中了章节，但没有生成有效上下文。")

    return (
        ContextSelection(
            context=selected_context,
            description="自动检索：" + "、".join(selected_titles),
            selected_titles=selected_titles,
            mode="semantic_retrieval",
            scores=tuple(score for score, _ in selected_pairs),
        ),
        section_index,
    )


def _cosine_similarity(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right) or not left:
        return 0.0
    dot_product = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot_product / (left_norm * right_norm)
