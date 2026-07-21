const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type ApiFile = {
  id: string;
  name: string;
  group: "sources" | "notes";
  markdown?: string;
  updated_at: string;
  size?: number;
};

export type ApiReference = {
  file_id: string;
  filename: string;
  scope: string;
  char_count: number;
};

export type ApiBacklink = ApiFile & {
  count: number;
};

export type ApiSettings = {
  gemini_configured: boolean;
  api_key_source: string;
  chat_model: string;
  conversion_model: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);
  if (!response.ok) {
    let message = `请求失败（${response.status}）`;
    try {
      const body = await response.json() as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Keep the status-based fallback when the server did not return JSON.
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  listFiles: () => request<{ files: ApiFile[] }>("/api/files"),
  readFile: (file: ApiFile | { group: ApiFile["group"]; name: string }) =>
    request<ApiFile>(`/api/files/${file.group}/${encodeURIComponent(file.name)}`),
  getBacklinks: (file: ApiFile | { group: ApiFile["group"]; name: string }) =>
    request<{ backlinks: ApiBacklink[] }>(
      `/api/files/${file.group}/${encodeURIComponent(file.name)}/backlinks`,
    ),
  createFile: (title: string) => request<ApiFile>("/api/files", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, collection: "notes", body: "从这里开始写。" }),
  }),
  saveFile: (file: ApiFile, markdown: string) =>
    request<ApiFile>(`/api/files/${file.group}/${encodeURIComponent(file.name)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ markdown }),
    }),
  uploadPdf: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    form.append("conversion_method", "model");
    return request<ApiFile>("/api/convert/pdf", { method: "POST", body: form });
  },
  chat: (question: string, historyMessages: Array<{ role: "user" | "assistant"; content: string }>) =>
    request<{
      answer: string;
      references: ApiReference[];
      model_used: string;
      context_description: string;
    }>("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, history_messages: historyMessages }),
    }),
  getSettings: () => request<ApiSettings>("/api/settings"),
  saveApiKey: (apiKey: string) => request<{ saved: boolean }>("/api/settings/key", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ api_key: apiKey }),
  }),
};
