import {
  Activity,
  Archive,
  Bot,
  Check,
  ChevronDown,
  CircleStop,
  Clock3,
  Code2,
  FileCode2,
  FileText,
  FolderGit2,
  GitBranch,
  History,
  Eye,
  ImageIcon,
  LoaderCircle,
  MessageSquareText,
  Music,
  Paperclip,
  PanelLeftClose,
  Pin,
  Play,
  Plus,
  RefreshCw,
  RotateCcw,
  Send,
  Settings2,
  ShieldAlert,
  Sparkles,
  TerminalSquare,
  Trash2,
  User,
  Wifi,
  WifiOff,
  X,
  XCircle,
} from "lucide-react";
import {
  ClipboardEvent as ReactClipboardEvent,
  DragEvent as ReactDragEvent,
  FormEvent,
  KeyboardEvent,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type {
  ApprovalRequest,
  ChatMessage,
  CodexEvent,
  CodexModel,
  CodexThread,
  ConnectionState,
  RunState,
  TimelineEntry,
  UploadedFile,
} from "./types";

const maxAttachments = 8;

const approvalMethods = new Set([
  "item/commandExecution/requestApproval",
  "item/fileChange/requestApproval",
  "item/permissions/requestApproval",
]);

const eventLabels: Record<string, string> = {
  "thread/started": "会话已创建",
  "turn/started": "轮次开始",
  "turn/completed": "轮次完成",
  "item/started": "任务项开始",
  "item/completed": "任务项完成",
  "item/commandExecution/outputDelta": "命令输出",
  "item/fileChange/patchUpdated": "文件补丁更新",
  "turn/diff/updated": "工作区 Diff 更新",
  "thread/tokenUsage/updated": "Token 用量更新",
  error: "Codex 错误",
  "bridge/error": "桥接错误",
  "bridge/exited": "App Server 已退出",
};

function uid(prefix: string) {
  return `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function formatBytes(size: number): string {
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / 1024 / 1024).toFixed(1)} MB`;
}

function AttachmentIcon({ kind, size = 15 }: { kind: UploadedFile["kind"]; size?: number }) {
  if (kind === "image") return <ImageIcon size={size} />;
  if (kind === "audio") return <Music size={size} />;
  return <FileText size={size} />;
}

function filePreviewUrl(attachment: UploadedFile, cwd: string): string {
  const params = new URLSearchParams({ path: attachment.path, cwd });
  return `/api/files/preview?${params.toString()}`;
}

function restoredAttachment(
  itemId: string,
  index: number,
  content: Record<string, any>,
): UploadedFile | null {
  const path = typeof content.path === "string" ? content.path : "";
  if (!path || (content.type !== "localImage" && content.type !== "localAudio")) return null;
  const name = path.split(/[\\/]/).pop() || (content.type === "localImage" ? "历史图片" : "历史音频");
  const kind = content.type === "localImage" ? "image" : "audio";
  return {
    id: `history-${itemId}-${index}`,
    name,
    path,
    relativePath: path,
    size: 0,
    mimeType: `${kind}/*`,
    kind,
  };
}

function modelId(model: CodexModel): string {
  return String(model.model ?? model.id ?? "");
}

function modelLabel(model: CodexModel): string {
  return String(model.displayName ?? model.model ?? model.id ?? "未知模型");
}

function threadTitle(thread: CodexThread): string {
  return thread.name?.trim() || thread.preview?.trim() || "未命名会话";
}

function threadTimestamp(thread: CodexThread): string {
  const seconds = thread.recencyAt ?? thread.updatedAt ?? thread.createdAt;
  return new Date(seconds * 1000).toLocaleString("zh-CN", {
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function messagesFromThread(thread?: CodexThread | null): ChatMessage[] {
  if (!thread?.turns) return [];
  const restored: ChatMessage[] = [];
  for (const turn of thread.turns) {
    for (const item of turn.items ?? []) {
      if (item.type === "userMessage") {
        const textParts: string[] = [];
        const attachments: UploadedFile[] = [];
        for (const [index, content] of (item.content ?? []).entries()) {
          if (content.type === "text" && content.text) {
            textParts.push(String(content.text));
            continue;
          }
          const attachment = restoredAttachment(item.id, index, content);
          if (attachment) {
            attachments.push(attachment);
          } else if (content.type === "image") {
            textParts.push("[远程图片]");
          } else if (content.type === "audio") {
            textParts.push("[远程音频]");
          }
        }
        const text = textParts.filter(Boolean).join("\n");
        if (text || attachments.length) restored.push({ id: item.id, role: "user", text, attachments });
      } else if (item.type === "agentMessage" && item.text) {
        restored.push({
          id: item.id,
          role: "assistant",
          text: item.text,
          phase: item.phase,
          streaming: false,
        });
      }
    }
  }
  return restored;
}

function eventTone(method: string): TimelineEntry["tone"] {
  if (method === "error" || method.startsWith("bridge/error") || method === "bridge/exited") return "danger";
  if (method === "turn/completed" || method === "item/completed") return "success";
  if (method.endsWith("/started") || method.includes("outputDelta")) return "active";
  return "neutral";
}

function eventDetail(event: CodexEvent): string | undefined {
  const params = event.params ?? {};
  const item = params.item ?? {};
  if (event.method === "item/started" || event.method === "item/completed") {
    if (item.type === "commandExecution") return item.command ?? item.commands?.join(" && ") ?? "执行命令";
    if (item.type === "fileChange") return `${item.changes?.length ?? 0} 个文件变更`;
    if (item.type === "mcpToolCall") return `${item.server ?? "MCP"} · ${item.tool ?? "tool"}`;
    return item.type;
  }
  if (event.method === "turn/completed") return params.turn?.status;
  if (event.method === "turn/diff/updated") return "已收到最新 unified diff";
  if (event.method === "error") return params.error?.message ?? params.message;
  if (event.method.startsWith("bridge/")) return params.message ?? params.text;
  return undefined;
}

function friendlyErrorMessage(message: unknown): string {
  const text = typeof message === "string" && message.trim() ? message : "操作失败";
  if (text.toLowerCase().includes("active writer")) {
    return "该会话的写入锁尚未释放；系统会在锁释放后继续处理，请稍后重试。";
  }
  return text;
}

function App() {
  const socketRef = useRef<WebSocket | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const cwdRef = useRef("");
  const threadIdRef = useRef<string | null>(null);
  const suppressCodexEventsRef = useRef(false);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const [connection, setConnection] = useState<ConnectionState>("connecting");
  const [runState, setRunState] = useState<RunState>("idle");
  const [codexVersion, setCodexVersion] = useState<string | null>(null);
  const [models, setModels] = useState<CodexModel[]>([]);
  const [threads, setThreads] = useState<CodexThread[]>([]);
  const [threadsNextCursor, setThreadsNextCursor] = useState<string | null>(null);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [resumingThreadId, setResumingThreadId] = useState<string | null>(null);
  const [threadId, setThreadId] = useState<string | null>(null);
  const [readOnlyThread, setReadOnlyThread] = useState(false);
  const [cwd, setCwd] = useState("");
  const [model, setModel] = useState("");
  const [sandbox, setSandbox] = useState("workspace-write");
  const [approvalPolicy, setApprovalPolicy] = useState("on-request");
  const [effort, setEffort] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [input, setInput] = useState("");
  const [attachments, setAttachments] = useState<UploadedFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [draggingFiles, setDraggingFiles] = useState(false);
  const [maxUploadBytes, setMaxUploadBytes] = useState(25 * 1024 * 1024);
  const [showSetup, setShowSetup] = useState(false);
  const [showHistory, setShowHistory] = useState(true);
  const [showEvents, setShowEvents] = useState(true);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [threadToRemove, setThreadToRemove] = useState<CodexThread | null>(null);
  const [removingThreadId, setRemovingThreadId] = useState<string | null>(null);
  const [pendingDeletionIds, setPendingDeletionIds] = useState<string[]>([]);
  const [previewAttachment, setPreviewAttachment] = useState<UploadedFile | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  cwdRef.current = cwd;
  threadIdRef.current = threadId;

  const sendSocket = useCallback((payload: Record<string, unknown>) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      setError("WebSocket 尚未连接");
      return false;
    }
    socket.send(JSON.stringify(payload));
    return true;
  }, []);

  const appendAssistantDelta = useCallback((itemId: string, delta: string) => {
    setMessages((current) => {
      const index = current.findIndex((message) => message.id === itemId);
      if (index === -1) {
        return [...current, { id: itemId, role: "assistant", text: delta, streaming: true }];
      }
      return current.map((message, itemIndex) =>
        itemIndex === index ? { ...message, text: message.text + delta, streaming: true } : message,
      );
    });
  }, []);

  const completeAssistant = useCallback((item: Record<string, any>) => {
    if (item.type !== "agentMessage") return;
    const finalText = typeof item.text === "string" ? item.text : "";
    setMessages((current) => {
      const exists = current.some((message) => message.id === item.id);
      if (!exists && finalText) {
        return [...current, { id: item.id, role: "assistant", text: finalText, phase: item.phase, streaming: false }];
      }
      return current.map((message) =>
        message.id === item.id
          ? { ...message, text: finalText || message.text, phase: item.phase, streaming: false }
          : message,
      );
    });
  }, []);

  const handleCodexEvent = useCallback(
    (event: CodexEvent) => {
      if (suppressCodexEventsRef.current) return;
      if (event.method !== "item/agentMessage/delta" && event.method !== "bridge/log") {
        setTimeline((current) => [
          ...current.slice(-149),
          {
            id: uid("event"),
            method: event.method,
            title: eventLabels[event.method] ?? event.method,
            detail: eventDetail(event),
            timestamp: new Date(),
            tone: eventTone(event.method),
            raw: event,
          },
        ]);
      }

      if (event.method === "item/agentMessage/delta") {
        appendAssistantDelta(String(event.params?.itemId), String(event.params?.delta ?? ""));
      } else if (event.method === "item/completed") {
        completeAssistant(event.params?.item ?? {});
      } else if (event.method === "turn/started") {
        setRunState("running");
      } else if (event.method === "turn/completed") {
        setRunState("idle");
        setMessages((current) => current.map((message) => ({ ...message, streaming: false })));
        const socket = socketRef.current;
        if (socket?.readyState === WebSocket.OPEN && cwdRef.current) {
          socket.send(JSON.stringify({ type: "list_threads", cwd: cwdRef.current }));
        }
      } else if (event.method === "error" || event.method === "bridge/error") {
        setError(event.params?.error?.message ?? event.params?.message ?? "Codex 运行出错");
      } else if (event.method === "bridge/exited") {
        setRunState("idle");
        setConnection("error");
      }

      if (approvalMethods.has(event.method) && event.id !== undefined) {
        setApprovals((current) => [
          ...current,
          { requestId: event.id!, method: event.method, params: event.params ?? {} },
        ]);
      }
    },
    [appendAssistantDelta, completeAssistant],
  );

  const connect = useCallback(() => {
    socketRef.current?.close();
    setConnection("connecting");
    setError(null);
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${protocol}//${window.location.host}/ws`);
    socketRef.current = socket;

    socket.onmessage = (message) => {
      const payload = JSON.parse(message.data);
      if (payload.type === "ready") {
        setConnection("ready");
        setError(null);
        setCwd((current) => current || payload.defaultCwd || "");
        setModels(payload.models ?? []);
        setThreads(payload.threads ?? []);
        setThreadsNextCursor(payload.threadsNextCursor ?? null);
        setPendingDeletionIds(payload.pendingDeletions ?? []);
        setHistoryLoading(false);
      } else if (payload.type === "thread_started") {
        suppressCodexEventsRef.current = false;
        threadIdRef.current = payload.threadId;
        setThreadId(payload.threadId);
        setReadOnlyThread(false);
        setShowSetup(false);
        setShowHistory(true);
        setResumingThreadId(null);
        if (payload.historyThread) {
          setMessages(messagesFromThread(payload.historyThread));
        }
        if (payload.result?.thread?.cwd) {
          setCwd(payload.result.thread.cwd);
        }
        const now = Math.floor(Date.now() / 1000);
        const returnedThread = payload.historyThread ?? payload.result?.thread ?? {};
        setThreads((current) => {
          const existing = current.find((thread) => thread.id === payload.threadId);
          const optimistic: CodexThread = {
            ...existing,
            ...returnedThread,
            id: payload.threadId,
            name: returnedThread.name ?? existing?.name ?? null,
            preview: returnedThread.preview ?? existing?.preview ?? "",
            cwd: returnedThread.cwd ?? existing?.cwd ?? cwdRef.current,
            createdAt: returnedThread.createdAt ?? existing?.createdAt ?? now,
            updatedAt: returnedThread.updatedAt ?? existing?.updatedAt ?? now,
            recencyAt: returnedThread.recencyAt ?? existing?.recencyAt ?? now,
            ephemeral: returnedThread.ephemeral ?? existing?.ephemeral ?? false,
            status: returnedThread.status ?? existing?.status ?? { type: "idle" },
          };
          if (!existing) return [optimistic, ...current];
          return current.map((thread) => (thread.id === payload.threadId ? optimistic : thread));
        });
        setTimeline((current) => [
          ...current,
          {
            id: uid("event"),
            method: "bridge/threadReady",
            title: "对话已就绪",
            detail: payload.threadId,
            timestamp: new Date(),
            tone: "success",
            raw: { method: "bridge/threadReady", params: payload },
          },
        ]);
      } else if (payload.type === "thread_opened_readonly") {
        suppressCodexEventsRef.current = false;
        threadIdRef.current = payload.threadId;
        setThreadId(payload.threadId);
        setReadOnlyThread(true);
        setMessages(messagesFromThread(payload.historyThread));
        setShowSetup(false);
        setShowHistory(true);
        setResumingThreadId(null);
        setRunState("idle");
        setApprovals([]);
        setAttachments([]);
        setPreviewAttachment(null);
        setError(null);
        if (payload.historyThread?.cwd) setCwd(payload.historyThread.cwd);
      } else if (payload.type === "thread_list") {
        setThreads((current) => {
          if (!payload.append) {
            const incoming: CodexThread[] = payload.threads ?? [];
            const activeId = threadIdRef.current;
            const activePlaceholder = activeId ? current.find((thread) => thread.id === activeId) : undefined;
            if (activePlaceholder && !incoming.some((thread) => thread.id === activeId)) {
              return [activePlaceholder, ...incoming];
            }
            return incoming;
          }
          const merged = new Map(current.map((thread) => [thread.id, thread]));
          for (const thread of payload.threads ?? []) merged.set(thread.id, thread);
          return [...merged.values()];
        });
        setThreadsNextCursor(payload.nextCursor ?? null);
        if (Array.isArray(payload.pendingDeletions)) {
          setPendingDeletionIds(payload.pendingDeletions);
        }
        setHistoryLoading(false);
      } else if (payload.type === "thread_delete_pending") {
        setPendingDeletionIds((current) =>
          current.includes(payload.threadId) ? current : [...current, payload.threadId],
        );
        if (threadIdRef.current === payload.threadId) {
          suppressCodexEventsRef.current = true;
          threadIdRef.current = null;
          setThreadId(null);
          setReadOnlyThread(false);
          setMessages([]);
          setTimeline([]);
          setApprovals([]);
          setAttachments([]);
          setPreviewAttachment(null);
          setRunState("idle");
        }
        setThreadToRemove(null);
        setRemovingThreadId(null);
        setNotice("会话已标记待删除；写入锁释放后将自动永久删除");
      } else if (payload.type === "thread_removed") {
        setPendingDeletionIds((current) => current.filter((id) => id !== payload.threadId));
        if (Array.isArray(payload.threads)) {
          setThreads(payload.threads);
          setThreadsNextCursor(payload.nextCursor ?? null);
        } else {
          setThreads((current) => current.filter((thread) => thread.id !== payload.threadId));
        }
        if (threadIdRef.current === payload.threadId) {
          threadIdRef.current = null;
          setThreadId(null);
          setReadOnlyThread(false);
          setMessages([]);
          setTimeline([]);
          setApprovals([]);
          setAttachments([]);
          setPreviewAttachment(null);
          setRunState("idle");
        }
        setThreadToRemove(null);
        setRemovingThreadId(null);
        setNotice(
          payload.refreshFailed
            ? payload.mode === "archive"
              ? "会话已移入归档；列表将在下次刷新时校正"
              : "会话已永久删除；列表将在下次刷新时校正"
            : payload.mode === "archive"
              ? "会话已移入归档"
              : "会话已永久删除",
        );
      } else if (payload.type === "thread_delete_failed") {
        setPendingDeletionIds((current) => current.filter((id) => id !== payload.threadId));
        setRemovingThreadId(null);
        setError(friendlyErrorMessage(payload.message));
      } else if (payload.type === "codex_event") {
        handleCodexEvent(payload.event);
      } else if (payload.type === "error" || payload.type === "fatal_error") {
        setError(friendlyErrorMessage(payload.message));
        setHistoryLoading(false);
        setResumingThreadId(null);
        if (payload.requestType === "prompt") setRunState("idle");
        if (payload.requestType === "interrupt") setRunState("running");
        if (payload.requestType === "archive_thread" || payload.requestType === "delete_thread") {
          setRemovingThreadId(null);
          // 全局错误提示位于弹窗后方；失败时关闭弹窗，避免界面看起来一直处于确认状态。
          setThreadToRemove(null);
        }
        if (payload.type === "fatal_error") setConnection("error");
      } else if (payload.type === "turn_interrupted") {
        // turn/interrupt 与 turn/completed 的到达顺序不固定；成功响应不能让已经空闲的
        // 界面重新回到“正在停止”状态。
        setRunState("idle");
        setMessages((current) => current.map((message) => ({ ...message, streaming: false })));
        setApprovals([]);
        setNotice(payload.alreadyStopped ? "当前轮次已经结束" : "当前轮次已停止");
      }
    };
    socket.onerror = () => {
      setConnection("error");
      setError("无法连接 FastAPI WebSocket，请确认后端运行在 127.0.0.1:8000");
    };
    socket.onclose = () => {
      if (socketRef.current === socket) {
        setConnection((current) => (current === "error" ? "error" : "closed"));
        setRunState("idle");
      }
    };
  }, [handleCodexEvent]);

  useEffect(() => {
    fetch("/api/health")
      .then((response) => response.json())
      .then((health) => setCodexVersion(health.codexVersion ?? null))
      .catch(() => setCodexVersion(null));
    fetch("/api/config")
      .then((response) => response.json())
      .then((config) => setMaxUploadBytes(config.maxUploadBytes ?? 25 * 1024 * 1024))
      .catch(() => undefined);
    connect();
    return () => socketRef.current?.close();
  }, [connect]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, runState, approvals]);

  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), 3200);
    return () => window.clearTimeout(timer);
  }, [notice]);

  const selectedModel = useMemo(
    () => models.find((candidate) => modelId(candidate) === model),
    [model, models],
  );
  const activeModel = useMemo(
    () => selectedModel ?? models.find((candidate) => candidate.isDefault),
    [models, selectedModel],
  );
  const pendingDeletionSet = useMemo(() => new Set(pendingDeletionIds), [pendingDeletionIds]);

  const startThread = (resume = false) => {
    setError(null);
    if (runState !== "idle") {
      setError("请先停止当前轮次，再创建或恢复其他会话");
      return;
    }
    if (resume) {
      if (!resumeId.trim()) {
        setError("请输入需要恢复的会话 ID");
        return;
      }
      if (sendSocket({ type: "resume_thread", threadId: resumeId.trim(), cwd })) {
        setResumingThreadId(resumeId.trim());
      }
      return;
    }
    setMessages([]);
    setReadOnlyThread(false);
    setTimeline([]);
    setApprovals([]);
    setAttachments([]);
    setPreviewAttachment(null);
    sendSocket({
      type: "start_thread",
      cwd,
      model,
      sandbox,
      approvalPolicy,
      personality: "pragmatic",
    });
  };

  const uploadFiles = async (fileList: FileList | File[]) => {
    if (uploading) {
      setError("当前文件还在上传，请稍候");
      return;
    }
    if (!threadId || readOnlyThread) {
      if (readOnlyThread) {
        setError("当前会话的写入锁由其他 Codex 进程持有，只能查看历史消息");
        return;
      }
      setError("请先创建或恢复一个会话，再上传文件");
      return;
    }
    const selected = Array.from(fileList);
    const room = maxAttachments - attachments.length;
    if (room <= 0) {
      setError(`每次最多添加 ${maxAttachments} 个附件`);
      return;
    }
    if (selected.length > room) {
      setError(`本次只能再添加 ${room} 个附件`);
      return;
    }
    const tooLarge = selected.find((file) => file.size > maxUploadBytes);
    if (tooLarge) {
      setError(`${tooLarge.name} 超过 ${formatBytes(maxUploadBytes)} 的上传限制`);
      return;
    }

    setUploading(true);
    setError(null);
    const uploaded: UploadedFile[] = [];
    const failures: string[] = [];
    for (const file of selected) {
      const body = new FormData();
      body.append("file", file);
      body.append("cwd", cwd);
      try {
        const response = await fetch("/api/files", { method: "POST", body });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.detail ?? "上传失败");
        uploaded.push(payload as UploadedFile);
      } catch (uploadError) {
        failures.push(`${file.name}: ${uploadError instanceof Error ? uploadError.message : "上传失败"}`);
      }
    }
    if (uploaded.length) setAttachments((current) => [...current, ...uploaded]);
    if (failures.length) setError(failures.join("；"));
    setUploading(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleFileDrop = (event: ReactDragEvent<HTMLFormElement>) => {
    event.preventDefault();
    setDraggingFiles(false);
    if (event.dataTransfer.files.length) void uploadFiles(event.dataTransfer.files);
  };

  const handleComposerPaste = (event: ReactClipboardEvent<HTMLTextAreaElement>) => {
    const clipboardFiles = Array.from(event.clipboardData.items)
      .filter((item) => item.kind === "file")
      .map((item) => item.getAsFile())
      .filter((file): file is File => file !== null);
    if (clipboardFiles.length === 0) return;

    // 剪贴板可能同时包含图片/文件和 HTML/文本表示。优先把文件表示作为附件，
    // 避免在文本框中插入不可见的对象替换字符。
    event.preventDefault();
    void uploadFiles(clipboardFiles);
  };

  const sendPrompt = (prompt: string) => {
    const text = prompt.trim();
    if (
      (!text && attachments.length === 0) ||
      runState !== "idle" ||
      !threadId ||
      readOnlyThread ||
      resumingThreadId ||
      uploading
    ) return;
    const sendsImage = attachments.some((attachment) => attachment.kind === "image");
    const advertisedModalities = activeModel?.inputModalities;
    if (sendsImage && advertisedModalities && !advertisedModalities.includes("image")) {
      setError(`${modelLabel(activeModel)} 不支持图片输入，请切换到支持 image 的模型`);
      return;
    }
    const pendingAttachments = attachments;
    if (sendSocket({ type: "prompt", text, effort, attachments: pendingAttachments })) {
      const task = text || "请理解并分析我上传的文件";
      const now = Math.floor(Date.now() / 1000);
      setThreads((current) => {
        const existing = current.find((thread) => thread.id === threadId);
        const updated: CodexThread = {
          ...existing,
          id: threadId,
          name: existing?.name ?? null,
          preview: existing?.name ? existing.preview : task,
          cwd: existing?.cwd ?? cwd,
          createdAt: existing?.createdAt ?? now,
          updatedAt: now,
          recencyAt: now,
          ephemeral: existing?.ephemeral ?? false,
          status: { type: "active" },
        };
        return [updated, ...current.filter((thread) => thread.id !== threadId)];
      });
      setMessages((current) => [
        ...current,
        { id: uid("user"), role: "user", text: task, attachments: pendingAttachments },
      ]);
      setInput("");
      setAttachments([]);
      setRunState("running");
      setError(null);
    }
  };

  const submitPrompt = (event?: FormEvent) => {
    event?.preventDefault();
    sendPrompt(input);
  };

  const resumeThread = (thread: CodexThread) => {
    if (pendingDeletionSet.has(thread.id)) return;
    if ((thread.id === threadId && !readOnlyThread) || resumingThreadId) return;
    if (runState !== "idle") {
      setError("请先停止当前轮次，再切换历史会话");
      return;
    }
    setError(null);
    setRunState("idle");
    setAttachments([]);
    setPreviewAttachment(null);
    if (sendSocket({ type: "resume_thread", threadId: thread.id, cwd: thread.cwd || cwd })) {
      setResumingThreadId(thread.id);
    }
  };

  const retryReadOnlyThread = () => {
    if (!threadId || !readOnlyThread || resumingThreadId) return;
    const selectedThread = threads.find((thread) => thread.id === threadId);
    setError(null);
    if (sendSocket({ type: "resume_thread", threadId, cwd: selectedThread?.cwd || cwd })) {
      setResumingThreadId(threadId);
    }
  };

  const refreshThreads = (append = false) => {
    if (!append) setHistoryLoading(true);
    sendSocket({
      type: "list_threads",
      cwd,
      cursor: append ? threadsNextCursor : null,
    });
  };

  const handleInputKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submitPrompt();
    }
  };

  const interrupt = () => {
    if (sendSocket({ type: "interrupt" })) setRunState("stopping");
  };

  const answerApproval = (approval: ApprovalRequest, decision: string) => {
    sendSocket({
      type: "approval_response",
      requestId: approval.requestId,
      requestMethod: approval.method,
      requestedPermissions: approval.params.permissions,
      decision,
    });
    setApprovals((current) => current.filter((item) => item.requestId !== approval.requestId));
  };

  const removeThread = (mode: "archive" | "delete") => {
    if (!threadToRemove || removingThreadId) return;
    if (mode === "archive" && threadToRemove.id === threadId && runState !== "idle") {
      setError("请先停止当前轮次，再管理这个会话");
      setThreadToRemove(null);
      return;
    }
    const requestType = mode === "archive" ? "archive_thread" : "delete_thread";
    if (
      sendSocket({
        type: requestType,
        threadId: threadToRemove.id,
        cwd: threadToRemove.cwd || cwd,
      })
    ) {
      setRemovingThreadId(threadToRemove.id);
      setError(null);
      setNotice(null);
    }
  };

  const resetConversation = () => {
    if (runState !== "idle") {
      setError("请先停止当前轮次，再新建会话");
      return;
    }
    threadIdRef.current = null;
    setThreadId(null);
    setReadOnlyThread(false);
    setMessages([]);
    setTimeline([]);
    setApprovals([]);
    setAttachments([]);
    setPreviewAttachment(null);
    setShowSetup(true);
    setRunState("idle");
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark"><Code2 size={20} /></div>
          <div>
            <div className="brand-title">Codex 工作流控制台</div>
            <div className="brand-subtitle">FastAPI 桥接服务 · React 客户端</div>
          </div>
        </div>
        <div className="header-actions">
          <div className={`connection-pill ${connection}`}>
            {connection === "ready" ? <Wifi size={14} /> : connection === "connecting" ? <LoaderCircle className="spin" size={14} /> : <WifiOff size={14} />}
            <span>{connection === "ready" ? "App Server 在线" : connection === "connecting" ? "连接中" : "已断开"}</span>
          </div>
          <button className="icon-button" onClick={() => setShowEvents((value) => !value)} title="切换事件面板">
            <Activity size={18} />
          </button>
          <button className="icon-button" onClick={() => setShowHistory((value) => !value)} title="切换历史会话">
            <History size={18} />
          </button>
          <button className="icon-button" onClick={() => setShowSetup(true)} title="会话设置">
            <Settings2 size={18} />
          </button>
        </div>
      </header>

      <main className={`workspace ${showEvents ? "with-events" : ""} ${showHistory ? "with-history" : ""}`}>
        {showHistory && (
          <HistoryPanel
            threads={threads}
            activeThreadId={threadId}
            resumingThreadId={resumingThreadId}
            loading={historyLoading}
            nextCursor={threadsNextCursor}
            onRefresh={() => refreshThreads(false)}
            onLoadMore={() => refreshThreads(true)}
            onSelect={resumeThread}
            busy={runState !== "idle"}
            removingThreadId={removingThreadId}
            pendingDeletionIds={pendingDeletionSet}
            onRemove={setThreadToRemove}
            onNew={() => {
              if (runState !== "idle") {
                setError("请先停止当前轮次，再新建会话");
                return;
              }
              threadIdRef.current = null;
              setThreadId(null);
              setReadOnlyThread(false);
              setMessages([]);
              setTimeline([]);
              setApprovals([]);
              setAttachments([]);
              setPreviewAttachment(null);
              setShowSetup(true);
            }}
            onClose={() => setShowHistory(false)}
          />
        )}
        <section className="chat-panel">
          <div className="context-bar">
            <div className="context-item"><FolderGit2 size={15} /><span>{cwd || "尚未选择工作目录"}</span></div>
            <div className="context-spacer" />
            <div className="context-item context-compact"><Sparkles size={15} /><span>{activeModel ? modelLabel(activeModel) : "Codex 默认模型"}</span></div>
            {threadId && <div className="context-item context-compact mono"><GitBranch size={14} /><span>{threadId.slice(0, 12)}…</span></div>}
            {readOnlyThread && <div className="context-item context-compact readonly-pill"><Eye size={14} /><span>只读</span></div>}
            {threadId && <button className="small-icon-button" onClick={resetConversation} disabled={runState !== "idle"} title={runState === "idle" ? "新建对话" : "请先停止当前轮次"}><Plus size={16} /></button>}
          </div>

          <div className="messages">
            {readOnlyThread && threadId && (
              <div className="readonly-banner" role="status">
                <Eye size={18} />
                <span>
                  <strong>当前以只读模式打开</strong>
                  <small>该会话的写入锁仍由其他 Codex 进程持有；历史消息可以查看，但暂时不能继续发送。</small>
                </span>
                <button type="button" onClick={retryReadOnlyThread} disabled={Boolean(resumingThreadId)}>
                  {resumingThreadId ? <LoaderCircle className="spin" size={14} /> : <RotateCcw size={14} />}
                  重试连接
                </button>
              </div>
            )}
            {messages.length === 0 && !threadId && (
              <div className="empty-state">
                <div className="hero-orbit"><Bot size={42} /></div>
                <p className="eyebrow">CODEX APP SERVER 演示</p>
                <h1>把 Codex 接入你的<br />AI 工作流</h1>
                <p className="empty-copy">后端托管 App Server 进程，前端实时呈现模型输出、命令执行、文件变更与人工审批。</p>
                <button className="primary-button hero-button" onClick={() => setShowSetup(true)} disabled={connection !== "ready"}>
                  <Play size={17} /> 配置并开始
                </button>
                <div className="feature-row">
                  <span><TerminalSquare size={15} /> stdio JSONL</span>
                  <span><Activity size={15} /> 实时事件流</span>
                  <span><ShieldAlert size={15} /> 人工审批</span>
                </div>
              </div>
            )}

            {messages.length === 0 && threadId && (
              <div className="starter-state">
                <div className="starter-icon"><Bot size={26} /></div>
                <h2>{readOnlyThread ? "会话已只读打开" : "会话已连接"}</h2>
                <p>{readOnlyThread ? "当前可以查看历史；写入锁释放后再重试连接。" : "试着让 Codex 分析仓库、解释代码，或直接实现一个小改动。"}</p>
                {!readOnlyThread && <div className="prompt-chips">
                  {["概览这个仓库的结构和技术栈", "找出一个值得优先修复的问题", "为这个项目补充基础测试"].map((prompt) => (
                    <button key={prompt} onClick={() => sendPrompt(prompt)} disabled={runState !== "idle"}>
                      <span>{prompt}</span><Send size={14} />
                    </button>
                  ))}
                </div>}
              </div>
            )}

            {messages.map((message) => (
              <article key={message.id} className={`message ${message.role} ${message.phase === "commentary" ? "commentary" : ""}`}>
                <div className="avatar">{message.role === "user" ? <User size={16} /> : <Bot size={17} />}</div>
                <div className="message-body">
                  <div className="message-meta">
                    <strong>{message.role === "user" ? "你" : "Codex"}</strong>
                    {message.phase === "commentary" && <span>进度更新</span>}
                    {message.streaming && <span className="streaming-label"><i />生成中</span>}
                  </div>
                  <div className="markdown">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.text}</ReactMarkdown>
                  </div>
                  {message.attachments && message.attachments.length > 0 && (
                    <div className="message-attachments">
                      {message.attachments.map((attachment) => {
                        const previewUrl = filePreviewUrl(attachment, cwd);
                        if (attachment.kind === "image") {
                          return (
                            <button
                              type="button"
                              className="message-image-attachment"
                              key={`${attachment.id}-${attachment.path}`}
                              onClick={() => setPreviewAttachment(attachment)}
                              title="点击查看大图"
                            >
                              <img src={previewUrl} alt={attachment.name} loading="lazy" />
                              <span>{attachment.name}</span>
                            </button>
                          );
                        }
                        if (attachment.kind === "audio") {
                          return (
                            <div className="message-file-attachment audio" key={`${attachment.id}-${attachment.path}`}>
                              <span className="message-file-heading"><Music size={17} /><strong>{attachment.name}</strong></span>
                              <audio controls preload="metadata" src={previewUrl}>你的浏览器不支持音频播放。</audio>
                            </div>
                          );
                        }
                        return (
                          <a
                            className="message-file-attachment"
                            href={previewUrl}
                            target="_blank"
                            rel="noreferrer"
                            key={`${attachment.id}-${attachment.path}`}
                          >
                            <FileText size={20} />
                            <span className="message-file-copy">
                              <strong>{attachment.name}</strong>
                              <small>{attachment.size > 0 ? formatBytes(attachment.size) : "历史附件"} · 点击打开</small>
                            </span>
                          </a>
                        );
                      })}
                    </div>
                  )}
                </div>
              </article>
            ))}

            {runState !== "idle" && !messages.some((message) => message.role === "assistant" && message.streaming) && (
              <div className="thinking-row"><LoaderCircle className="spin" size={17} /><span>{runState === "stopping" ? "正在停止…" : "Codex 正在思考并检查工作区…"}</span></div>
            )}

            {approvals.map((approval) => (
              <ApprovalCard key={String(approval.requestId)} approval={approval} onAnswer={answerApproval} />
            ))}

            {error && (
              <div className="error-banner"><XCircle size={18} /><span>{error}</span><button onClick={() => setError(null)}><X size={15} /></button></div>
            )}
            {notice && (
              <div className="notice-banner"><Check size={18} /><span>{notice}</span><button onClick={() => setNotice(null)}><X size={15} /></button></div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form
            className={`composer ${draggingFiles ? "dragging" : ""}`}
            onSubmit={submitPrompt}
            onDragEnter={(event) => {
              event.preventDefault();
              if (threadId && !readOnlyThread) setDraggingFiles(true);
            }}
            onDragOver={(event) => event.preventDefault()}
            onDragLeave={(event) => {
              if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDraggingFiles(false);
            }}
            onDrop={handleFileDrop}
          >
            <input
              ref={fileInputRef}
              className="file-input"
              type="file"
              multiple
              onChange={(event) => event.target.files && void uploadFiles(event.target.files)}
            />
            {(attachments.length > 0 || uploading) && (
              <div className="attachment-list">
                {attachments.map((attachment) => (
                  <div className="attachment-chip" key={`${attachment.id}-${attachment.name}`} title={attachment.relativePath}>
                    <span className={`attachment-kind ${attachment.kind}`}>
                      {attachment.kind === "image" ? (
                        <img className="attachment-thumbnail" src={filePreviewUrl(attachment, cwd)} alt="" />
                      ) : (
                        <AttachmentIcon kind={attachment.kind} />
                      )}
                    </span>
                    <span className="attachment-copy">
                      <strong>{attachment.name}</strong>
                      <small>{attachment.kind === "document" ? "工作区文件" : "原生媒体"} · {formatBytes(attachment.size)}</small>
                    </span>
                    <button
                      type="button"
                      onClick={() => setAttachments((current) => current.filter((item) => item.path !== attachment.path))}
                      title="移除此附件"
                    >
                      <X size={13} />
                    </button>
                  </div>
                ))}
                {uploading && (
                  <div className="attachment-chip uploading">
                    <span className="attachment-kind"><LoaderCircle className="spin" size={15} /></span>
                    <span className="attachment-copy"><strong>正在上传…</strong><small>保存到当前工作区</small></span>
                  </div>
                )}
              </div>
            )}
            {draggingFiles && <div className="drop-overlay"><Paperclip size={22} /><strong>松开即可上传到当前工作区</strong></div>}
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleInputKeyDown}
              onPaste={handleComposerPaste}
              placeholder={readOnlyThread ? "当前会话只读，请等待写入锁释放后重试连接" : threadId ? "给 Codex 一个任务…" : "请先创建会话"}
              disabled={!threadId || connection !== "ready" || readOnlyThread || Boolean(resumingThreadId)}
              rows={1}
            />
            <div className="composer-footer">
              <button
                type="button"
                className="upload-button"
                onClick={() => fileInputRef.current?.click()}
                disabled={!threadId || connection !== "ready" || readOnlyThread || Boolean(resumingThreadId) || uploading || attachments.length >= maxAttachments}
                title={`上传文件（最多 ${maxAttachments} 个，单个 ${formatBytes(maxUploadBytes)}）`}
              >
                {uploading ? <LoaderCircle className="spin" size={16} /> : <Paperclip size={16} />}
              </button>
              <div className="effort-control">
                <Sparkles size={14} />
                <select value={effort} onChange={(event) => setEffort(event.target.value)}>
                  <option value="">默认推理强度</option>
                  <option value="low">低</option>
                  <option value="medium">中</option>
                  <option value="high">高</option>
                  <option value="xhigh">超高</option>
                </select>
                <ChevronDown size={13} />
              </div>
              <span className="composer-hint">可粘贴图片/文件 · Enter 发送 · Shift + Enter 换行</span>
              {runState !== "idle" ? (
                <button type="button" className="stop-button" onClick={interrupt} title="停止当前轮次"><CircleStop size={18} /></button>
              ) : (
                <button
                  type="submit"
                  className="send-button"
                  disabled={!threadId || readOnlyThread || Boolean(resumingThreadId) || uploading || (!input.trim() && attachments.length === 0)}
                  title="发送"
                >
                  <Send size={18} />
                </button>
              )}
            </div>
          </form>
        </section>

        {showEvents && (
          <aside className="events-panel">
            <div className="events-header">
              <div><p className="eyebrow">实时协议</p><h2>运行事件</h2></div>
              <span className="event-count">{timeline.length}</span>
            </div>
            <div className="protocol-strip">
              <span className="protocol-dot" />
              <div><strong>基于标准输入输出的 JSON-RPC</strong><small>{codexVersion ?? "检测 Codex CLI…"}</small></div>
            </div>
            <div className="event-list">
              {timeline.length === 0 ? (
                <div className="events-empty"><Activity size={24} /><p>事件会在这里实时出现</p><span>会话、轮次、任务项、工具调用与文件变更</span></div>
              ) : (
                [...timeline].reverse().map((entry) => <EventRow key={entry.id} entry={entry} />)
              )}
            </div>
          </aside>
        )}
      </main>

      {showSetup && (
        <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && threadId && setShowSetup(false)}>
          <section className="setup-card">
            <div className="setup-header">
              <div className="setup-icon"><FileCode2 size={22} /></div>
              <div><p className="eyebrow">新建 CODEX 会话</p><h2>连接一个工作区</h2></div>
              {threadId && <button className="icon-button" onClick={() => setShowSetup(false)}><X size={18} /></button>}
            </div>
            <div className="form-grid">
              <label className="field field-wide">
                <span>工作目录</span>
                <div className="input-with-icon"><FolderGit2 size={16} /><input value={cwd} onChange={(event) => setCwd(event.target.value)} placeholder="/仓库的绝对路径" /></div>
                <small>后端只允许访问 CODEX_ALLOWED_ROOTS 下的目录。</small>
              </label>
              <label className="field field-wide">
                <span>模型</span>
                <select value={model} onChange={(event) => setModel(event.target.value)}>
                  <option value="">使用 Codex 默认配置</option>
                  {models.map((item) => <option key={modelId(item)} value={modelId(item)}>{modelLabel(item)}</option>)}
                </select>
              </label>
              <label className="field">
                <span>沙箱</span>
                <select value={sandbox} onChange={(event) => setSandbox(event.target.value)}>
                  <option value="read-only">只读</option>
                  <option value="workspace-write">工作区可写</option>
                  <option value="danger-full-access">完全访问</option>
                </select>
              </label>
              <label className="field">
                <span>审批策略</span>
                <select value={approvalPolicy} onChange={(event) => setApprovalPolicy(event.target.value)}>
                  <option value="on-request">按需询问</option>
                  <option value="untrusted">不可信命令询问</option>
                  <option value="never">从不询问</option>
                </select>
              </label>
            </div>
            <div className="safety-note"><ShieldAlert size={17} /><span>演示环境默认使用“工作区可写 + 按需询问”。不要把此服务直接暴露到公网。</span></div>
            {error && <div className="setup-error"><XCircle size={16} />{error}</div>}
            <button className="primary-button setup-submit" onClick={() => startThread(false)} disabled={connection !== "ready" || !cwd}>
              {connection === "connecting" ? <LoaderCircle className="spin" size={17} /> : <Play size={17} />}
              创建会话
            </button>
            <div className="resume-divider"><span>或者恢复已有对话</span></div>
            <div className="resume-row"><input value={resumeId} onChange={(event) => setResumeId(event.target.value)} placeholder="会话 ID" /><button onClick={() => startThread(true)} disabled={connection !== "ready"}><RotateCcw size={15} />恢复</button></div>
          </section>
        </div>
      )}

      {threadToRemove && (
        <div
          className="modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !removingThreadId) setThreadToRemove(null);
          }}
        >
          <section className="remove-thread-card">
            <div className="remove-thread-icon"><Trash2 size={22} /></div>
            <div className="remove-thread-copy">
              <p className="eyebrow">管理会话</p>
              <h2>处理这个会话？</h2>
              <strong>{threadTitle(threadToRemove)}</strong>
              <p>移入归档后会从左侧列表隐藏，后续仍可通过 <code>thread/unarchive</code> 恢复。</p>
              <p className="danger-copy">安全删除会自动停止本页面正在运行的轮次并释放连接；写入锁由其他 Codex 进程持有时，会先标记为待删除并在锁释放后自动完成。</p>
              <p className="danger-copy">永久删除不可恢复，并可能同时删除由该会话派生的子会话。</p>
            </div>
            <div className="remove-thread-actions">
              <button type="button" onClick={() => setThreadToRemove(null)} disabled={Boolean(removingThreadId)}>取消</button>
              <button type="button" className="archive-action" onClick={() => removeThread("archive")} disabled={Boolean(removingThreadId)}>
                {removingThreadId ? <LoaderCircle className="spin" size={15} /> : <Archive size={15} />}移入归档
              </button>
              <button type="button" className="delete-action" onClick={() => removeThread("delete")} disabled={Boolean(removingThreadId)}>
                <Trash2 size={15} />安全删除
              </button>
            </div>
          </section>
        </div>
      )}

      {previewAttachment && (
        <div
          className="image-preview-backdrop"
          onMouseDown={(event) => event.target === event.currentTarget && setPreviewAttachment(null)}
        >
          <section className="image-preview-dialog" role="dialog" aria-modal="true" aria-label={previewAttachment.name}>
            <div className="image-preview-header">
              <strong>{previewAttachment.name}</strong>
              <button type="button" onClick={() => setPreviewAttachment(null)} title="关闭预览"><X size={18} /></button>
            </div>
            <img src={filePreviewUrl(previewAttachment, cwd)} alt={previewAttachment.name} />
          </section>
        </div>
      )}
    </div>
  );
}

function HistoryPanel({
  threads,
  activeThreadId,
  resumingThreadId,
  loading,
  nextCursor,
  onRefresh,
  onLoadMore,
  onSelect,
  busy,
  removingThreadId,
  pendingDeletionIds,
  onRemove,
  onNew,
  onClose,
}: {
  threads: CodexThread[];
  activeThreadId: string | null;
  resumingThreadId: string | null;
  loading: boolean;
  nextCursor: string | null;
  onRefresh: () => void;
  onLoadMore: () => void;
  onSelect: (thread: CodexThread) => void;
  busy: boolean;
  removingThreadId: string | null;
  pendingDeletionIds: Set<string>;
  onRemove: (thread: CodexThread) => void;
  onNew: () => void;
  onClose: () => void;
}) {
  return (
    <aside className="history-panel">
      <div className="history-header">
        <div><p className="eyebrow">会话列表</p><h2>历史会话</h2></div>
        <div className="history-header-actions">
          <button onClick={onRefresh} title="刷新历史会话" disabled={loading}><RefreshCw className={loading ? "spin" : ""} size={15} /></button>
          <button onClick={onClose} title="收起历史会话"><PanelLeftClose size={16} /></button>
        </div>
      </div>
      <button className="new-thread-button" onClick={onNew} disabled={busy} title={busy ? "请先停止当前轮次" : "新建会话"}><Plus size={16} />新建会话</button>
      <div className="history-list">
        {loading && threads.length === 0 ? (
          <div className="history-empty"><LoaderCircle className="spin" size={20} /><span>正在读取会话…</span></div>
        ) : threads.length === 0 ? (
          <div className="history-empty"><MessageSquareText size={22} /><strong>还没有历史会话</strong><span>创建的持久化会话会出现在这里</span></div>
        ) : (
          threads.map((thread) => {
            const active = thread.id === activeThreadId;
            const resuming = thread.id === resumingThreadId;
            const removing = thread.id === removingThreadId;
            const pendingDeletion = pendingDeletionIds.has(thread.id);
            return (
              <div key={thread.id} className={`history-item ${active ? "active" : ""} ${pendingDeletion ? "pending-deletion" : ""}`}>
                <button
                  className="history-item-main"
                  onClick={() => onSelect(thread)}
                  disabled={resuming || active || removing || pendingDeletion || busy}
                  title={pendingDeletion ? "该会话将在写入锁释放后自动删除" : busy && !active ? "请先停止当前轮次，再切换会话" : thread.preview || thread.name || thread.id}
                >
                  <span className="history-item-icon">
                    {resuming || removing ? <LoaderCircle className="spin" size={15} /> : pendingDeletion ? <Clock3 size={15} /> : <MessageSquareText size={15} />}
                  </span>
                  <span className="history-item-copy">
                    <span className="history-item-title">{thread.isPinned && <Pin size={10} />}{threadTitle(thread)}</span>
                    <span className="history-item-meta">
                      {pendingDeletion ? (
                        <span className="pending-deletion-label"><LoaderCircle className="spin" size={9} />待删除 · 自动重试</span>
                      ) : (
                        <><i className={thread.status?.type === "active" ? "online" : ""} />{threadTimestamp(thread)}</>
                      )}
                    </span>
                  </span>
                </button>
                <button
                  className="history-remove-button"
                  onClick={() => onRemove(thread)}
                  disabled={removing || pendingDeletion}
                  title={pendingDeletion ? "已标记待删除" : "归档或删除会话"}
                >
                  <Trash2 size={13} />
                </button>
              </div>
            );
          })
        )}
        {nextCursor && (
          <button className="load-more-button" onClick={onLoadMore}>加载更多</button>
        )}
      </div>
    </aside>
  );
}

function ApprovalCard({ approval, onAnswer }: { approval: ApprovalRequest; onAnswer: (approval: ApprovalRequest, decision: string) => void }) {
  const command = approval.params.command;
  const isPermission = approval.method === "item/permissions/requestApproval";
  const title = approval.method.includes("commandExecution") ? "Codex 请求执行命令" : isPermission ? "Codex 请求额外权限" : "Codex 请求修改文件";
  const detail = command ?? approval.params.reason ?? approval.params.grantRoot ?? "请检查请求详情后决定是否放行。";
  return (
    <div className="approval-card">
      <div className="approval-heading"><div><ShieldAlert size={19} /></div><span><strong>{title}</strong><small>{approval.params.cwd}</small></span></div>
      <pre>{typeof detail === "string" ? detail : JSON.stringify(detail, null, 2)}</pre>
      <div className="approval-actions">
        <button onClick={() => onAnswer(approval, "decline")}><X size={15} />拒绝</button>
        <button onClick={() => onAnswer(approval, "accept")} className="approve"><Check size={15} />批准一次</button>
        <button onClick={() => onAnswer(approval, "acceptForSession")} className="approve session"><Check size={15} />本次会话</button>
      </div>
    </div>
  );
}

function EventRow({ entry }: { entry: TimelineEntry }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div className={`event-row ${entry.tone}`}>
      <button onClick={() => setExpanded((value) => !value)}>
        <span className="event-marker" />
        <span className="event-copy"><strong>{entry.title}</strong>{entry.detail && <small>{entry.detail}</small>}</span>
        <time>{entry.timestamp.toLocaleTimeString("zh-CN", { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" })}</time>
      </button>
      {expanded && <pre className="raw-event">{JSON.stringify(entry.raw, null, 2)}</pre>}
    </div>
  );
}

export default App;
