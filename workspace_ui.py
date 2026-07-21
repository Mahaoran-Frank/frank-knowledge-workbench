import hashlib
import os
from pathlib import Path

import streamlit as st

from converter import (
    ConversionError,
    PdfMetadata,
    convert_pdf_to_markdown,
    save_markdown,
    save_original_pdf,
)
from knowledge_editor import (
    KnowledgeEditorError,
    create_workspace_document,
    save_workspace_document,
)
from model_converter import DEFAULT_MODEL, convert_pdf_to_markdown_with_model


NEW_DOCUMENT_SENTINEL = "__new_document__"


def render_file_tree(*, sources_dir: Path, notes_dir: Path) -> None:
    st.sidebar.markdown("### 文件")
    if st.sidebar.button("新建页面", use_container_width=True, type="primary"):
        st.session_state["active_document"] = NEW_DOCUMENT_SENTINEL
        st.session_state["document_panel_open"] = True
        st.rerun()

    active_document = st.session_state.get("active_document", "")
    folders = (
        ("原材料", sources_dir),
        ("我的知识", notes_dir),
    )
    for label, folder in folders:
        files = sorted(
            folder.glob("*.md"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )
        with st.sidebar.expander(f"{label}  {len(files)}", expanded=True):
            if not files:
                st.caption("这里还没有文件")
            for path in files:
                is_active = active_document == str(path)
                if st.button(
                    path.stem,
                    key=f"open_{hashlib.sha1(str(path).encode()).hexdigest()}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                ):
                    st.session_state["active_document"] = str(path)
                    st.session_state["document_panel_open"] = True
                    st.rerun()


def render_document_workspace(*, sources_dir: Path, notes_dir: Path) -> None:
    title_col, action_col = st.columns([3, 1])
    with title_col:
        st.markdown("### 文档")
    with action_col:
        if st.button("新建", key="new_document_in_panel", use_container_width=True):
            st.session_state["active_document"] = NEW_DOCUMENT_SENTINEL
            st.session_state["document_panel_open"] = True
            st.rerun()

    active_document = st.session_state.get("active_document", "")
    if active_document == NEW_DOCUMENT_SENTINEL:
        _render_new_document(sources_dir=sources_dir, notes_dir=notes_dir)
        return
    if not active_document:
        st.info("从左侧打开一个 Markdown，或者新建页面。")
        return

    path = Path(active_document)
    if not path.exists():
        st.error("这个文件已经不存在，请从左侧重新选择。")
        return

    category = "原材料" if path.parent.resolve() == sources_dir.resolve() else "我的知识"
    st.caption(f"{category} / {path.name}")
    try:
        current_markdown = path.read_text(encoding="utf-8")
    except OSError as error:
        st.error(f"读取 Markdown 失败：{error}")
        return

    editor_key = f"document_editor_{hashlib.sha1(str(path).encode()).hexdigest()}"
    edit_tab, preview_tab = st.tabs(["编辑", "预览"])
    with edit_tab:
        edited_markdown = st.text_area(
            "Markdown",
            value=current_markdown,
            height=610,
            key=editor_key,
            label_visibility="collapsed",
        )
        if st.button("保存修改", type="primary", key=f"save_{editor_key}"):
            try:
                save_workspace_document(
                    path=path,
                    markdown=edited_markdown,
                    allowed_dirs=(sources_dir, notes_dir),
                )
            except KnowledgeEditorError as error:
                st.error(str(error))
            else:
                st.success("已保存。模型下一轮检索会读取新内容。")
    with preview_tab:
        st.markdown(edited_markdown)


def render_pdf_import(
    *,
    sources_dir: Path,
    originals_dir: Path,
    api_key: str,
) -> None:
    with st.sidebar.expander("导入 PDF"):
        uploaded_file = st.file_uploader("选择 PDF", type=["pdf"], key="workspace_pdf")
        title = st.text_input("标题（可选）", key="workspace_pdf_title")
        author = st.text_input("作者（可选）", key="workspace_pdf_author")
        source = st.text_input("来源（可选）", key="workspace_pdf_source")
        conversion_label = st.radio(
            "转换方式",
            options=["本地转换", "模型转换"],
            horizontal=True,
            key="workspace_conversion_method",
        )
        conversion_method = "local" if conversion_label == "本地转换" else "model"
        if conversion_method == "local":
            force_ocr = st.checkbox("复杂排版 / OCR", key="workspace_force_ocr")
            selected_model = ""
        else:
            force_ocr = False
            selected_model = st.text_input(
                "模型",
                value=os.environ.get("GEMINI_MODEL", DEFAULT_MODEL),
                key="workspace_model",
            ).strip()
            if not api_key:
                st.warning("请先配置 Gemini API key。")

        if st.button("转换并打开", key="workspace_convert", use_container_width=True):
            if uploaded_file is None:
                st.error("请先选择 PDF。")
                return
            metadata = PdfMetadata(
                title=title.strip() or Path(uploaded_file.name).stem,
                author=author.strip(),
                source=source.strip() or uploaded_file.name,
            )
            try:
                pdf_bytes = uploaded_file.getvalue()
                save_original_pdf(
                    pdf_bytes=pdf_bytes,
                    filename=uploaded_file.name,
                    output_dir=originals_dir,
                )
                if conversion_method == "local":
                    markdown, _ = convert_pdf_to_markdown(
                        pdf_bytes=pdf_bytes,
                        metadata=metadata,
                        original_filename=uploaded_file.name,
                        force_ocr=force_ocr,
                    )
                else:
                    markdown, _, validation_issues = convert_pdf_to_markdown_with_model(
                        pdf_bytes=pdf_bytes,
                        filename=uploaded_file.name,
                        metadata=metadata,
                        model=selected_model or DEFAULT_MODEL,
                        api_key=api_key,
                    )
                    if validation_issues:
                        st.warning("转换完成，但关键数字核验需要人工检查。")
                output_path = save_markdown(
                    markdown=markdown,
                    title=metadata.title,
                    output_dir=sources_dir,
                    conversion_method=conversion_method,
                )
            except ConversionError as error:
                st.error(str(error))
            except Exception as error:
                st.error(f"转换失败：{type(error).__name__}: {error}")
            else:
                st.session_state["active_document"] = str(output_path)
                st.session_state["import_success"] = output_path.name
                st.rerun()

    if imported_name := st.session_state.pop("import_success", None):
        st.sidebar.success(f"已导入并打开：{imported_name}")


def _render_new_document(*, sources_dir: Path, notes_dir: Path) -> None:
    if st.session_state.pop("reset_new_document", False):
        st.session_state["new_document_title"] = ""
        st.session_state["new_document_body"] = ""

    st.caption("新建 Markdown 页面")
    category = st.selectbox(
        "保存位置",
        options=["我的知识", "原材料"],
        key="new_document_category",
    )
    title = st.text_input("标题", key="new_document_title")
    body = st.text_area(
        "Markdown 正文",
        height=540,
        placeholder="从这里开始写……",
        key="new_document_body",
    )
    if st.button("创建页面", type="primary", key="create_workspace_document"):
        target_dir = notes_dir if category == "我的知识" else sources_dir
        document_type = "personal_knowledge" if category == "我的知识" else "source"
        try:
            path = create_workspace_document(
                title=title,
                body=body,
                target_dir=target_dir,
                document_type=document_type,
            )
        except KnowledgeEditorError as error:
            st.error(str(error))
        else:
            st.session_state["active_document"] = str(path)
            st.session_state["reset_new_document"] = True
            st.rerun()
