from pathlib import Path

import streamlit as st

from knowledge_chat_ui import render_knowledge_chat
from local_settings import (
    LocalSettingsError,
    load_gemini_api_key,
    save_gemini_api_key,
)
from workspace_ui import (
    render_document_workspace,
    render_file_tree,
    render_pdf_import,
)


APP_DIR = Path(__file__).resolve().parent
SOURCES_DIR = APP_DIR / "data" / "sources"
NOTES_DIR = APP_DIR / "data" / "notes"
ORIGINALS_DIR = APP_DIR / "data" / "originals"


st.set_page_config(
    page_title="Frank Knowledge",
    page_icon="K",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --fk-bg: #faf9f7;
        --fk-sidebar: #f3f2ef;
        --fk-surface: #ffffff;
        --fk-text: #292927;
        --fk-muted: #73716d;
        --fk-border: #dedbd5;
        --fk-accent: #c7613f;
        --fk-accent-soft: #f4e8e2;
        --fk-radius: 14px;
    }
    .stApp,
    [data-testid="stAppViewContainer"] {
        background: var(--fk-bg);
        color: var(--fk-text);
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stMainBlockContainer"] {
        max-width: none;
        padding: 0.7rem 1.4rem 1.4rem;
    }
    [data-testid="stSidebar"] {
        min-width: 280px;
        max-width: 310px;
        background: var(--fk-sidebar);
        border-right: 1px solid var(--fk-border);
    }
    [data-testid="stSidebarUserContent"] {
        padding-top: 1rem;
        padding-bottom: 5.2rem;
    }
    [data-testid="stSidebarUserContent"] > div:first-child {
        min-height: calc(100dvh - 2rem);
        display: flex;
        flex-direction: column;
    }
    [data-testid="stSidebar"] .stButton button {
        justify-content: flex-start;
        text-align: left;
        border-radius: 10px;
        min-height: 2.35rem;
    }
    .st-key-sidebar_settings {
        position: fixed;
        bottom: 0;
        left: 0;
        width: 299px;
        z-index: 3;
        padding: 0.7rem 1.1rem 0.65rem;
        background: var(--fk-sidebar);
        border-top: 1px solid var(--fk-border);
    }
    [data-testid="stToolbar"] {
        display: none;
    }
    .st-key-topbar {
        min-height: 3.2rem;
        margin-top: 2.35rem;
        padding-bottom: 0.55rem;
        border-bottom: 1px solid var(--fk-border);
    }
    .st-key-chat_shell {
        width: min(820px, 100%);
        margin: 0 auto;
        padding: 1.2rem 0 0;
    }
    .st-key-chat_pane {
        min-width: 0;
        padding: 0.85rem 1.25rem 0.3rem;
    }
    .st-key-document_pane {
        min-width: 0;
        height: calc(100dvh - 5.2rem);
        overflow-y: auto;
        padding: 0.85rem 1rem 1rem;
        background: var(--fk-surface);
        border-left: 1px solid var(--fk-border);
    }
    .fk-brand {
        font-size: 1rem;
        font-weight: 650;
        letter-spacing: -0.015em;
        padding: 0.25rem 0 0.1rem;
    }
    .fk-brand-subtitle {
        color: var(--fk-muted);
        font-size: 0.82rem;
        margin-bottom: 0.9rem;
    }
    .fk-empty {
        padding: 16vh 0 1.3rem;
        text-align: center;
    }
    .fk-empty h1 {
        margin: 0;
        color: var(--fk-text);
        font-size: clamp(1.8rem, 4vw, 2.65rem);
        font-weight: 500;
        letter-spacing: -0.045em;
    }
    .fk-empty p {
        margin: 0.7rem auto 0;
        max-width: 38rem;
        color: var(--fk-muted);
        line-height: 1.55;
    }
    .fk-context-line {
        color: var(--fk-muted);
        font-size: 0.82rem;
    }
    [data-testid="stChatInput"] {
        border: 1px solid var(--fk-border);
        border-radius: 18px;
        background: var(--fk-surface);
        box-shadow: 0 10px 32px rgba(54, 48, 42, 0.06);
    }
    [data-testid="stChatInput"] textarea {
        min-height: 5.2rem;
    }
    [data-testid="stTextArea"] textarea,
    [data-testid="stTextInput"] input {
        border-radius: 10px;
        border-color: var(--fk-border);
    }
    [data-testid="stTextArea"] textarea {
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        line-height: 1.55;
    }
    div[data-baseweb="tab-list"] {
        gap: 0.25rem;
    }
    button[data-baseweb="tab"] {
        color: var(--fk-muted);
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--fk-accent);
    }
    .stButton button[kind="primary"] {
        background: var(--fk-accent);
        border-color: var(--fk-accent);
        color: #fffaf7;
    }
    .stButton button:active {
        transform: translateY(1px);
    }
    [data-testid="stAlert"] {
        border-radius: var(--fk-radius);
    }
    @media (max-width: 900px) {
        [data-testid="stMainBlockContainer"] {
            padding-left: 0.8rem;
            padding-right: 0.8rem;
        }
        .st-key-document_pane {
            height: auto;
            border-left: 0;
            border-top: 1px solid var(--fk-border);
        }
        .fk-empty {
            padding-top: 8vh;
        }
    }
    @media (prefers-reduced-motion: reduce) {
        * {
            scroll-behavior: auto !important;
            transition: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.session_state.setdefault("document_panel_open", False)

try:
    gemini_api_key, api_key_source = load_gemini_api_key()
except LocalSettingsError as error:
    gemini_api_key, api_key_source = "", ""
    st.sidebar.error(str(error))

st.sidebar.markdown(
    '<div class="fk-brand">Frank Knowledge</div>'
    '<div class="fk-brand-subtitle">文件、对话和文档</div>',
    unsafe_allow_html=True,
)
render_file_tree(sources_dir=SOURCES_DIR, notes_dir=NOTES_DIR)
render_pdf_import(
    sources_dir=SOURCES_DIR,
    originals_dir=ORIGINALS_DIR,
    api_key=gemini_api_key,
)

with st.sidebar.container(key="sidebar_settings"):
    with st.expander("设置", expanded=not bool(gemini_api_key)):
        if gemini_api_key and not st.session_state.get("show_api_key_setup"):
            st.caption(f"Gemini 已连接，来源：{api_key_source}")
            if st.button("更换 API key", use_container_width=True):
                st.session_state["show_api_key_setup"] = True
                st.rerun()
        else:
            api_key_to_save = st.text_input(
                "Gemini API key",
                type="password",
                key="gemini_api_key_input",
                help="只保存在本机私密配置中。",
            )
            if st.button("保存 API key", type="primary", use_container_width=True):
                try:
                    save_gemini_api_key(api_key_to_save)
                except LocalSettingsError as error:
                    st.error(str(error))
                else:
                    st.session_state["show_api_key_setup"] = False
                    st.rerun()

with st.container(key="topbar"):
    brand_col, action_col = st.columns([6, 1.2], vertical_alignment="center")
    with brand_col:
        st.markdown("**Frank Knowledge**")
    with action_col:
        document_button_label = (
            "隐藏文档" if st.session_state["document_panel_open"] else "打开文档"
        )
        if st.button(document_button_label, use_container_width=True):
            st.session_state["document_panel_open"] = not st.session_state["document_panel_open"]
            st.rerun()

if st.session_state["document_panel_open"]:
    chat_column, document_column = st.columns([1.25, 1], gap=None)
    with chat_column:
        with st.container(key="chat_pane"):
            render_knowledge_chat(
                sources_dir=SOURCES_DIR,
                notes_dir=NOTES_DIR,
                api_key=gemini_api_key,
            )
    with document_column:
        with st.container(key="document_pane"):
            render_document_workspace(sources_dir=SOURCES_DIR, notes_dir=NOTES_DIR)
else:
    with st.container(key="chat_shell"):
        render_knowledge_chat(
            sources_dir=SOURCES_DIR,
            notes_dir=NOTES_DIR,
            api_key=gemini_api_key,
        )
