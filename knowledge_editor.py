from datetime import datetime
import json
from pathlib import Path
import re


class KnowledgeEditorError(Exception):
    """Raised when a personal knowledge note cannot be saved safely."""


def create_workspace_document(
    *,
    title: str,
    body: str,
    target_dir: Path,
    document_type: str,
) -> Path:
    cleaned_title = title.strip()
    cleaned_body = body.strip()
    if not cleaned_title:
        raise KnowledgeEditorError("请先填写标题。")
    if not cleaned_body:
        raise KnowledgeEditorError("请先写下正文。")

    safe_title = _safe_filename(cleaned_title)
    prefix = "个人总结_" if document_type == "personal_knowledge" else ""
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / f"{prefix}{safe_title}.md"
    if output_path.exists():
        raise KnowledgeEditorError(
            f"已经存在同名文件：{output_path.name}。请换一个标题，避免覆盖原内容。"
        )

    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    markdown = (
        "---\n"
        f"title: {json.dumps(cleaned_title, ensure_ascii=False)}\n"
        f"created_at: {json.dumps(created_at)}\n"
        f"content_type: {json.dumps(document_type)}\n"
        'author: "Frank"\n'
        "---\n\n"
        f"# {cleaned_title}\n\n"
        f"{cleaned_body}\n"
    )
    _write_document(output_path, markdown)
    return output_path


def save_workspace_document(
    *,
    path: Path,
    markdown: str,
    allowed_dirs: tuple[Path, ...],
) -> Path:
    cleaned_markdown = markdown.strip()
    if not cleaned_markdown:
        raise KnowledgeEditorError("文档内容不能为空。")

    resolved_path = path.resolve()
    resolved_roots = tuple(root.resolve() for root in allowed_dirs)
    if not any(resolved_path.is_relative_to(root) for root in resolved_roots):
        raise KnowledgeEditorError("这个文件不在当前工作区内，不能保存。")
    if resolved_path.suffix.lower() != ".md":
        raise KnowledgeEditorError("当前工作区只编辑 Markdown 文件。")

    _write_document(resolved_path, cleaned_markdown + "\n")
    return resolved_path


def save_personal_note(*, title: str, body: str, notes_dir: Path) -> Path:
    return create_workspace_document(
        title=title,
        body=body,
        target_dir=notes_dir,
        document_type="personal_knowledge",
    )


def _write_document(path: Path, markdown: str) -> None:
    try:
        path.write_text(markdown, encoding="utf-8")
    except OSError as error:
        raise KnowledgeEditorError(f"保存 Markdown 失败：{error}") from error


def _safe_filename(title: str) -> str:
    safe = re.sub(r'[\\/:*?"<>|]+', "_", title)
    safe = re.sub(r"\s+", "_", safe).strip("._")
    if not safe:
        raise KnowledgeEditorError("标题无法生成有效文件名，请换一个标题。")
    return safe[:80]
