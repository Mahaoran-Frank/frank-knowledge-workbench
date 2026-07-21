import time
from pathlib import Path

import streamlit as st

from knowledge_agent import (
    DEFAULT_KNOWLEDGE_AGENT_MODEL,
    KnowledgeAgentError,
    KnowledgeLibrary,
    answer_question_with_knowledge_agent,
)


def render_knowledge_chat(
    *,
    sources_dir: Path,
    notes_dir: Path,
    api_key: str,
) -> None:
    library = KnowledgeLibrary(
        {
            "原材料": sources_dir,
            "个人知识": notes_dir,
        }
    )
    files = library.files()

    session_key = "knowledge_agent_chat"
    if session_key not in st.session_state:
        st.session_state[session_key] = []
    messages = st.session_state[session_key]

    controls_left, controls_right = st.columns([1, 3.6], vertical_alignment="center")
    with controls_left:
        if st.button("新聊天", key="new_knowledge_agent_chat", use_container_width=True):
            st.session_state[session_key] = []
            st.rerun()
    with controls_right:
        st.markdown(
            f'<div class="fk-context-line">{len(files)} 份 Markdown / '
            f'{DEFAULT_KNOWLEDGE_AGENT_MODEL} / 模型自主选择上下文</div>',
            unsafe_allow_html=True,
        )

    if not api_key:
        st.warning("请从左下角的设置中配置 Gemini API key。")

    if not messages:
        st.markdown(
            """
            <div class="fk-empty">
                <h1>今天想研究什么？</h1>
                <p>直接提问，模型会自行查找需要的 Markdown。需要明确指定时，可以输入 @文件名。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.popover("查看可用的 @ 文件名"):
            if files:
                st.markdown("  \n".join(f"- `@{item.path.stem}`" for item in files))
            else:
                st.caption("还没有 Markdown 文件。请先导入或新建一份材料。")

    for message in messages:
        with st.chat_message(message["role"]):
            if message.get("is_error"):
                st.error(message["content"])
            else:
                st.markdown(message["content"])
            if message["role"] == "assistant" and message.get("elapsed_seconds"):
                st.caption(
                    f"{message.get('context_description', '模型自主选择上下文')} / "
                    f"读取 {message.get('context_char_count', 0):,} 字符 / "
                    f"{message.get('model_used', DEFAULT_KNOWLEDGE_AGENT_MODEL)} / "
                    f"{message['elapsed_seconds']:.1f} 秒"
                )

    question = st.chat_input(
        "输入问题，需要时可使用 @文件名",
        key="knowledge_agent_chat_input",
    )
    if not question:
        return

    prior_messages = list(messages)
    messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    started_at = time.perf_counter()
    with st.chat_message("assistant"):
        try:
            with st.spinner("正在选择需要读取的材料"):
                result = answer_question_with_knowledge_agent(
                    library=library,
                    question=question,
                    history_messages=prior_messages,
                    api_key=api_key,
                )
        except KnowledgeAgentError as error:
            error_message = str(error)
            st.error(error_message)
            messages.append(
                {
                    "role": "assistant",
                    "content": error_message,
                    "is_error": True,
                }
            )
            return

        elapsed_seconds = time.perf_counter() - started_at
        st.markdown(result.answer)
        st.caption(
            f"{result.context_description} / "
            f"读取 {result.context_char_count:,} 字符 / "
            f"{result.model_used} / "
            f"{elapsed_seconds:.1f} 秒"
        )
        messages.append(
            {
                "role": "assistant",
                "content": result.answer,
                "elapsed_seconds": elapsed_seconds,
                "context_description": result.context_description,
                "context_char_count": result.context_char_count,
                "model_used": result.model_used,
                "references": [
                    {
                        "filename": reference.filename,
                        "scope": reference.scope,
                        "char_count": reference.char_count,
                    }
                    for reference in result.references
                ],
            }
        )
