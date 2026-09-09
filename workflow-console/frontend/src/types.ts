export type ConnectionState = "connecting" | "ready" | "closed" | "error";
export type RunState = "idle" | "running" | "stopping";

export interface CodexModel {
  id?: string;
  model?: string;
  displayName?: string;
  description?: string;
  isDefault?: boolean;
  inputModalities?: string[];
  [key: string]: unknown;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  attachments?: UploadedFile[];
  phase?: "commentary" | "final_answer" | null;
  streaming?: boolean;
}

export interface UploadedFile {
  id: string;
  name: string;
  path: string;
  relativePath: string;
  size: number;
  mimeType: string;
  kind: "image" | "audio" | "document";
}

export interface CodexThread {
  id: string;
  name?: string | null;
  preview: string;
  cwd: string;
  createdAt: number;
  updatedAt: number;
  recencyAt?: number | null;
  ephemeral: boolean;
  isPinned?: boolean;
  modelProvider?: string;
  status?: { type?: string; activeFlags?: string[] };
  turns?: Array<{
    id: string;
    status: string;
    items: Array<Record<string, any>>;
  }>;
}

export interface CodexEvent {
  id?: number | string;
  method: string;
  params?: Record<string, any>;
}

export interface TimelineEntry {
  id: string;
  method: string;
  title: string;
  detail?: string;
  timestamp: Date;
  tone: "neutral" | "active" | "success" | "danger";
  raw: CodexEvent;
}

export interface ApprovalRequest {
  requestId: number | string;
  method: string;
  params: Record<string, any>;
}
