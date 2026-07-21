"use client";

import * as Dialog from "@radix-ui/react-dialog";
import * as DropdownMenu from "@radix-ui/react-dropdown-menu";
import * as Tooltip from "@radix-ui/react-tooltip";
import {
  ArrowUp,
  At,
  CaretDown,
  CaretRight,
  Check,
  Database,
  DotsThree,
  Eye,
  FilePlus,
  FileText,
  FloppyDisk,
  FolderSimple,
  GearSix,
  Key,
  LinkSimple,
  MagnifyingGlass,
  NotePencil,
  SidebarSimple,
  PencilSimple,
  Sparkle,
  SpinnerGap,
  UploadSimple,
  WarningCircle,
  X,
} from "@phosphor-icons/react";
import type {
  ChangeEvent,
  CSSProperties,
  KeyboardEvent as ReactKeyboardEvent,
  PointerEvent as ReactPointerEvent,
  ReactNode,
} from "react";
import { useEffect, useMemo, useRef, useState } from "react";
import { api, type ApiBacklink, type ApiFile, type ApiSettings } from "../lib/api";

type FileGroup = "sources" | "notes";

type FileRecord = {
  id: string;
  name: string;
  group: FileGroup;
  markdown: string;
  updatedAt: string;
};

type Citation = {
  fileId: string;
  section: string;
};

type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
};

function toFileRecord(file: ApiFile): FileRecord {
  return {
    id: file.id,
    name: file.name,
    group: file.group,
    markdown: file.markdown ?? "",
    updatedAt: file.updated_at ? new Date(file.updated_at).toLocaleString("zh-CN", { month: "numeric", day: "numeric" }) : "刚刚",
  };
}

function toApiFile(file: FileRecord): ApiFile {
  return {
    id: file.id,
    name: file.name,
    group: file.group,
    markdown: file.markdown,
    updated_at: new Date().toISOString(),
  };
}

const INITIAL_FILES: FileRecord[] = [
  {
    id: "resume",
    name: "马浩然-马浩然-简历_model.md",
    group: "sources",
    updatedAt: "刚刚",
    markdown: `# 马浩然的简历

## 项目经历

### 存量用户增长机会识别 | RFIF 用户分层

- 独立设计 RFIF 四维量化分层框架。
- 运用 Python 和 Pandas 处理 10W+ 级电商行为数据。

### 经管科研智能体

- 梳理经管科研全流程，识别 AI 介入点。
- 文献获取效率提升约 20 倍。

### AI 知识管理系统

围绕“知识复利”和“个人上下文”两个问题设计。

- 设计知识循环和计划循环。
- 将文件结构、协作边界、断点维护和收尾机制写入规则。
- 沉淀 tree 和 vault-ingest 等自定义 Skill。`,
  },
  {
    id: "raw-rag",
    name: "原材料_RAG与上下文工程.md",
    group: "sources",
    updatedAt: "昨天",
    markdown: `# RAG 与上下文工程原材料

## 问题

当用户的问题很广泛时，系统不能把整个知识库一次性塞进上下文。

## 基本过程

1. 把材料拆成可以检索的块。
2. 根据问题找到候选内容。
3. 对候选内容排序。
4. 把真正有用的上下文交给模型。`,
  },
  {
    id: "readme",
    name: "README_知识系统说明.md",
    group: "sources",
    updatedAt: "2 天前",
    markdown: `# Frank Knowledge System

这是一个把原始材料转成 Markdown，并让 AI 基于材料聊天、让用户继续写作的个人知识工作台。

## 原则

AI 只辅助，判断归人。`,
  },
  {
    id: "prd",
    name: "AI总结_前端重构PRD.md",
    group: "notes",
    updatedAt: "刚刚",
    markdown: `# Frank Knowledge System 前端重构 PRD

## 产品目标

把原始资料、AI 对话和个人写作放进一个连续工作台。

## 核心布局

- 左侧：GitHub 风格文件树。
- 中间：Claude 风格聊天。
- 右侧：Markdown 编辑与预览。

## MVP 验收

1. 文件可以打开和编辑。
2. AI 可以基于知识库回答。
3. 回答引用可以回到原文。`,
  },
  {
    id: "rag",
    name: "个人总结_RAG与上下文选择.md",
    group: "notes",
    updatedAt: "昨天",
    markdown: `# RAG 与上下文选择

## 当前判断

默认由系统自动检索相关材料，用户需要明确控制时再用 @ 指定文件。

## 两条路径

- 自动检索：问题 → 候选片段 → 相关性排序 → 交给模型回答。
- 主动指定：用户 @ 文件 → 本轮强制加入上下文。

> 自动检索是默认，手动指定是控制权。`,
  },
  {
    id: "python",
    name: "个人总结_Python学习进度.md",
    group: "notes",
    updatedAt: "3 天前",
    markdown: `# Python 学习进度

## 已经过关

- 变量、类型、list、dict
- if、for、函数、模块
- 文件、JSON、CSV
- API key、SDK、client、response
- try / except

## 接下来

围绕真实产品继续学习：接口设计、数据持久化、RAG、前后端联调和评估。`,
  },
];

const STARTER_QUESTIONS = [
  "我的知识管理系统主要解决哪两个问题？",
  "结合我的简历，概括三个最有说服力的项目。",
  "把当前产品的 MVP 边界讲清楚。",
  "我最近学 Python 到哪一步了？",
];

function IconButton({
  label,
  children,
  onClick,
  pressed,
  disabled,
  className = "",
}: {
  label: string;
  children: ReactNode;
  onClick?: () => void;
  pressed?: boolean;
  disabled?: boolean;
  className?: string;
}) {
  return (
    <Tooltip.Root>
      <Tooltip.Trigger asChild>
        <button
          className={`icon-button ${className}`}
          type="button"
          aria-label={label}
          aria-pressed={pressed}
          disabled={disabled}
          onClick={onClick}
        >
          {children}
        </button>
      </Tooltip.Trigger>
      <Tooltip.Portal>
        <Tooltip.Content className="tooltip-content" sideOffset={7}>
          {label}
          <Tooltip.Arrow className="tooltip-arrow" />
        </Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  );
}

const WIKI_LINK_PATTERN = /\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|([^\]]+))?\]\]/g;

function noteKey(value: string) {
  return value.trim().split("/").at(-1)?.replace(/\.md$/i, "").toLowerCase() ?? "";
}

function renderInlineWikiLinks(
  text: string,
  files: FileRecord[],
  onOpenFile: (fileId: string) => void,
) {
  const nodes: ReactNode[] = [];
  let cursor = 0;

  for (const match of text.matchAll(WIKI_LINK_PATTERN)) {
    const index = match.index ?? 0;
    if (index > cursor) nodes.push(text.slice(cursor, index));
    const target = match[1].trim();
    const label = match[2]?.trim() || target;
    const linkedFile = files.find((file) => noteKey(file.name) === noteKey(target));
    nodes.push(
      <button
        className={`wiki-link${linkedFile ? "" : " missing"}`}
        type="button"
        key={`${index}-${match[0]}`}
        onClick={() => linkedFile && onOpenFile(linkedFile.id)}
        disabled={!linkedFile}
        title={linkedFile ? `打开 ${linkedFile.name}` : `未找到 ${target}.md`}
      >
        {label}
      </button>,
    );
    cursor = index + match[0].length;
  }
  if (cursor < text.length) nodes.push(text.slice(cursor));
  return nodes.length ? nodes : [text];
}

function MarkdownPreview({
  markdown,
  files,
  onOpenFile,
}: {
  markdown: string;
  files: FileRecord[];
  onOpenFile: (fileId: string) => void;
}) {
  const nodes: ReactNode[] = [];
  const inline = (text: string) => renderInlineWikiLinks(text, files, onOpenFile);

  markdown.split("\n").forEach((line, index) => {
    const key = `${index}-${line.slice(0, 12)}`;
    if (!line.trim()) {
      nodes.push(<div className="markdown-gap" key={key} />);
    } else if (line.startsWith("### ")) {
      nodes.push(<h3 key={key}>{inline(line.slice(4))}</h3>);
    } else if (line.startsWith("## ")) {
      nodes.push(<h2 key={key}>{inline(line.slice(3))}</h2>);
    } else if (line.startsWith("# ")) {
      nodes.push(<h1 key={key}>{inline(line.slice(2))}</h1>);
    } else if (line.startsWith("- ")) {
      nodes.push(
        <div className="markdown-list-item" key={key}>
          <span aria-hidden="true" />
          <p>{inline(line.slice(2))}</p>
        </div>,
      );
    } else if (line.startsWith("> ")) {
      nodes.push(<blockquote key={key}>{inline(line.slice(2))}</blockquote>);
    } else if (/^\d+\. /.test(line)) {
      nodes.push(<p className="markdown-numbered" key={key}>{inline(line)}</p>);
    } else {
      nodes.push(<p key={key}>{inline(line)}</p>);
    }
  });

  return <div className="markdown-preview">{nodes}</div>;
}

function SettingsDialog() {
  const [open, setOpen] = useState(false);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [apiKey, setApiKey] = useState("");
  const [settings, setSettings] = useState<ApiSettings | null>(null);
  const [settingsError, setSettingsError] = useState<string | null>(null);

  useEffect(() => {
    api.getSettings()
      .then((currentSettings) => {
        setSettings(currentSettings);
        if (!currentSettings.gemini_configured) setOpen(true);
      })
      .catch((reason: Error) => setSettingsError(reason.message));
  }, []);

  async function saveSettings() {
    if (!apiKey.trim()) return;
    setSaving(true);
    setSaved(false);
    setSettingsError(null);
    try {
      await api.saveApiKey(apiKey.trim());
      setApiKey("");
      setSaved(true);
      setSettings((current) => current ? { ...current, gemini_configured: true, api_key_source: "本机私密配置" } : current);
    } catch (reason) {
      setSettingsError(reason instanceof Error ? reason.message : "设置保存失败。" );
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger asChild>
        <button className="settings-trigger" type="button">
          <GearSix size={17} weight="regular" />
          <span>{settings?.gemini_configured ? "模型与设置" : "连接 Gemini"}</span>
          <span
            className={`connection-dot${settings?.gemini_configured ? "" : " disconnected"}`}
            aria-label={settings?.gemini_configured ? "Gemini 已连接" : "Gemini 未连接"}
          />
        </button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="dialog-overlay" />
        <Dialog.Content className="settings-dialog">
          <div className="dialog-heading">
            <div>
              <Dialog.Title>模型与设置</Dialog.Title>
              <Dialog.Description>
                每位使用者需要填写自己的 Gemini API key。它只由本机 Python 后端保存，前端不会回显完整密钥。
              </Dialog.Description>
            </div>
            <Dialog.Close asChild>
              <IconButton label="关闭设置">
                <X size={17} />
              </IconButton>
            </Dialog.Close>
          </div>

          <div className="connection-status">
            <div className="status-icon">{settings?.gemini_configured ? <Check size={16} weight="bold" /> : <WarningCircle size={16} />}</div>
            <div>
              <strong>{settings?.gemini_configured ? "Gemini API 已连接" : "Gemini API 尚未连接"}</strong>
              <span>{settings?.api_key_source || "请在下方保存 API key"}</span>
            </div>
          </div>

          <label className="field-label">
            <span>模型服务</span>
            <input value="Google Gemini" readOnly />
          </label>
          <label className="field-label">
            <span>当前模型</span>
            <input value={settings?.chat_model ?? "正在读取后端设置…"} readOnly />
          </label>
          <label className="field-label">
            <span>{settings?.gemini_configured ? "更换 API key" : "Gemini API key"}</span>
            <div className="key-field">
              <Key size={16} />
              <input
                value={apiKey}
                onChange={(event) => setApiKey(event.target.value)}
                type="password"
                autoComplete="off"
                placeholder={settings?.gemini_configured ? "输入新 key 后覆盖后台配置" : "粘贴你自己的 Gemini API key"}
              />
            </div>
          </label>

          {saved ? <p className="settings-saved"><Check size={14} />设置已保存</p> : null}
          {settingsError ? <p className="settings-saved"><WarningCircle size={14} />{settingsError}</p> : null}

          <div className="dialog-actions">
            <Dialog.Close asChild><button className="button secondary" type="button">取消</button></Dialog.Close>
            <button className="button primary" type="button" onClick={saveSettings} disabled={!apiKey.trim() || saving}>
              {saving ? "保存中…" : "保存设置"}
            </button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function KnowledgeWorkbench() {
  const [files, setFiles] = useState<FileRecord[]>([]);
  const [search, setSearch] = useState("");
  const [collapsed, setCollapsed] = useState<Record<FileGroup, boolean>>({ sources: false, notes: false });
  const [leftOpen, setLeftOpen] = useState(true);
  const [rightOpen, setRightOpen] = useState(true);
  const [mobilePanel, setMobilePanel] = useState<"left" | "right" | null>(null);
  const [activeFileId, setActiveFileId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [docMode, setDocMode] = useState<"edit" | "preview">("edit");
  const [saveStatus, setSaveStatus] = useState<"saved" | "dirty" | "saving">("saved");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mentionOpen, setMentionOpen] = useState(false);
  const [mentionedFileId, setMentionedFileId] = useState<string | null>(null);
  const [chatTitle, setChatTitle] = useState("知识系统前端设计");
  const [backlinks, setBacklinks] = useState<ApiBacklink[]>([]);
  const [backlinksLoading, setBacklinksLoading] = useState(false);

  const rootRef = useRef<HTMLDivElement>(null);
  const uploadRef = useRef<HTMLInputElement>(null);
  const chatScrollRef = useRef<HTMLDivElement>(null);
  const shouldAutoScrollRef = useRef(true);
  const backlinkRequestRef = useRef<string | null>(null);

  const activeFile = files.find((file) => file.id === activeFileId) ?? null;
  const mentionedFile = files.find((file) => file.id === mentionedFileId) ?? null;
  const filteredFiles = useMemo(
    () => files.filter((file) => file.name.toLowerCase().includes(search.trim().toLowerCase())),
    [files, search],
  );

  useEffect(() => {
    const beforeUnload = (event: BeforeUnloadEvent) => {
      if (saveStatus !== "dirty") return;
      event.preventDefault();
    };
    window.addEventListener("beforeunload", beforeUnload);
    return () => window.removeEventListener("beforeunload", beforeUnload);
  }, [saveStatus]);

  useEffect(() => {
    api.listFiles()
      .then(({ files: loadedFiles }) => setFiles(loadedFiles.map(toFileRecord)))
      .catch((reason: Error) => {
        setFiles(INITIAL_FILES);
        setError(`Python 后端尚未连接，当前显示演示数据：${reason.message}`);
      });
  }, []);

  useEffect(() => {
    const container = chatScrollRef.current;
    if (!container || !shouldAutoScrollRef.current) return;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.requestAnimationFrame(() => {
      container.scrollTo({
        top: container.scrollHeight,
        behavior: reducedMotion ? "auto" : "smooth",
      });
    });
  }, [messages, loading]);

  async function loadBacklinks(file: FileRecord | ApiFile) {
    backlinkRequestRef.current = file.id;
    setBacklinksLoading(true);
    setBacklinks([]);
    try {
      const result = await api.getBacklinks(file);
      if (backlinkRequestRef.current === file.id) setBacklinks(result.backlinks);
    } catch (reason) {
      if (backlinkRequestRef.current === file.id) {
        setError(reason instanceof Error ? reason.message : "反向链接读取失败。" );
      }
    } finally {
      if (backlinkRequestRef.current === file.id) setBacklinksLoading(false);
    }
  }

  function allowDocumentChange() {
    if (saveStatus !== "dirty") return true;
    return window.confirm("当前文档还有未保存修改。确定放弃这些修改吗？");
  }

  async function openFile(fileId: string) {
    const next = files.find((file) => file.id === fileId);
    if (!next) return;
    if (fileId === activeFileId) {
      setRightOpen(true);
      setMobilePanel("right");
      void loadBacklinks(next);
      return;
    }
    if (!allowDocumentChange()) return;
    setActiveFileId(fileId);
    setDraft(next.markdown);
    setSaveStatus("saved");
    setRightOpen(true);
    setMobilePanel("right");
    try {
      const loaded = await api.readFile({ group: next.group, name: next.name });
      setFiles((current) => current.map((file) => file.id === fileId ? toFileRecord(loaded) : file));
      setDraft(loaded.markdown ?? "");
      void loadBacklinks(loaded);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "文件读取失败。" );
    }
  }

  function closeDocument() {
    if (!allowDocumentChange()) return;
    setActiveFileId(null);
    setDraft("");
    setSaveStatus("saved");
    setMobilePanel(null);
    backlinkRequestRef.current = null;
    setBacklinks([]);
  }

  async function createFile() {
    if (!allowDocumentChange()) return;
    const title = window.prompt("给这个 Markdown 起一个标题：", "未命名笔记");
    if (!title?.trim()) return;
    try {
      const created = toFileRecord(await api.createFile(title.trim()));
      setFiles((current) => [created, ...current]);
      setActiveFileId(created.id);
      setDraft(created.markdown);
      setSaveStatus("saved");
      setRightOpen(true);
      setMobilePanel("right");
      setDocMode("edit");
      void loadBacklinks(created);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "新建 Markdown 失败。" );
    }
  }

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const uploaded = event.target.files?.[0];
    if (!uploaded) return;
    setLoading(true);
    setError(null);
    try {
      const converted = toFileRecord(await api.uploadPdf(uploaded));
      setFiles((current) => [converted, ...current.filter((file) => file.id !== converted.id)]);
      setActiveFileId(converted.id);
      setDraft(converted.markdown);
      setSaveStatus("saved");
      setRightOpen(true);
      setMobilePanel("right");
      void loadBacklinks(converted);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "PDF 转换失败。" );
    } finally {
      setLoading(false);
      event.target.value = "";
    }
  }

  async function saveDocument() {
    if (!activeFile || saveStatus !== "dirty") return;
    setSaveStatus("saving");
    try {
      const savedFile = toFileRecord(await api.saveFile(toApiFile(activeFile), draft));
      setFiles((current) => current.map((file) => (
        file.id === activeFile.id ? savedFile : file
      )));
      setSaveStatus("saved");
    } catch (reason) {
      setSaveStatus("dirty");
      setError(reason instanceof Error ? reason.message : "保存失败。" );
    }
  }

  function selectMention(fileId: string) {
    const file = files.find((item) => item.id === fileId);
    if (!file) return;
    setMentionedFileId(fileId);
    setMentionOpen(false);
    setQuestion((current) => current.replace(/@[^\s]*$/, "").trimStart());
  }

  async function submitQuestion(forcedQuestion?: string) {
    const value = (forcedQuestion ?? question).trim();
    if (!value || loading) return;
    shouldAutoScrollRef.current = true;
    const userMessage: ChatMessage = {
      id: `user-${messages.length}`,
      role: "user",
      content: mentionedFile ? `${value}  @${mentionedFile.name}` : value,
    };
    setMessages((current) => [...current, userMessage]);
    setQuestion("");
    setMentionOpen(false);
    setLoading(true);
    setError(null);
    if (messages.length === 0) setChatTitle(value.slice(0, 18));

    try {
      const history = [...messages, userMessage].map(({ role, content }) => ({ role, content }));
      const result = await api.chat(userMessage.content, history.slice(0, -1));
      setLoading(false);
      setMentionedFileId(null);
      const answer: ChatMessage = {
        id: `assistant-${messages.length + 1}`,
        role: "assistant",
        content: result.answer,
        citations: result.references.map((reference) => ({ fileId: reference.file_id, section: reference.scope })),
      };
      setMessages((current) => [...current, answer]);
    } catch (reason) {
      setLoading(false);
      setError(reason instanceof Error ? reason.message : "本次知识库问答失败。" );
    }
  }

  function resetChat() {
    shouldAutoScrollRef.current = true;
    setMessages([]);
    setLoading(false);
    setError(null);
    setQuestion("");
    setMentionedFileId(null);
    setChatTitle("新对话");
  }

  function togglePanel(side: "left" | "right") {
    if (window.matchMedia("(max-width: 900px)").matches) {
      setMobilePanel((current) => (current === side ? null : side));
      return;
    }
    if (side === "left") setLeftOpen((current) => !current);
    else setRightOpen((current) => !current);
  }

  function startResize(side: "left" | "right", event: ReactPointerEvent<HTMLDivElement>) {
    if (!rootRef.current) return;
    const separator = event.currentTarget;
    const rootNode = rootRef.current;
    const startX = event.clientX;
    const currentValue = Number.parseFloat(
      getComputedStyle(rootNode).getPropertyValue(side === "left" ? "--left-width" : "--right-width"),
    );
    separator.setPointerCapture(event.pointerId);
    separator.dataset.dragging = "true";

    const onMove = (moveEvent: PointerEvent) => {
      const delta = moveEvent.clientX - startX;
      const next = side === "left" ? currentValue + delta : currentValue - delta;
      rootNode.style.setProperty(
        side === "left" ? "--left-width" : "--right-width",
        `${Math.max(220, Math.min(560, next))}px`,
      );
    };
    const onUp = () => {
      separator.dataset.dragging = "false";
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
  }

  function resizeWithKeyboard(side: "left" | "right", event: ReactKeyboardEvent<HTMLDivElement>) {
    if (!rootRef.current || !["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    const property = side === "left" ? "--left-width" : "--right-width";
    const current = Number.parseFloat(getComputedStyle(rootRef.current).getPropertyValue(property));
    const direction = event.key === "ArrowRight" ? 1 : -1;
    const delta = side === "left" ? direction * 12 : direction * -12;
    rootRef.current.style.setProperty(property, `${Math.max(220, Math.min(560, current + delta))}px`);
  }

  function renderFileGroup(group: FileGroup, title: string) {
    const groupFiles = filteredFiles.filter((file) => file.group === group);
    if (!groupFiles.length) return null;
    return (
      <section className="file-section" key={group}>
        <button
          className="section-toggle"
          type="button"
          onClick={() => setCollapsed((current) => ({ ...current, [group]: !current[group] }))}
          aria-expanded={!collapsed[group]}
        >
          {collapsed[group] ? <CaretRight size={13} /> : <CaretDown size={13} />}
          <FolderSimple size={15} />
          <span>{title}</span>
          <small>{groupFiles.length}</small>
        </button>
        {!collapsed[group] ? (
          <div className="file-list">
            {groupFiles.map((file) => (
              <button
                className="file-row"
                type="button"
                key={file.id}
                data-active={activeFileId === file.id}
                onClick={() => openFile(file.id)}
              >
                <FileText size={16} />
                <span>{file.name}</span>
              </button>
            ))}
          </div>
        ) : null}
      </section>
    );
  }

  const rootStyle = {
    "--left-width": "276px",
    "--right-width": "430px",
  } as CSSProperties;

  return (
    <Tooltip.Provider delayDuration={450}>
      <div
        className="workbench"
        ref={rootRef}
        style={rootStyle}
        data-left={leftOpen ? "open" : "closed"}
        data-right={rightOpen ? "open" : "closed"}
        data-mobile-panel={mobilePanel ?? "center"}
      >
        <header className="topbar">
          <div className="topbar-group">
            <IconButton label="打开或隐藏文件栏" onClick={() => togglePanel("left")} pressed={leftOpen}>
              <SidebarSimple size={18} />
            </IconButton>
            <IconButton label="新建对话" onClick={resetChat}>
              <NotePencil size={18} />
            </IconButton>
          </div>

          <div className="current-context" aria-label="当前工作区">
            <span>当前对话</span>
            <strong>{chatTitle}</strong>
            <i aria-hidden="true" />
            <span>当前文档</span>
            <strong>{activeFile?.name ?? "尚未打开文档"}</strong>
          </div>

          <div className="topbar-group end">
            <IconButton label="打开或隐藏文档栏" onClick={() => togglePanel("right")} pressed={rightOpen}>
              <SidebarSimple className="mirror-icon" size={18} />
            </IconButton>
            <DropdownMenu.Root>
              <DropdownMenu.Trigger asChild>
                <button className="icon-button" type="button" aria-label="更多操作">
                  <DotsThree size={20} weight="bold" />
                </button>
              </DropdownMenu.Trigger>
              <DropdownMenu.Portal>
                <DropdownMenu.Content className="dropdown-content" align="end" sideOffset={7}>
                  <DropdownMenu.Item className="dropdown-item" onSelect={resetChat}>
                    <NotePencil size={16} />新建对话
                  </DropdownMenu.Item>
                  <DropdownMenu.Item className="dropdown-item" onSelect={() => {
                    setMessages([]);
                    setError("本次检索没有完成。请检查模型连接，或缩小问题范围后重试。");
                  }}>
                    <WarningCircle size={16} />预览错误状态
                  </DropdownMenu.Item>
                </DropdownMenu.Content>
              </DropdownMenu.Portal>
            </DropdownMenu.Root>
          </div>
        </header>

        <main className="workspace-grid">
          <aside className="file-panel" aria-label="知识文件">
            <div className="file-panel-header">
              <div className="brand-row">
                <div className="brand-lockup">
                  <span className="brand-mark">F</span>
                  <div><strong>Frank Knowledge</strong><small>个人知识工作台</small></div>
                </div>
                <div className="compact-actions">
                  <IconButton label="新建 Markdown" onClick={createFile}><FilePlus size={17} /></IconButton>
                  <IconButton label="导入材料" onClick={() => uploadRef.current?.click()}><UploadSimple size={17} /></IconButton>
                  <input ref={uploadRef} className="visually-hidden" type="file" accept="application/pdf,.pdf" onChange={handleUpload} />
                </div>
              </div>
              <label className="search-field">
                <MagnifyingGlass size={15} />
                <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="搜索 Markdown" />
              </label>
            </div>

            <nav className="file-tree" aria-label="文件树">
              {renderFileGroup("sources", "原材料")}
              {renderFileGroup("notes", "我的知识")}
              {!filteredFiles.length ? (
                <div className="file-empty">
                  <FileText size={22} />
                  <strong>没有匹配文件</strong>
                  <span>换一个关键词，或者新建 Markdown。</span>
                </div>
              ) : null}
            </nav>

            <div className="file-panel-footer"><SettingsDialog /></div>
          </aside>

          <div
            className="panel-resizer left-resizer"
            role="separator"
            aria-label="调整文件栏宽度"
            aria-orientation="vertical"
            tabIndex={0}
            onPointerDown={(event) => startResize("left", event)}
            onKeyDown={(event) => resizeWithKeyboard("left", event)}
          />

          <section className="chat-panel" aria-label="AI 对话">
            <div
              className="chat-scroll"
              ref={chatScrollRef}
              onScroll={(event) => {
                const element = event.currentTarget;
                const distanceFromBottom = element.scrollHeight - element.scrollTop - element.clientHeight;
                shouldAutoScrollRef.current = distanceFromBottom < 96;
              }}
            >
              {!messages.length && !loading ? (
                <div className="chat-empty">
                  <span className="welcome-mark"><Sparkle size={20} weight="fill" /></span>
                  <h1>今天想研究什么？</h1>
                  <p>直接提问，系统会从知识库里寻找相关材料。需要明确控制时，也可以用 @ 指定文件。</p>
                  <div className="starter-questions">
                    {STARTER_QUESTIONS.map((item) => (
                      <button type="button" key={item} onClick={() => submitQuestion(item)}>{item}</button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="message-thread">
                  {messages.map((message) => (
                    <article className={`message ${message.role}`} key={message.id}>
                      <div className="message-meta">
                        <span className="message-avatar">{message.role === "user" ? "你" : "F"}</span>
                        <strong>{message.role === "user" ? "你" : "Frank Knowledge"}</strong>
                      </div>
                      <p className="message-content">{message.content}</p>
                      {message.citations?.length ? (
                        <div className="citations" aria-label="回答来源">
                          {message.citations.map((citation) => {
                            const citedFile = files.find((file) => file.id === citation.fileId);
                            if (!citedFile) return null;
                            return (
                              <button type="button" key={`${message.id}-${citation.fileId}`} onClick={() => openFile(citation.fileId)}>
                                <FileText size={14} />
                                <span>{citedFile.name}</span>
                                <small>{citation.section}</small>
                              </button>
                            );
                          })}
                        </div>
                      ) : null}
                    </article>
                  ))}
                  {loading ? (
                    <article className="message assistant loading-message" aria-label="正在检索知识库">
                      <div className="message-meta"><span className="message-avatar">F</span><strong>正在检索知识库</strong></div>
                      <div className="skeleton-lines"><span /><span /><span /></div>
                    </article>
                  ) : null}
                </div>
              )}
            </div>

            <div className="composer-area">
              {error ? (
                <div className="chat-error" role="alert">
                  <WarningCircle size={17} />
                  <span>{error}</span>
                  <button type="button" onClick={() => setError(null)} aria-label="关闭错误提示"><X size={15} /></button>
                </div>
              ) : null}

              <div className="composer-shell">
                {mentionOpen ? (
                  <div className="mention-menu" role="listbox" aria-label="选择上下文文件">
                    <div className="mention-heading"><At size={14} />添加到本轮上下文</div>
                    {files.slice(0, 6).map((file) => (
                      <button type="button" role="option" aria-selected={mentionedFileId === file.id} key={file.id} onClick={() => selectMention(file.id)}>
                        <FileText size={15} /><span>{file.name}</span>
                      </button>
                    ))}
                  </div>
                ) : null}
                <div className="composer">
                  {mentionedFile ? (
                    <div className="selected-context">
                      <FileText size={13} /><span>{mentionedFile.name}</span>
                      <button type="button" onClick={() => setMentionedFileId(null)} aria-label="移除指定文件"><X size={12} /></button>
                    </div>
                  ) : null}
                  <textarea
                    value={question}
                    rows={2}
                    placeholder="询问你的知识库，输入 @ 选择文件……"
                    onChange={(event) => {
                      setQuestion(event.target.value);
                      setMentionOpen(/@[^\s]*$/.test(event.target.value));
                    }}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        submitQuestion();
                      }
                    }}
                  />
                  <div className="composer-footer">
                    <div className="composer-tools">
                      <IconButton label="指定文件上下文" onClick={() => setMentionOpen((current) => !current)} pressed={mentionOpen}>
                        <At size={17} />
                      </IconButton>
                      <span className="retrieval-status"><Database size={14} />自动检索已开启</span>
                    </div>
                    <button className="send-button" type="button" onClick={() => submitQuestion()} disabled={!question.trim() || loading} aria-label="发送消息">
                      <ArrowUp size={17} weight="bold" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <div
            className="panel-resizer right-resizer"
            role="separator"
            aria-label="调整文档栏宽度"
            aria-orientation="vertical"
            tabIndex={0}
            onPointerDown={(event) => startResize("right", event)}
            onKeyDown={(event) => resizeWithKeyboard("right", event)}
          />

          <aside className="document-panel" aria-label="Markdown 文档">
            <div className="document-header">
              <div className="document-title">
                <strong>{activeFile?.name ?? "尚未打开文档"}</strong>
                <span data-status={saveStatus}>
                  {!activeFile
                    ? "从文件或回答来源打开"
                    : saveStatus === "dirty"
                      ? "未保存"
                      : saveStatus === "saving"
                        ? "保存中…"
                        : `已保存 · ${activeFile.updatedAt}`}
                </span>
              </div>
              <div className="document-actions">
                <button className="save-button" type="button" onClick={saveDocument} disabled={!activeFile || saveStatus !== "dirty"}>
                  {saveStatus === "saving" ? <SpinnerGap className="spin" size={15} /> : <FloppyDisk size={15} />}
                  保存
                </button>
                <IconButton label="关闭文档" onClick={closeDocument} disabled={!activeFile}><X size={17} /></IconButton>
              </div>
            </div>

            {activeFile ? (
              <>
                <div className="document-tabs" role="tablist" aria-label="Markdown 模式">
                  <button type="button" role="tab" aria-selected={docMode === "edit"} onClick={() => setDocMode("edit")}>
                    <PencilSimple size={14} />编辑
                  </button>
                  <button type="button" role="tab" aria-selected={docMode === "preview"} onClick={() => setDocMode("preview")}>
                    <Eye size={14} />预览
                  </button>
                </div>
                {docMode === "edit" ? (
                  <textarea
                    className="markdown-editor"
                    value={draft}
                    spellCheck={false}
                    onChange={(event) => {
                      setDraft(event.target.value);
                      setSaveStatus("dirty");
                    }}
                    aria-label="Markdown 编辑器"
                  />
                ) : (
                  <MarkdownPreview markdown={draft} files={files} onOpenFile={openFile} />
                )}
                <section className="backlinks-panel" aria-label="反向链接">
                  <div className="backlinks-heading">
                    <span><LinkSimple size={14} />反向链接</span>
                    <small>{backlinksLoading ? "读取中" : backlinks.length}</small>
                  </div>
                  {backlinksLoading ? (
                    <p className="backlinks-empty">正在查找提到当前笔记的文件…</p>
                  ) : backlinks.length ? (
                    <div className="backlinks-list">
                      {backlinks.map((backlink) => (
                        <button type="button" key={backlink.id} onClick={() => openFile(backlink.id)}>
                          <FileText size={13} />
                          <span>{backlink.name}</span>
                          <small>{backlink.count} 处</small>
                        </button>
                      ))}
                    </div>
                  ) : (
                    <p className="backlinks-empty">暂无其他笔记链接到这里。</p>
                  )}
                </section>
              </>
            ) : (
              <div className="document-empty">
                <FileText size={26} />
                <strong>打开一份 Markdown</strong>
                <p>点击左侧文件，或点击回答下方的来源，即可在这里阅读、编辑和预览。</p>
              </div>
            )}
          </aside>
        </main>
      </div>
    </Tooltip.Provider>
  );
}
