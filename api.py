from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from converter import (
    ConversionError,
    PdfMetadata,
    convert_pdf_to_markdown,
    save_markdown,
    save_original_pdf,
)
from knowledge_agent import (
    DEFAULT_KNOWLEDGE_AGENT_MODEL,
    KnowledgeAgentError,
    KnowledgeLibrary,
    answer_question_with_knowledge_agent,
)
from knowledge_editor import (
    KnowledgeEditorError,
    create_workspace_document,
    save_workspace_document,
)
from local_settings import (
    LocalSettingsError,
    load_gemini_api_key,
    save_gemini_api_key,
)
from model_converter import DEFAULT_MODEL, convert_pdf_to_markdown_with_model
from wiki_links import extract_wiki_link_targets, wiki_link_key


APP_DIR = Path(__file__).resolve().parent
SOURCES_DIR = APP_DIR / "data" / "sources"
NOTES_DIR = APP_DIR / "data" / "notes"
ORIGINALS_DIR = APP_DIR / "data" / "originals"
COLLECTIONS = {"sources": SOURCES_DIR, "notes": NOTES_DIR}


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    is_error: bool = False


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)
    history_messages: list[HistoryMessage] = Field(default_factory=list)
    model: str = DEFAULT_KNOWLEDGE_AGENT_MODEL


class CreateDocumentRequest(BaseModel):
    title: str = Field(min_length=1)
    body: str = "从这里开始写。"
    collection: Literal["sources", "notes"] = "notes"


class SaveDocumentRequest(BaseModel):
    markdown: str = Field(min_length=1)


class ApiKeyRequest(BaseModel):
    api_key: str = Field(min_length=1)


def create_app() -> FastAPI:
    app = FastAPI(
        title="Frank Knowledge Workbench API",
        version="0.2.0",
        description="文件、PDF 转换、知识库问答与本机设置接口。",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/files")
    def list_files(query: str = Query(default="", max_length=200)) -> dict:
        needle = query.strip().casefold()
        files = []
        for collection, root in COLLECTIONS.items():
            root.mkdir(parents=True, exist_ok=True)
            for path in sorted(root.glob("*.md"), key=lambda item: item.stat().st_mtime, reverse=True):
                if needle and needle not in path.name.casefold():
                    continue
                stat = path.stat()
                files.append(
                    {
                        "id": f"{collection}:{path.name}",
                        "name": path.name,
                        "group": collection,
                        "updated_at": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(),
                        "size": stat.st_size,
                    }
                )
        return {"files": files}

    @app.get("/api/files/{collection}/{filename}")
    def read_file(collection: str, filename: str) -> dict:
        path = _document_path(collection, filename)
        if not path.exists():
            raise HTTPException(status_code=404, detail="没有找到这个 Markdown 文件。")
        return {
            "id": f"{collection}:{path.name}",
            "name": path.name,
            "group": collection,
            "markdown": path.read_text(encoding="utf-8"),
            "updated_at": datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(),
        }

    @app.get("/api/files/{collection}/{filename}/backlinks")
    def list_backlinks(collection: str, filename: str) -> dict:
        target_path = _document_path(collection, filename)
        if not target_path.exists():
            raise HTTPException(status_code=404, detail="没有找到这个 Markdown 文件。")

        target_key = wiki_link_key(target_path.name)
        backlinks = []
        for source_collection, root in COLLECTIONS.items():
            root.mkdir(parents=True, exist_ok=True)
            for path in root.glob("*.md"):
                if path.resolve() == target_path.resolve():
                    continue
                markdown = path.read_text(encoding="utf-8")
                count = sum(
                    1
                    for link_target in extract_wiki_link_targets(markdown)
                    if wiki_link_key(link_target) == target_key
                )
                if not count:
                    continue
                stat = path.stat()
                backlinks.append(
                    {
                        "id": f"{source_collection}:{path.name}",
                        "name": path.name,
                        "group": source_collection,
                        "updated_at": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(),
                        "count": count,
                    }
                )

        backlinks.sort(key=lambda item: (-item["count"], item["name"].casefold()))
        return {"backlinks": backlinks}

    @app.post("/api/files", status_code=201)
    def create_file(request: CreateDocumentRequest) -> dict:
        try:
            path = create_workspace_document(
                title=request.title,
                body=request.body,
                target_dir=COLLECTIONS[request.collection],
                document_type="personal_knowledge" if request.collection == "notes" else "source",
            )
        except KnowledgeEditorError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return read_file(request.collection, path.name)

    @app.put("/api/files/{collection}/{filename}")
    def update_file(collection: str, filename: str, request: SaveDocumentRequest) -> dict:
        path = _document_path(collection, filename)
        if not path.exists():
            raise HTTPException(status_code=404, detail="没有找到这个 Markdown 文件。")
        try:
            save_workspace_document(
                path=path,
                markdown=request.markdown,
                allowed_dirs=(SOURCES_DIR, NOTES_DIR),
            )
        except KnowledgeEditorError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return read_file(collection, filename)

    @app.post("/api/chat")
    def chat(request: ChatRequest) -> dict:
        try:
            api_key, _ = load_gemini_api_key()
            library = KnowledgeLibrary({"sources": SOURCES_DIR, "notes": NOTES_DIR})
            result = answer_question_with_knowledge_agent(
                library=library,
                question=request.question,
                history_messages=[message.model_dump() for message in request.history_messages],
                api_key=api_key,
                model=request.model,
            )
        except (KnowledgeAgentError, LocalSettingsError) as error:
            raise HTTPException(status_code=502, detail=str(error)) from error
        file_lookup = {item.filename: item.collection for item in library.files()}
        return {
            "answer": result.answer,
            "references": [
                {
                    "file_id": f"{file_lookup.get(reference.filename, 'sources')}:{reference.filename}",
                    "filename": reference.filename,
                    "scope": reference.scope,
                    "char_count": reference.char_count,
                }
                for reference in result.references
            ],
            "model_used": result.model_used,
            "context_char_count": result.context_char_count,
            "context_description": result.context_description,
        }

    @app.post("/api/convert/pdf", status_code=201)
    async def convert_pdf(
        file: UploadFile = File(...),
        title: str = Form(default=""),
        author: str = Form(default=""),
        source: str = Form(default=""),
        conversion_method: Literal["local", "model"] = Form(default="model"),
        force_ocr: bool = Form(default=False),
        model: str = Form(default=DEFAULT_MODEL),
    ) -> dict:
        filename = Path(file.filename or "source.pdf").name
        if Path(filename).suffix.lower() != ".pdf":
            raise HTTPException(status_code=400, detail="当前只支持 PDF 文件。")
        pdf_bytes = await file.read()
        metadata = PdfMetadata(
            title=title.strip() or Path(filename).stem,
            author=author.strip(),
            source=source.strip() or filename,
        )
        try:
            if conversion_method == "model":
                api_key, _ = load_gemini_api_key()
                markdown, page_count, validation_issues = convert_pdf_to_markdown_with_model(
                    pdf_bytes=pdf_bytes,
                    filename=filename,
                    metadata=metadata,
                    model=model,
                    api_key=api_key,
                )
            else:
                markdown, page_count = convert_pdf_to_markdown(
                    pdf_bytes,
                    metadata,
                    original_filename=filename,
                    force_ocr=force_ocr,
                )
                validation_issues = []
            markdown_path = save_markdown(markdown, metadata.title, SOURCES_DIR, conversion_method)
            save_original_pdf(pdf_bytes, filename, ORIGINALS_DIR)
        except (ConversionError, LocalSettingsError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        response = read_file("sources", markdown_path.name)
        response.update({"page_count": page_count, "validation_issues": validation_issues})
        return response

    @app.get("/api/settings")
    def settings() -> dict:
        try:
            api_key, source = load_gemini_api_key()
        except LocalSettingsError as error:
            raise HTTPException(status_code=500, detail=str(error)) from error
        return {
            "gemini_configured": bool(api_key),
            "api_key_source": source,
            "chat_model": DEFAULT_KNOWLEDGE_AGENT_MODEL,
            "conversion_model": DEFAULT_MODEL,
        }

    @app.put("/api/settings/key")
    def update_api_key(request: ApiKeyRequest) -> dict:
        try:
            save_gemini_api_key(request.api_key)
        except LocalSettingsError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        return {"saved": True, "gemini_configured": True}

    return app


def _document_path(collection: str, filename: str) -> Path:
    root = COLLECTIONS.get(collection)
    if root is None:
        raise HTTPException(status_code=404, detail="未知文件夹。")
    safe_name = Path(filename).name
    if safe_name != filename or Path(safe_name).suffix.lower() != ".md":
        raise HTTPException(status_code=400, detail="文件名无效。")
    return root / safe_name


app = create_app()
