import {
  Activity,
  AlertTriangle,
  ArrowDown,
  ArrowRight,
  BarChart3,
  Bot,
  Boxes,
  Check,
  ChevronRight,
  CircleDollarSign,
  Database,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  FileJson,
  Gauge,
  Globe2,
  Image as ImageIcon,
  LayoutDashboard,
  LoaderCircle,
  Menu,
  MessageSquareText,
  Paperclip,
  Plus,
  RefreshCw,
  Search,
  Send,
  Settings2,
  ShieldCheck,
  Sparkles,
  Store as StoreIcon,
  Target,
  Upload,
  X,
} from "lucide-react";
import {
  type ClipboardEvent as ReactClipboardEvent,
  type DragEvent as ReactDragEvent,
  type FormEvent,
  type KeyboardEvent as ReactKeyboardEvent,
  type ReactNode,
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import ReactMarkdown from "react-markdown";
import rehypeSanitize from "rehype-sanitize";
import remarkGfm from "remark-gfm";

import type {
  ChangeSet,
  ConnectorStatus,
  Dashboard,
  DashboardAlert,
  DataSourceStatus,
  KeywordSnapshot,
  Product,
  SellerSpriteCollection,
  SellerSpriteImport,
  Store,
} from "./types";


type ViewId =
  | "overview"
  | "products"
  | "keywords"
  | "decisions"
  | "changes"
  | "observations"
  | "sources"
  | "settings";

const viewLabels: Record<ViewId, string> = {
  overview: "运营总览",
  products: "ASIN 中心",
  keywords: "关键词作战室",
  decisions: "AI 决策",
  changes: "提案审批",
  observations: "持续观察",
  sources: "数据连接",
  settings: "策略设置",
};

const validViews = new Set<ViewId>(Object.keys(viewLabels) as ViewId[]);
const assistantScrollBottomThreshold = 72;

function viewFromHash(): ViewId {
  const candidate = window.location.hash.replace(/^#/, "") as ViewId;
  return validViews.has(candidate) ? candidate : "overview";
}


const stageLabels: Record<string, string> = {
  exploration: "探索期",
  promotion: "推广期",
  growth: "上升期",
  stable: "稳定期",
  defense: "防守期",
  clearance: "清库存",
};

const sourceStatusLabels = {
  ready: "已就绪",
  partial: "待验证",
  not_configured: "未配置",
};

type AssistantMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  attachments?: AssistantAttachment[];
  sources?: AssistantSource[];
};

type AssistantAttachment = {
  id: string;
  name: string;
  size: number;
  mime_type: string;
  kind: "image" | "pdf" | "word" | "spreadsheet" | "text";
};

type AssistantSource = {
  title: string;
  url: string;
};

type AssistantStreamEvent = {
  type: "session" | "delta" | "tool" | "search" | "done" | "error";
  chat_id?: string;
  delta?: string;
  message?: string;
  status?: "started" | "completed";
  query?: string;
  sources?: AssistantSource[];
};

const maxAssistantAttachments = 8;

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function assistantAttachmentUrl(attachment: AssistantAttachment): string {
  return `/api/assistant/files/${encodeURIComponent(attachment.id)}`;
}

function mergeAssistantSources(...groups: (AssistantSource[] | undefined)[]): AssistantSource[] {
  const sources = new Map<string, AssistantSource>();
  for (const source of groups.flatMap((group) => group ?? [])) {
    try {
      const url = new URL(source.url);
      if (url.protocol !== "https:" && url.protocol !== "http:") continue;
      sources.set(url.toString(), { title: source.title || url.hostname, url: url.toString() });
    } catch {
      // Ignore malformed or non-web source values.
    }
  }
  return [...sources.values()];
}

function markdownSources(content: string): AssistantSource[] {
  const sources: AssistantSource[] = [];
  const markdownLink = /(?<!!)\[([^\]]+)]\((https?:\/\/[^\s)]+)\)/g;
  for (const match of content.matchAll(markdownLink)) {
    if (match[1].trimStart().startsWith("![") || safeAssistantImageUrl(match[2])) continue;
    sources.push({ title: match[1], url: match[2] });
  }
  return mergeAssistantSources(sources);
}

function safeAssistantImageUrl(value?: string): string | null {
  if (!value) return null;
  try {
    const url = new URL(value);
    const hostname = url.hostname.toLowerCase();
    if (url.protocol !== "https:") return null;
    if (
      hostname !== "m.media-amazon.com"
      && !hostname.endsWith(".media-amazon.com")
      && !hostname.endsWith(".ssl-images-amazon.com")
    ) return null;
    return url.href;
  } catch {
    return null;
  }
}

function AssistantAttachmentIcon({ kind, size = 16 }: { kind: AssistantAttachment["kind"]; size?: number }) {
  if (kind === "image") return <ImageIcon size={size} />;
  if (kind === "spreadsheet") return <FileSpreadsheet size={size} />;
  return <FileText size={size} />;
}


async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = `请求失败（${response.status}）`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) message = payload.detail;
    } catch {
      // Keep the status-based fallback.
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}


function MetricCard({
  icon,
  label,
  value,
  note,
  accent,
}: {
  icon: ReactNode;
  label: string;
  value: string | number;
  note: string;
  accent?: boolean;
}) {
  return (
    <article className={`metric-card ${accent ? "accent" : ""}`}>
      <div className="metric-head">
        <span className="metric-icon">{icon}</span>
        <span className="metric-label">{label}</span>
      </div>
      <strong>{value}</strong>
      <p>{note}</p>
    </article>
  );
}


function SourceCard({
  source,
  connector,
  busy,
  onAction,
}: {
  source: DataSourceStatus;
  connector?: ConnectorStatus;
  busy?: boolean;
  onAction?: () => void;
}) {
  return (
    <article className="source-card">
      <div className="source-card-top">
        <span className={`source-dot ${source.status}`} />
        <span>{source.label}</span>
        <small className={source.status}>{sourceStatusLabels[source.status]}</small>
      </div>
      <p>{source.detail}</p>
      {connector && onAction && (
        <div className="source-card-action">
          <span>
            {connector.checked_at
              ? `检测于 ${new Date(connector.checked_at).toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`
              : "尚未检测"}
          </span>
          <button
            type="button"
            aria-label={`${connector.label} ${connector.action_label}`}
            onClick={onAction}
            disabled={busy}
          >
            {busy ? <LoaderCircle className="spin" size={13} /> : <RefreshCw size={13} />}
            {busy ? "检测中" : connector.action_label}
          </button>
        </div>
      )}
    </article>
  );
}


type AssistantPreset = {
  label: string;
  prompt: string;
  featured?: boolean;
};

function sellerSpriteAnalysisPrompt(asin: string, focus: "full" | "long_tail"): string {
  const task = focus === "full"
    ? "识别核心大词、自然排名机会、广告投放机会和高意向长尾词"
    : "重点识别高意向长尾词、对应搜索需求、排名现状和建议匹配方式";
  return (
    `请直接执行卖家精灵 ASIN 关键词分析，目标 ASIN：${asin}（Amazon 美国站）。` +
    "不要再次询问 ASIN，请立即调用卖家精灵工具，按流量顺序抓取前 50 个关键词样本，" +
    `并基于真实数据${task}。` +
    "请先说明数据覆盖范围，再用表格展示关键词、自然位、广告位、月搜索量、月购买量、" +
    "购买率、流量占比和 PPC 建议；随后给出核心词分组、长尾词分组、投放优先级、" +
    "建议匹配方式与验证步骤。必须区分工具事实和 AI 推断；如果需要登录或采集失败，" +
    "明确说明并停止，禁止编造数据。"
  );
}

function sellerSpriteKeywordMinerPrompt(keyword: string): string {
  return (
    `请直接执行卖家精灵关键词挖掘，种子词：${keyword}（Amazon 美国站）。` +
    "不要询问 ASIN，也不要改用 ASIN 反查；请立即调用关键词挖掘工具，按卖家精灵页面默认排序抓取前 50 条。" +
    "请先说明种子词、排序方式、采集数量与页面总结果数，再用表格展示关键词、中文释义、相关度、" +
    "月搜索量、月购买量、购买率、SPR、商品数、广告竞品数和 PPC 区间。随后按核心大词、场景词、" +
    "属性词、人群/设备词和高意向长尾词分组，给出建议投放优先级、匹配方式、否定词风险及首轮测试方案。" +
    "必须区分工具事实和 AI 推断；如果需要登录或采集失败，明确说明并停止，禁止编造数据。"
  );
}

function sellerSpriteAbaResearchPrompt(query: string, queryType: "keyword" | "asin"): string {
  const subject = queryType === "asin" ? `ASIN：${query}` : `关键词：${query}`;
  const analysis = queryType === "asin"
    ? "还原该 ASIN 覆盖的搜索需求、核心市场、增长词与可延伸产品机会"
    : "识别该关键词下的主流产品需求、增长细分市场、竞争集中度与可进入机会";
  return (
    `请直接执行卖家精灵 ABA 数据选品，查询类型：${queryType}，${subject}（Amazon 美国站）。` +
    "请立即调用 ABA 数据选品工具，使用最新可用周，按现排名升序读取前 50 条；不要改用关键词挖掘或 ASIN 反查工具。" +
    "请先说明查询条件、ABA 周期、采集数量和页面总结果数，再用表格展示关键词、中文释义、周搜索量、" +
    "当前排名、1/4/12 周历史排名及变化、展示量、点击量、PPC、SPR、标题密度、前三商品点击/转化占比、" +
    `头部品牌和类目集中度。随后${analysis}，给出机会分组、需求趋势、竞争风险、选品优先级和下一步验证方案。` +
    "请再选择最值得关注的 3 个关键词，分别展示前三 ASIN 商品卡片：用 Markdown 图片显示商品图，" +
    "ASIN 链接到 Amazon，并列出标题、品牌、价格、评分、评论数、留评率、近 30 天销量、点击占比和转化占比；" +
    "每件商品使用三级标题、图片和 Markdown 列表，不要使用横向表格或 HTML 标签；" +
    "评分和留评率必须分开，未返回的字段显示“—”。" +
    "必须区分工具事实和 AI 推断；排名变化正数表示改善、负数表示下降；采集失败时停止并说明原因，禁止编造数据。"
  );
}

function AiAssistantWorkspace({ defaultAsin }: { defaultAsin?: string }) {
  const [chatId, setChatId] = useState<string | null>(null);
  const [messages, setMessages] = useState<AssistantMessage[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [activity, setActivity] = useState("等待提问");
  const [attachments, setAttachments] = useState<AssistantAttachment[]>([]);
  const [uploading, setUploading] = useState(false);
  const [draggingFiles, setDraggingFiles] = useState(false);
  const [attachmentError, setAttachmentError] = useState<string | null>(null);
  const [previewAttachment, setPreviewAttachment] = useState<AssistantAttachment | null>(null);
  const [showScrollToLatest, setShowScrollToLatest] = useState(false);
  const messageListRef = useRef<HTMLDivElement>(null);
  const shouldFollowLatestRef = useRef(true);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const pendingAttachmentsRef = useRef<AssistantAttachment[]>([]);
  const normalizedAsin = defaultAsin?.trim().toUpperCase();
  const presets = useMemo<AssistantPreset[]>(() => {
    const asin = normalizedAsin && /^[A-Z0-9]{10}$/.test(normalizedAsin)
      ? normalizedAsin
      : null;
    const fullPrompt = asin
      ? sellerSpriteAnalysisPrompt(asin, "full")
      : "我想执行卖家精灵 ASIN 关键词分析，请先问我要一个 10 位 Amazon US ASIN。";
    const longTailPrompt = asin
      ? sellerSpriteAnalysisPrompt(asin, "long_tail")
      : "我想分析高意向长尾词，请先问我要一个 10 位 Amazon US ASIN。";
    return [
      {
        label: asin
          ? `卖家精灵：一键分析 ${asin}`
          : "卖家精灵：指定 ASIN 关键词分析",
        prompt: fullPrompt,
        featured: true,
      },
      {
        label: asin
          ? `卖家精灵：挖掘 ${asin} 长尾词`
          : "卖家精灵：指定 ASIN 长尾词分析",
        prompt: longTailPrompt,
      },
      {
        label: "卖家精灵：挖掘 phone stand 前 50 词",
        prompt: sellerSpriteKeywordMinerPrompt("phone stand"),
      },
      {
        label: "ABA 选品：关键词 phone stand",
        prompt: sellerSpriteAbaResearchPrompt("phone stand", "keyword"),
      },
      {
        label: "ABA 选品：ASIN B06XZTZ7GB",
        prompt: sellerSpriteAbaResearchPrompt("B06XZTZ7GB", "asin"),
      },
      {
        label: "领星：查询全部店铺与只读能力",
        prompt: "请通过领星 MCP 查询当前用户全部店铺，并说明现有只读数据能力。",
      },
      {
        label: "领星：查询过去 30 天销量概览",
        prompt: "请通过领星查询过去 30 天全部店铺的销售件数和销售额，统一按 USD 汇总。",
      },
      {
        label: "通用：整理产品方案与验收清单",
        prompt: "帮我把下面这段需求整理成产品方案、实施步骤和验收清单。",
      },
    ];
  }, [normalizedAsin]);

  useEffect(() => {
    const messageList = messageListRef.current;
    if (!messageList || !shouldFollowLatestRef.current) return;
    const animationFrame = window.requestAnimationFrame(() => {
      if (!shouldFollowLatestRef.current) return;
      messageList.scrollTop = messageList.scrollHeight;
    });
    return () => window.cancelAnimationFrame(animationFrame);
  }, [messages, activity]);

  function handleMessageListScroll() {
    const messageList = messageListRef.current;
    if (!messageList) return;
    const distanceToBottom = messageList.scrollHeight
      - messageList.scrollTop
      - messageList.clientHeight;
    const shouldFollow = distanceToBottom <= assistantScrollBottomThreshold;
    shouldFollowLatestRef.current = shouldFollow;
    setShowScrollToLatest(!shouldFollow && messages.length > 0);
  }

  function scrollToLatest() {
    const messageList = messageListRef.current;
    shouldFollowLatestRef.current = true;
    setShowScrollToLatest(false);
    if (messageList) messageList.scrollTop = messageList.scrollHeight;
  }

  useEffect(() => () => {
    if (chatId) {
      void fetch(`/api/assistant/${chatId}/close`, { method: "POST", keepalive: true });
    }
  }, [chatId]);

  useEffect(() => {
    pendingAttachmentsRef.current = attachments;
  }, [attachments]);

  useEffect(() => () => {
    for (const attachment of pendingAttachmentsRef.current) {
      void fetch(assistantAttachmentUrl(attachment), { method: "DELETE", keepalive: true });
    }
  }, []);

  async function uploadFiles(files: File[]) {
    if (streaming || uploading || files.length === 0) return;
    const capacity = maxAssistantAttachments - attachments.length;
    if (capacity <= 0) {
      setAttachmentError(`每次最多上传 ${maxAssistantAttachments} 个附件。`);
      return;
    }
    const selected = files.slice(0, capacity);
    if (selected.length < files.length) {
      setAttachmentError(`已达到上限，本次只添加前 ${selected.length} 个附件。`);
    } else {
      setAttachmentError(null);
    }
    setUploading(true);
    const uploaded: AssistantAttachment[] = [];
    try {
      for (const file of selected) {
        const body = new FormData();
        body.append("file", file);
        const response = await fetch("/api/assistant/files", { method: "POST", body });
        if (!response.ok) {
          const payload = (await response.json().catch(() => ({}))) as { detail?: string };
          throw new Error(payload.detail || `${file.name} 上传失败（${response.status}）`);
        }
        uploaded.push(await response.json() as AssistantAttachment);
      }
      setAttachments((current) => [...current, ...uploaded]);
    } catch (reason) {
      for (const attachment of uploaded) {
        void fetch(assistantAttachmentUrl(attachment), { method: "DELETE" });
      }
      setAttachmentError(reason instanceof Error ? reason.message : "附件上传失败");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  function removeAttachment(attachment: AssistantAttachment) {
    setAttachments((current) => current.filter((item) => item.id !== attachment.id));
    if (previewAttachment?.id === attachment.id) setPreviewAttachment(null);
    void fetch(assistantAttachmentUrl(attachment), { method: "DELETE" });
  }

  function handlePaste(event: ReactClipboardEvent<HTMLTextAreaElement>) {
    const files = [...event.clipboardData.items]
      .filter((item) => item.kind === "file")
      .map((item) => item.getAsFile())
      .filter((file): file is File => file !== null);
    if (files.length > 0) {
      event.preventDefault();
      void uploadFiles(files);
    }
  }

  function handleDrop(event: ReactDragEvent<HTMLFormElement>) {
    event.preventDefault();
    setDraggingFiles(false);
    void uploadFiles([...event.dataTransfer.files]);
  }

  async function sendMessage(text: string) {
    const message = text.trim();
    const messageAttachments = [...attachments];
    if ((!message && messageAttachments.length === 0) || streaming || uploading) return;
    const userMessage: AssistantMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: message || "请分析我上传的附件。",
      attachments: messageAttachments,
    };
    const assistantId = crypto.randomUUID();
    shouldFollowLatestRef.current = true;
    setShowScrollToLatest(false);
    setMessages((current) => [
      ...current,
      userMessage,
      { id: assistantId, role: "assistant", content: "", sources: [] },
    ]);
    setInput("");
    setAttachments([]);
    pendingAttachmentsRef.current = [];
    setAttachmentError(null);
    setStreaming(true);
    setActivity("正在连接 Codex App Server…");

    try {
      const response = await fetch("/api/assistant/messages", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message,
          chat_id: chatId,
          attachments: messageAttachments.map((attachment) => attachment.id),
        }),
      });
      if (!response.ok || !response.body) {
        const payload = (await response.json().catch(() => ({}))) as { detail?: string };
        throw new Error(payload.detail || `AI 请求失败（${response.status}）`);
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let streamDone = false;
      while (!streamDone) {
        const chunk = await reader.read();
        streamDone = chunk.done;
        buffer += decoder.decode(chunk.value ?? new Uint8Array(), { stream: !streamDone });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.trim()) continue;
          const event = JSON.parse(line) as AssistantStreamEvent;
          if (event.type === "session" && event.chat_id) setChatId(event.chat_id);
          if (event.type === "delta" && event.delta) {
            setMessages((current) => current.map((item) => (
              item.id === assistantId ? { ...item, content: item.content + event.delta } : item
            )));
            setActivity("正在流式生成分析…");
          }
          if (event.type === "tool") setActivity(event.message || "正在读取数据…");
          if (event.type === "search") {
            setActivity(event.message || (event.status === "completed" ? "联网搜索完成" : "正在联网搜索…"));
            if (event.sources?.length) {
              setMessages((current) => current.map((item) => (
                item.id === assistantId
                  ? { ...item, sources: mergeAssistantSources(item.sources, event.sources) }
                  : item
              )));
            }
          }
          if (event.type === "done") setActivity("分析完成");
          if (event.type === "error") throw new Error(event.message || "AI 分析失败");
        }
      }
    } catch (reason) {
      const errorText = reason instanceof Error ? reason.message : "AI 分析失败";
      setMessages((current) => current.map((item) => (
        item.id === assistantId
          ? { ...item, content: item.content || `请求失败：${errorText}` }
          : item
      )));
      setActivity("请求失败");
    } finally {
      setStreaming(false);
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void sendMessage(input);
  }

  function handleComposerKeyDown(event: ReactKeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void sendMessage(input);
    }
  }

  function newConversation() {
    for (const attachment of attachments) {
      void fetch(assistantAttachmentUrl(attachment), { method: "DELETE" });
    }
    pendingAttachmentsRef.current = [];
    setChatId(null);
    setMessages([]);
    setAttachments([]);
    setPreviewAttachment(null);
    setAttachmentError(null);
    setActivity("等待提问");
    shouldFollowLatestRef.current = true;
    setShowScrollToLatest(false);
  }

  return (
    <div className="ai-workspace">
      <section className="panel ai-chat-panel">
        <header className="ai-chat-header">
          <div>
            <span className="panel-kicker">CODEX + BUSINESS DATA</span>
            <h2>AI 助手</h2>
            <p>可联网搜索，也能读取领星、卖家精灵数据，并分析图片和业务文档。</p>
          </div>
          <div className="ai-chat-status">
            <span className={streaming ? "working" : ""} />
            <small>{activity}</small>
            <button type="button" onClick={newConversation} disabled={streaming}>新会话</button>
          </div>
        </header>

        {messages.length === 0 && (
          <div className="ai-preset-list">
            <small>推荐问题</small>
            <div>{presets.map((preset) => (
              <button
                type="button"
                className={preset.featured ? "featured" : undefined}
                key={preset.label}
                disabled={streaming}
                onClick={() => void sendMessage(preset.prompt)}
              >
                {preset.label}
              </button>
            ))}</div>
          </div>
        )}

        <div className="ai-message-area">
          <div className="ai-message-list" ref={messageListRef} onScroll={handleMessageListScroll}>
            {messages.length === 0 && (
              <div className="ai-empty-message">
                <MessageSquareText size={27} />
                <strong>直接问我任何问题</strong>
                <p>既能讨论运营、数据和产品方案，也能按需读取领星与卖家精灵的真实数据。</p>
              </div>
            )}
            {messages.map((message) => (
              <article className={`ai-message ${message.role}`} key={message.id}>
              <small>{message.role === "user" ? "你" : "AI 助手"}</small>
              {message.attachments && message.attachments.length > 0 && (
                <div className="ai-message-attachments">
                  {message.attachments.map((attachment) => attachment.kind === "image" ? (
                    <button
                      type="button"
                      className="ai-message-image"
                      key={attachment.id}
                      onClick={() => setPreviewAttachment(attachment)}
                      aria-label={`预览 ${attachment.name}`}
                    >
                      <img src={assistantAttachmentUrl(attachment)} alt={attachment.name} />
                    </button>
                  ) : (
                    <a
                      className="ai-message-file"
                      href={assistantAttachmentUrl(attachment)}
                      target="_blank"
                      rel="noreferrer"
                      key={attachment.id}
                    >
                      <AssistantAttachmentIcon kind={attachment.kind} />
                      <span>{attachment.name}</span>
                    </a>
                  ))}
                </div>
              )}
              <div className="ai-markdown">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  rehypePlugins={[rehypeSanitize]}
                  components={{
                    a: ({ children, ...props }) => (
                      <a {...props} target="_blank" rel="noreferrer">{children}</a>
                    ),
                    img: ({ alt, src }) => {
                      const safeSrc = safeAssistantImageUrl(src);
                      return safeSrc ? (
                        <span
                          className="ai-markdown-image"
                        >
                          <img
                            src={safeSrc}
                            alt={alt || "商品图片"}
                            loading="lazy"
                            referrerPolicy="no-referrer"
                          />
                        </span>
                      ) : null;
                    },
                  }}
                >
                  {message.content || (streaming ? activity : "正在分析…")}
                </ReactMarkdown>
              </div>
              {message.role === "assistant" && mergeAssistantSources(
                message.sources,
                markdownSources(message.content),
              ).length > 0 && (
                <div className="ai-source-section">
                  <strong><Globe2 size={13} />参考来源</strong>
                  <div className="ai-source-list">
                    {mergeAssistantSources(message.sources, markdownSources(message.content)).map((source) => (
                      <a href={source.url} target="_blank" rel="noreferrer" key={source.url}>
                        <span>{source.title}</span>
                        <small>{new URL(source.url).hostname}</small>
                        <ExternalLink size={12} />
                      </a>
                    ))}
                  </div>
                </div>
              )}
              </article>
            ))}
          </div>
          {showScrollToLatest && (
            <button type="button" className="ai-scroll-latest" onClick={scrollToLatest}>
              <ArrowDown size={14} />
              回到底部
            </button>
          )}
        </div>

        <form
          className={`ai-composer ${draggingFiles ? "dragging" : ""}`}
          onSubmit={submit}
          onDragEnter={(event) => { event.preventDefault(); setDraggingFiles(true); }}
          onDragOver={(event) => event.preventDefault()}
          onDragLeave={(event) => {
            if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDraggingFiles(false);
          }}
          onDrop={handleDrop}
        >
          {draggingFiles && <div className="ai-drop-overlay"><Upload size={18} />松开即可上传附件</div>}
          <input
            ref={fileInputRef}
            className="ai-file-input"
            type="file"
            multiple
            accept="image/png,image/jpeg,image/webp,image/gif,.pdf,.docx,.xlsx,.xls,.csv,.tsv,.txt,.md,.json,.jsonl,.yaml,.yml,.log"
            onChange={(event) => void uploadFiles([...event.target.files ?? []])}
          />
          {attachments.length > 0 && (
            <div className="ai-attachment-tray">
              {attachments.map((attachment) => (
                <div className="ai-attachment-chip" key={attachment.id}>
                  {attachment.kind === "image" ? (
                    <button type="button" className="ai-chip-preview" onClick={() => setPreviewAttachment(attachment)}>
                      <img src={assistantAttachmentUrl(attachment)} alt="" />
                    </button>
                  ) : <AssistantAttachmentIcon kind={attachment.kind} />}
                  <span><strong>{attachment.name}</strong><small>{formatFileSize(attachment.size)}</small></span>
                  <button type="button" className="ai-chip-remove" onClick={() => removeAttachment(attachment)} aria-label={`移除 ${attachment.name}`}>
                    <X size={13} />
                  </button>
                </div>
              ))}
            </div>
          )}
          {attachmentError && <div className="ai-attachment-error">{attachmentError}</div>}
          <div className="ai-composer-row">
            <button
              type="button"
              className="ai-attach-button"
              onClick={() => fileInputRef.current?.click()}
              disabled={streaming || uploading || attachments.length >= maxAssistantAttachments}
              aria-label="上传图片或文档"
              title="上传图片、PDF、Word、Excel 或文本文件"
            >
              {uploading ? <LoaderCircle className="spin" size={18} /> : <Paperclip size={18} />}
            </button>
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleComposerKeyDown}
              onPaste={handlePaste}
              placeholder="问业务数据、搜索最新信息，或上传图片和文档…"
              disabled={streaming}
              maxLength={3000}
              rows={1}
              autoFocus
            />
            <button
              className="ai-send-button"
              type="submit"
              disabled={streaming || uploading || (!input.trim() && attachments.length === 0)}
              aria-label="发送消息"
            >
              {streaming ? <LoaderCircle className="spin" size={18} /> : <Send size={18} />}
            </button>
          </div>
          <small className="ai-composer-hint">Enter 发送，Shift + Enter 换行 · 最多 8 个附件，单个 25 MB</small>
        </form>
        {previewAttachment?.kind === "image" && (
          <div className="ai-image-preview-backdrop" role="presentation" onMouseDown={() => setPreviewAttachment(null)}>
            <div className="ai-image-preview" role="dialog" aria-modal="true" aria-label={`预览 ${previewAttachment.name}`} onMouseDown={(event) => event.stopPropagation()}>
              <button type="button" onClick={() => setPreviewAttachment(null)} aria-label="关闭图片预览"><X size={18} /></button>
              <img src={assistantAttachmentUrl(previewAttachment)} alt={previewAttachment.name} />
              <span>{previewAttachment.name}</span>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}


function AlertItem({ alert }: { alert: DashboardAlert }) {
  return (
    <div className={`alert-row ${alert.severity}`}>
      <span className="alert-icon">
        {alert.severity === "info" ? <Sparkles size={17} /> : <AlertTriangle size={17} />}
      </span>
      <div>
        <strong>{alert.title}</strong>
        <p>{alert.detail}</p>
      </div>
      <ChevronRight size={18} />
    </div>
  );
}


function StoreForm({ onCreated }: { onCreated: (store: Store) => void }) {
  const [name, setName] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const store = await api<Store>("/api/stores", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          marketplace: "US",
          timezone: "America/Los_Angeles",
          currency: "USD",
        }),
      });
      setName("");
      onCreated(store);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "创建店铺失败");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="onboarding-form" onSubmit={submit}>
      <div className="form-copy">
        <span className="step-number">01</span>
        <div>
          <strong>接入试点店铺</strong>
          <p>第一期固定美国站、洛杉矶时区和 USD。</p>
        </div>
      </div>
      <div className="inline-fields">
        <label>
          <span>店铺名称</span>
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="例如：美国主店"
            required
          />
        </label>
        <button className="primary-button" disabled={submitting}>
          {submitting ? <LoaderCircle className="spin" size={17} /> : <Plus size={17} />}
          创建店铺
        </button>
      </div>
      {error && <p className="form-error">{error}</p>}
    </form>
  );
}


function ProductForm({
  stores,
  onCreated,
}: {
  stores: Store[];
  onCreated: (product: Product) => void;
}) {
  const [storeId, setStoreId] = useState(stores[0]?.id ?? "");
  const [asin, setAsin] = useState("");
  const [sku, setSku] = useState("");
  const [price, setPrice] = useState("");
  const [cost, setCost] = useState("");
  const [budget, setBudget] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!storeId && stores[0]) setStoreId(stores[0].id);
  }, [storeId, stores]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const product = await api<Product>("/api/products", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          store_id: storeId,
          asin,
          sku: sku || null,
          lifecycle_stage: "exploration",
          automation_level: "L0",
          economics: {
            price: price || null,
            landed_cost: cost || null,
            amazon_fees: null,
            shipping_cost: null,
            refund_rate: null,
            target_margin: null,
            max_daily_ad_budget: budget || null,
            max_promotion_loss: null,
          },
        }),
      });
      setAsin("");
      setSku("");
      setPrice("");
      setCost("");
      setBudget("");
      onCreated(product);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "创建 ASIN 失败");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="onboarding-form product-form" onSubmit={submit}>
      <div className="form-copy">
        <span className="step-number">02</span>
        <div>
          <strong>添加首个试点 ASIN</strong>
          <p>经济参数不完整时只分析，不进行利润型决策。</p>
        </div>
      </div>
      <div className="product-fields">
        <label>
          <span>店铺</span>
          <select value={storeId} onChange={(event) => setStoreId(event.target.value)}>
            {stores.map((store) => (
              <option key={store.id} value={store.id}>
                {store.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>ASIN</span>
          <input
            value={asin}
            onChange={(event) => setAsin(event.target.value.toUpperCase())}
            placeholder="B0XXXXXXXX"
            maxLength={10}
            pattern="[A-Za-z0-9]{10}"
            required
          />
        </label>
        <label>
          <span>SKU</span>
          <input value={sku} onChange={(event) => setSku(event.target.value)} placeholder="可选" />
        </label>
        <label>
          <span>售价 USD</span>
          <input
            type="number"
            min="0"
            step="0.01"
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            placeholder="0.00"
          />
        </label>
        <label>
          <span>落地成本 USD</span>
          <input
            type="number"
            min="0"
            step="0.01"
            value={cost}
            onChange={(event) => setCost(event.target.value)}
            placeholder="0.00"
          />
        </label>
        <label>
          <span>日预算上限</span>
          <input
            type="number"
            min="0"
            step="0.01"
            value={budget}
            onChange={(event) => setBudget(event.target.value)}
            placeholder="0.00"
          />
        </label>
      </div>
      <div className="form-actions">
        {error && <p className="form-error">{error}</p>}
        <button className="primary-button" disabled={submitting || !storeId}>
          {submitting ? <LoaderCircle className="spin" size={17} /> : <Plus size={17} />}
          添加 ASIN
        </button>
      </div>
    </form>
  );
}


function ProductRow({
  product,
  importing,
  onImport,
}: {
  product: Product;
  importing: boolean;
  onImport: (product: Product, file: File) => void;
}) {
  const economicsReady = Boolean(
    product.economics?.price &&
      product.economics?.landed_cost &&
      product.economics?.max_daily_ad_budget,
  );
  return (
    <div className="product-row">
      <div className="product-identity">
        <span className="product-avatar">{product.asin.slice(-2)}</span>
        <div>
          <strong>{product.asin}</strong>
          <p>{product.title || product.sku || "等待补充产品标题"}</p>
        </div>
      </div>
      <div className="product-cell">
        <small>策略阶段</small>
        <span className={`stage-tag ${product.lifecycle_stage}`}>
          {stageLabels[product.lifecycle_stage] ?? product.lifecycle_stage}
        </span>
      </div>
      <div className="product-cell">
        <small>自动化</small>
        <strong>{product.automation_level}</strong>
      </div>
      <div className="product-cell">
        <small>关键词</small>
        <strong>{product.keyword_count.toLocaleString()}</strong>
      </div>
      <div className="product-cell">
        <small>经济模型</small>
        <span className={economicsReady ? "good-text" : "warning-text"}>
          {economicsReady ? "基础参数已录入" : "待补全"}
        </span>
      </div>
      <label className={`upload-button ${importing ? "disabled" : ""}`}>
        {importing ? <LoaderCircle className="spin" size={16} /> : <Upload size={16} />}
        {importing ? "导入中" : "导入关键词"}
        <input
          type="file"
          accept="application/json,.json"
          disabled={importing}
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) onImport(product, file);
            event.currentTarget.value = "";
          }}
        />
      </label>
    </div>
  );
}


function PageIntro({
  kicker,
  title,
  description,
  icon,
}: {
  kicker: string;
  title: string;
  description: string;
  icon: ReactNode;
}) {
  return (
    <section className="page-intro">
      <span className="page-intro-icon">{icon}</span>
      <div>
        <span className="panel-kicker">{kicker}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
    </section>
  );
}


function ProductsPanel({
  products,
  importingProductId,
  onImport,
  onAdd,
}: {
  products: Product[];
  importingProductId: string | null;
  onImport: (product: Product, file: File) => void;
  onAdd?: () => void;
}) {
  return (
    <section className="panel products-panel">
      <div className="panel-heading">
        <div><span className="panel-kicker">ASIN OPERATIONS</span><h2>ASIN 运营中心</h2></div>
        {onAdd && (
          <button className="secondary-button" onClick={onAdd}>
            <Plus size={16} /> 添加 ASIN
          </button>
        )}
      </div>
      {products.length ? (
        <div className="product-list">
          {products.map((product) => (
            <ProductRow
              key={product.id}
              product={product}
              importing={importingProductId === product.id}
              onImport={onImport}
            />
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <span><Target size={24} /></span>
          <strong>还没有运营中的 ASIN</strong>
          <p>先接入试点产品，系统才能建立关键词、广告和效果观察对象。</p>
        </div>
      )}
    </section>
  );
}


function OperatingLoop() {
  return (
    <section className="panel loop-panel">
      <div className="panel-heading">
        <div><span className="panel-kicker">OPERATING LOOP</span><h2>持续优化闭环</h2></div>
        <span className="read-only-tag"><ShieldCheck size={14} /> 当前只读</span>
      </div>
      <div className="loop-track">
        {[
          [Database, "01", "采集", "领星 · 卖家精灵 · ABA"],
          [BarChart3, "02", "计算", "指标 · 利润 · 数据质量"],
          [Bot, "03", "分析", "规则 + Codex 结构化提案"],
          [ShieldCheck, "04", "审批", "风险护栏 · 人工确认"],
          [Activity, "05", "观察", "回读 · 3/7/14 天验证"],
        ].map(([Icon, number, title, note], index) => {
          const StepIcon = Icon as typeof Database;
          return (
            <div className="loop-step" key={String(number)}>
              <span className="loop-icon"><StepIcon size={19} /></span>
              <small>{String(number)}</small>
              <strong>{String(title)}</strong>
              <p>{String(note)}</p>
              {index < 4 && <ArrowRight className="loop-arrow" size={18} />}
            </div>
          );
        })}
      </div>
    </section>
  );
}


function ChangeSetsPanel({ changeSets }: { changeSets: ChangeSet[] }) {
  return (
    <section className="panel proposal-panel">
      <div className="panel-heading">
        <div><span className="panel-kicker">CHANGESETS</span><h2>结构化变更单</h2></div>
        <span className="count-badge">{changeSets.length}</span>
      </div>
      {changeSets.length ? (
        <div className="proposal-list">
          {changeSets.map((changeSet) => (
            <article key={changeSet.id}>
              <span className={`risk-pill ${changeSet.risk_level}`}>{changeSet.risk_level}</span>
              <div>
                <strong>{changeSet.product_asin} · {changeSet.summary}</strong>
                <p>{changeSet.actions.length} 个原子动作 · {stageLabels[changeSet.strategy_stage]}</p>
              </div>
              <span className="status-pill">{changeSet.status}</span>
            </article>
          ))}
        </div>
      ) : (
        <div className="empty-proposals">
          <FileJson size={22} />
          <div>
            <strong>还没有可执行提案</strong>
            <p>领星历史数据接入后，规则与 Codex 将只生成通过 Schema 校验的 ChangeSet。</p>
          </div>
        </div>
      )}
    </section>
  );
}


function formatNumber(value: number | null): string {
  return value === null ? "—" : value.toLocaleString();
}


function KeywordTable({ keywords, loading }: { keywords: KeywordSnapshot[]; loading: boolean }) {
  if (loading) {
    return <div className="table-loading"><LoaderCircle className="spin" size={21} />正在读取关键词快照…</div>;
  }
  if (!keywords.length) {
    return (
      <div className="empty-state keyword-empty">
        <span><Search size={24} /></span>
        <strong>这个 ASIN 还没有关键词数据</strong>
        <p>前往“数据连接”导入卖家精灵代理生成的 raw-data.json。</p>
      </div>
    );
  }
  return (
    <div className="keyword-table-wrap">
      <table className="keyword-table">
        <thead>
          <tr>
            <th>关键词</th>
            <th>自然位</th>
            <th>广告位</th>
            <th>月搜索量</th>
            <th>月购买量</th>
            <th>购买率</th>
            <th>流量占比</th>
            <th>PPC 建议</th>
          </tr>
        </thead>
        <tbody>
          {keywords.map((keyword) => (
            <tr key={keyword.keyword}>
              <td><strong>{keyword.keyword}</strong><small>{keyword.translation || "—"}</small></td>
              <td><span className="rank-value">{formatNumber(keyword.natural_rank)}</span></td>
              <td>{formatNumber(keyword.ad_rank)}</td>
              <td>{formatNumber(keyword.monthly_searches)}</td>
              <td>{formatNumber(keyword.monthly_purchases)}</td>
              <td>{keyword.purchase_rate_pct ? `${Number(keyword.purchase_rate_pct).toFixed(2)}%` : "—"}</td>
              <td>{keyword.traffic_share_pct ? `${Number(keyword.traffic_share_pct).toFixed(2)}%` : "—"}</td>
              <td>{keyword.ppc_mid ? `$${Number(keyword.ppc_mid).toFixed(2)}` : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}


function App() {
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [stores, setStores] = useState<Store[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [changeSets, setChangeSets] = useState<ChangeSet[]>([]);
  const [connectorStatuses, setConnectorStatuses] = useState<Record<string, ConnectorStatus>>({});
  const [connectorBusy, setConnectorBusy] = useState<string | null>(null);
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeView, setActiveView] = useState<ViewId>(viewFromHash);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [keywords, setKeywords] = useState<KeywordSnapshot[]>([]);
  const [keywordsLoading, setKeywordsLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [importingProductId, setImportingProductId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const load = useCallback(async (quiet = false) => {
    if (quiet) setRefreshing(true);
    else setLoading(true);
    setError("");
    try {
      const [dashboardResult, storeResult, productResult, changeSetResult, connectorResult] = await Promise.all([
        api<Dashboard>("/api/dashboard"),
        api<Store[]>("/api/stores"),
        api<Product[]>("/api/products"),
        api<ChangeSet[]>("/api/change-sets"),
        api<ConnectorStatus[]>("/api/connectors/status").catch(() => []),
      ]);
      setDashboard(dashboardResult);
      setStores(storeResult);
      setProducts(productResult);
      setChangeSets(changeSetResult);
      setConnectorStatuses(
        Object.fromEntries(connectorResult.map((connector) => [connector.key, connector])),
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "无法连接后端服务");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    if (window.location.hash === "#assistant") {
      window.history.replaceState(null, "", "#overview");
    }
    void load();
  }, [load]);

  useEffect(() => {
    const handleHashChange = () => {
      setActiveView(viewFromHash());
      setMobileMenuOpen(false);
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  useEffect(() => {
    if (!selectedProductId && products[0]) setSelectedProductId(products[0].id);
    if (selectedProductId && !products.some((product) => product.id === selectedProductId)) {
      setSelectedProductId(products[0]?.id ?? "");
    }
  }, [products, selectedProductId]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(""), 3200);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    if (!assistantOpen && !mobileMenuOpen) return;
    const previousOverflow = document.body.style.overflow;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (assistantOpen) setAssistantOpen(false);
      else setMobileMenuOpen(false);
    };
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [assistantOpen, mobileMenuOpen]);

  useEffect(() => {
    const desktop = window.matchMedia("(min-width: 861px)");
    const handleDesktop = (event: MediaQueryListEvent) => {
      if (event.matches) setMobileMenuOpen(false);
    };
    desktop.addEventListener("change", handleDesktop);
    return () => desktop.removeEventListener("change", handleDesktop);
  }, []);

  const dataSources = useMemo(() => {
    return (dashboard?.data_sources ?? []).map((source): DataSourceStatus => {
      const connector = connectorStatuses[source.key];
      return connector
        ? { ...source, label: connector.label, status: connector.status, detail: connector.detail }
        : source;
    });
  }, [dashboard, connectorStatuses]);

  const readySources = useMemo(
    () => dataSources.filter((source) => source.status === "ready").length,
    [dataSources],
  );
  const mcpStatus = connectorStatuses.lingxing_mcp;

  async function runConnectorAction(key: string) {
    if (key === "sellersprite") {
      const product = products.find((item) => item.id === selectedProductId) ?? products[0];
      if (!product) {
        setToast("请先添加一个试点 ASIN，再启动卖家精灵采集");
        navigate("products");
        return;
      }
      setConnectorBusy(key);
      setError("");
      try {
        const result = await api<SellerSpriteCollection>("/api/connectors/sellersprite/collect", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ asin: product.asin, filter_preset: "all", max_keywords: 50 }),
        });
        setToast(result.message);
        const current = await api<ConnectorStatus>("/api/connectors/sellersprite/probe", {
          method: "POST",
        });
        setConnectorStatuses((statuses) => ({ ...statuses, sellersprite: current }));
      } catch (reason) {
        setError(reason instanceof Error ? reason.message : "卖家精灵采集启动失败");
      } finally {
        setConnectorBusy(null);
      }
      return;
    }

    setConnectorBusy(key);
    setError("");
    try {
      const status = await api<ConnectorStatus>(`/api/connectors/${key}/probe`, {
        method: "POST",
      });
      setConnectorStatuses((statuses) => ({ ...statuses, [key]: status }));
      setToast(status.reachable ? `${status.label}连接检测成功` : status.detail);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "连接检测失败");
    } finally {
      setConnectorBusy(null);
    }
  }

  const loadKeywords = useCallback(async (productId: string) => {
    if (!productId) {
      setKeywords([]);
      return;
    }
    setKeywordsLoading(true);
    try {
      setKeywords(await api<KeywordSnapshot[]>(`/api/products/${productId}/keywords?limit=500`));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "关键词读取失败");
    } finally {
      setKeywordsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (activeView === "keywords" && selectedProductId) {
      void loadKeywords(selectedProductId);
    }
  }, [activeView, loadKeywords, selectedProductId]);

  function navigate(view: ViewId) {
    setMobileMenuOpen(false);
    setActiveView(view);
    if (window.location.hash !== `#${view}`) window.location.hash = view;
    else window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function importSellerSprite(product: Product, file: File) {
    setImportingProductId(product.id);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const result = await api<SellerSpriteImport>(
        `/api/products/${product.id}/imports/sellersprite`,
        { method: "POST", body: form },
      );
      setToast(
        result.duplicate
          ? `${product.asin} 的这份快照已经导入过`
          : `已为 ${product.asin} 导入 ${result.row_count} 个关键词`,
      );
      await load(true);
      if (activeView === "keywords" && selectedProductId === product.id) {
        await loadKeywords(product.id);
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "导入失败");
    } finally {
      setImportingProductId(null);
    }
  }

  if (loading) {
    return (
      <div className="loading-screen">
        <span className="brand-mark"><Gauge size={24} /></span>
        <LoaderCircle className="spin" size={28} />
        <p>正在建立广告运营视图…</p>
      </div>
    );
  }

  const selectedProduct = products.find((product) => product.id === selectedProductId) ?? null;

  const productPanel = (
    <ProductsPanel
      products={products}
      importingProductId={importingProductId}
      onImport={(product, file) => void importSellerSprite(product, file)}
      onAdd={() => document.getElementById("add-product")?.scrollIntoView({ behavior: "smooth" })}
    />
  );

  let viewContent: ReactNode;
  if (activeView === "products") {
    viewContent = (
      <>
        <PageIntro
          kicker="ASIN OPERATIONS"
          title="ASIN 运营中心"
          description="每个产品独立管理生命周期、经济边界、关键词资产和自动化等级。"
          icon={<Boxes size={23} />}
        />
        {productPanel}
        <section className="panel compact-onboarding" id="add-product">
          {stores.length ? (
            <ProductForm stores={stores} onCreated={() => void load(true)} />
          ) : (
            <StoreForm onCreated={() => void load(true)} />
          )}
        </section>
      </>
    );
  } else if (activeView === "keywords") {
    viewContent = (
      <>
        <PageIntro
          kicker="KEYWORD WAR ROOM"
          title="关键词作战室"
          description="把自然位、广告位、搜索需求和 PPC 证据放在同一个关键词视图中。"
          icon={<Search size={23} />}
        />
        <section className="panel keyword-panel">
          <div className="panel-heading keyword-toolbar">
            <div>
              <span className="panel-kicker">LATEST SNAPSHOT</span>
              <h2>最新关键词快照</h2>
            </div>
            <label className="compact-select">
              <span>选择 ASIN</span>
              <select
                value={selectedProductId}
                onChange={(event) => setSelectedProductId(event.target.value)}
                disabled={!products.length}
              >
                {!products.length && <option value="">尚无 ASIN</option>}
                {products.map((product) => (
                  <option key={product.id} value={product.id}>{product.asin} · {product.store_name}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="keyword-summary">
            <div><small>当前 ASIN</small><strong>{selectedProduct?.asin ?? "—"}</strong></div>
            <div><small>关键词数量</small><strong>{selectedProduct?.keyword_count ?? 0}</strong></div>
            <div><small>最近导入</small><strong>{selectedProduct?.latest_import_at ? new Date(selectedProduct.latest_import_at).toLocaleDateString("zh-CN") : "—"}</strong></div>
            <button className="secondary-button" onClick={() => navigate("sources")}>
              <Upload size={15} /> 导入新快照
            </button>
          </div>
          <KeywordTable keywords={keywords} loading={keywordsLoading} />
        </section>
      </>
    );
  } else if (activeView === "decisions") {
    viewContent = (
      <>
        <PageIntro
          kicker="AI DECISIONS"
          title="AI 决策中心"
          description="规则先判断数据质量和风险边界，Codex 再解释证据并生成结构化 ChangeSet。"
          icon={<Sparkles size={23} />}
        />
        <div className="decision-grid">
          <section className="panel readiness-panel">
            <div className="panel-heading"><div><span className="panel-kicker">READINESS</span><h2>决策准备度</h2></div><Gauge size={19} /></div>
            <div className="readiness-list">
              <div className="ready"><Check size={16} /><span><strong>产品与关键词事实</strong><small>{products.length} 个 ASIN · {dashboard?.summary.keywords ?? 0} 个关键词</small></span></div>
              <div className={products.every((product) => product.economics?.price && product.economics?.landed_cost) ? "ready" : "waiting"}><CircleDollarSign size={16} /><span><strong>产品经济模型</strong><small>售价、成本和预算边界</small></span></div>
              <div className="waiting"><Database size={16} /><span><strong>领星历史表现</strong><small>等待 60–90 天 SP 数据</small></span></div>
              <div className="waiting"><Bot size={16} /><span><strong>Codex 结构化决策</strong><small>领星数据完成后启用</small></span></div>
            </div>
          </section>
          <section className="panel decision-gate">
            <span className="gate-icon"><ShieldCheck size={24} /></span>
            <span className="panel-kicker">SAFETY GATE</span>
            <h2>当前保持 L0 只读</h2>
            <p>缺少领星表现与归因成熟度时，系统不会生成广告调价建议，更不会执行写入。</p>
            <button className="primary-button" onClick={() => navigate("sources")}>前往配置数据源 <ArrowRight size={15} /></button>
          </section>
        </div>
        <OperatingLoop />
      </>
    );
  } else if (activeView === "changes") {
    viewContent = (
      <>
        <PageIntro
          kicker="PROPOSAL APPROVAL"
          title="提案审批"
          description="所有广告动作都必须说明旧值、新值、证据、风险、观察周期和回滚值。"
          icon={<ShieldCheck size={23} />}
        />
        <section className="metric-grid proposal-metrics">
          <MetricCard icon={<FileJson size={18} />} label="全部提案" value={changeSets.length} note="不可变版本记录" />
          <MetricCard icon={<ShieldCheck size={18} />} label="待审批" value={changeSets.filter((item) => item.status === "proposed").length} note="未批准不会执行" accent />
          <MetricCard icon={<Activity size={18} />} label="执行中" value={changeSets.filter((item) => item.status === "executing").length} note="执行后立即回读" />
        </section>
        <ChangeSetsPanel changeSets={changeSets} />
      </>
    );
  } else if (activeView === "observations") {
    viewContent = (
      <>
        <PageIntro
          kicker="OUTCOME OBSERVATION"
          title="持续观察"
          description="区分 API 执行成功和策略真正有效，并按 3 / 7 / 14 天形成结果结论。"
          icon={<Activity size={23} />}
        />
        <section className="metric-grid proposal-metrics">
          <MetricCard icon={<Activity size={18} />} label="观察中" value={dashboard?.summary.active_observations ?? 0} note="等待指标成熟" accent />
          <MetricCard icon={<Check size={18} />} label="已评估" value={0} note="尚无完成周期" />
          <MetricCard icon={<AlertTriangle size={18} />} label="异常" value={0} note="执行与数据均正常" />
        </section>
        <OperatingLoop />
        <section className="panel observation-empty">
          <span><Activity size={25} /></span>
          <div><strong>还没有进入观察期的变更</strong><p>未来每个已执行 ChangeSet 都会在这里显示基线、当前值、干扰事件和效果结论。</p></div>
        </section>
      </>
    );
  } else if (activeView === "sources") {
    viewContent = (
      <>
        <PageIntro
          kicker="DATA CONNECTIONS"
          title="数据连接"
          description="管理领星、卖家精灵、ABA 和 Codex 的连接状态与数据新鲜度。"
          icon={<Database size={23} />}
        />
        <section className="panel source-page-panel">
          <div className="panel-heading"><div><span className="panel-kicker">CONNECTORS</span><h2>连接器状态</h2></div><span className="count-badge">{readySources}/4</span></div>
          <div className="source-page-grid">
            {dataSources.map((source) => (
              <SourceCard
                key={source.key}
                source={source}
                connector={connectorStatuses[source.key]}
                busy={connectorBusy === source.key}
                onAction={() => void runConnectorAction(source.key)}
              />
            ))}
          </div>
        </section>
        {mcpStatus?.configured && (
          <section className="panel mcp-detail-panel">
            <div className="panel-heading">
              <div><span className="panel-kicker">LINGXING MCP</span><h2>领星 MCP 实时探测</h2></div>
              <button className="secondary-button" onClick={() => void runConnectorAction("lingxing_mcp")} disabled={connectorBusy === "lingxing_mcp"}>
                <RefreshCw className={connectorBusy === "lingxing_mcp" ? "spin" : ""} size={15} />重新探测
              </button>
            </div>
            <div className="mcp-stat-grid">
              <div><small>连接状态</small><strong className={mcpStatus.reachable ? "good-text" : "warning-text"}>{mcpStatus.reachable ? "已连接" : "连接失败"}</strong></div>
              <div><small>可用工具</small><strong>{Number(mcpStatus.metadata.tool_count ?? 0)}</strong></div>
              <div><small>只读工具</small><strong>{Number(mcpStatus.metadata.read_tool_count ?? 0)}</strong></div>
              <div><small>写工具</small><strong>{Number(mcpStatus.metadata.write_tool_count ?? 0)}<em>已禁用</em></strong></div>
              <div><small>授权店铺</small><strong>{Number(mcpStatus.metadata.authorized_shop_count ?? 0)}</strong></div>
              <div><small>关键词排名</small><strong>{mcpStatus.metadata.keyword_rank_available ? "可用" : "不可用"}</strong></div>
            </div>
            <div className="mcp-safety-note"><ShieldCheck size={16} /><span>当前仅执行连接、工具清单和授权店铺探测；广告写工具不会被调用。</span></div>
          </section>
        )}
        <section className="panel connector-note">
          <ShieldCheck size={20} />
          <div><strong>凭证不会进入浏览器或 Codex 上下文</strong><p>领星 MCP Key 只由后端从本地配置文件或环境变量读取。</p></div>
        </section>
      </>
    );
  } else if (activeView === "settings") {
    viewContent = (
      <>
        <PageIntro
          kicker="STRATEGY SETTINGS"
          title="策略设置"
          description="把广告经验配置成可版本化、可回测、可审计的策略边界。"
          icon={<Settings2 size={23} />}
        />
        <section className="strategy-grid">
          {[
            ["竞价调整上限", "±15%", "单次动作超过边界时必须重新审批"],
            ["默认观察窗口", "3 / 7 / 14 天", "证据不足时继续观察，不强制调价"],
            ["自动化等级", "L0", "当前不生成或执行生产写操作"],
            ["推广期主推词", "2–3 个", "集中资源并同时检查库存和利润"],
          ].map(([title, value, note]) => (
            <article className="strategy-card" key={title}>
              <small>DEFAULT POLICY</small><strong>{value}</strong><h3>{title}</h3><p>{note}</p>
            </article>
          ))}
        </section>
        <section className="panel locked-settings">
          <span><ShieldCheck size={22} /></span>
          <div><strong>策略发布暂未开放</strong><p>接入真实试点数据并完成历史回放前，当前参数只作为产品默认边界展示。</p></div>
          <span className="read-only-tag">只读</span>
        </section>
      </>
    );
  } else {
    viewContent = (
      <>
        <section className="hero">
          <div>
            <span className="eyebrow">PILOT WORKSPACE · US</span>
            <h1>把每次广告调整，变成可验证的经营实验。</h1>
            <p>统一数据、生成提案、人工批准、回读执行，并在 3 / 7 / 14 天持续验证结果。</p>
          </div>
          <div className="hero-status">
            <div className="hero-ring"><strong>{readySources}/4</strong><span>数据源就绪</span></div>
            <div><small>当前阶段</small><strong>数据底座</strong><p>下一步：验证领星读接口</p></div>
          </div>
        </section>
        <section className="metric-grid">
          <MetricCard icon={<StoreIcon size={18} />} label="已接入店铺" value={dashboard?.summary.stores ?? 0} note="MVP 从单店铺开始" />
          <MetricCard icon={<Target size={18} />} label="运营 ASIN" value={dashboard?.summary.products ?? 0} note="按产品阶段独立管理" />
          <MetricCard icon={<Search size={18} />} label="关键词资产" value={(dashboard?.summary.keywords ?? 0).toLocaleString()} note="来自最新有效快照" accent />
          <MetricCard icon={<ShieldCheck size={18} />} label="待审批提案" value={dashboard?.summary.pending_change_sets ?? 0} note="未批准不会执行" />
          <MetricCard icon={<Activity size={18} />} label="观察中" value={dashboard?.summary.active_observations ?? 0} note="3 / 7 / 14 天验证" />
        </section>
        <div className="dashboard-grid">
          <section className="panel alerts-panel">
            <div className="panel-heading"><div><span className="panel-kicker">NEXT ACTION</span><h2>现在需要处理</h2></div><span className="count-badge">{dashboard?.alerts.length ?? 0}</span></div>
            <div className="alert-list">{dashboard?.alerts.map((alert) => <AlertItem key={alert.title} alert={alert} />)}</div>
          </section>
          <section className="panel source-panel">
            <div className="panel-heading"><div><span className="panel-kicker">DATA SOURCES</span><h2>数据连接</h2></div><button className="text-button" onClick={() => navigate("sources")}>查看全部 <ArrowRight size={14} /></button></div>
            <div className="source-list">
              {dataSources.map((source) => (
                <SourceCard
                  key={source.key}
                  source={source}
                  connector={connectorStatuses[source.key]}
                  busy={connectorBusy === source.key}
                  onAction={() => void runConnectorAction(source.key)}
                />
              ))}
            </div>
          </section>
        </div>
        {(stores.length === 0 || products.length === 0) && (
          <section className="panel onboarding-panel">
            <div className="panel-heading onboarding-heading"><div><span className="panel-kicker">PILOT SETUP</span><h2>建立首个试点</h2></div><p>凭证后配，先把店铺、产品与经济边界放进系统。</p></div>
            {stores.length === 0 && <StoreForm onCreated={() => void load(true)} />}
            {stores.length > 0 && products.length === 0 && <ProductForm stores={stores} onCreated={() => void load(true)} />}
          </section>
        )}
        <ProductsPanel products={products} importingProductId={importingProductId} onImport={(product, file) => void importSellerSprite(product, file)} onAdd={() => navigate("products")} />
        <OperatingLoop />
        <ChangeSetsPanel changeSets={changeSets} />
      </>
    );
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenuOpen ? "open" : ""}`} aria-label="主导航">
        <div className="brand">
          <span className="brand-mark"><Gauge size={22} /></span>
          <div>
            <strong>AdPilot</strong>
            <small>广告智能运营</small>
          </div>
        </div>
        <button
          type="button"
          className="mobile-sidebar-close"
          aria-label="收起导航菜单"
          onClick={() => setMobileMenuOpen(false)}
        >
          <X size={18} />
        </button>
        <nav>
          {[
            ["overview", LayoutDashboard, "运营总览"],
            ["products", Boxes, "ASIN 中心"],
            ["keywords", Search, "关键词作战室"],
            ["decisions", Sparkles, "AI 决策"],
            ["changes", ShieldCheck, "提案审批"],
            ["observations", Activity, "持续观察"],
          ].map(([view, Icon, label]) => {
            const NavIcon = Icon as typeof LayoutDashboard;
            return (
              <button
                type="button"
                key={String(view)}
                className={activeView === view ? "active" : ""}
                aria-current={activeView === view ? "page" : undefined}
                onClick={() => navigate(view as ViewId)}
              >
                <NavIcon size={18} />{String(label)}
              </button>
            );
          })}
        </nav>
        <div className="sidebar-section">
          <span>系统</span>
          <button type="button" className={activeView === "sources" ? "active" : ""} onClick={() => navigate("sources")}><Database size={18} />数据连接</button>
          <button type="button" className={activeView === "settings" ? "active" : ""} onClick={() => navigate("settings")}><Settings2 size={18} />策略设置</button>
        </div>
        <div className="sidebar-footer">
          <div className="pilot-badge"><span /> PILOT · L0</div>
          <p>当前只读。所有广告写入保持关闭。</p>
        </div>
      </aside>
      {mobileMenuOpen && (
        <button
          type="button"
          className="mobile-menu-backdrop"
          aria-label="收起导航菜单"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      <main>
        <header className="topbar">
          <div className="topbar-location">
            <button
              type="button"
              className="mobile-menu-button"
              aria-label="展开导航菜单"
              aria-expanded={mobileMenuOpen}
              onClick={() => {
                setAssistantOpen(false);
                setMobileMenuOpen(true);
              }}
            >
              <Menu size={19} />
            </button>
            <span className="breadcrumb">
              <span className="breadcrumb-root">广告运营中心 <ChevronRight size={14} /></span>
              {viewLabels[activeView]}
            </span>
          </div>
          <div className="topbar-actions">
            <button
              type="button"
              className="assistant-launch-button"
              onClick={() => {
                setMobileMenuOpen(false);
                setAssistantOpen(true);
              }}
              aria-haspopup="dialog"
              aria-label="打开 AI 助手"
            >
              <MessageSquareText size={16} />
              <span>AI 助手</span>
            </button>
            <span className="system-state"><span /> 系统正常</span>
            <button className="icon-button" onClick={() => void load(true)} disabled={refreshing}>
              <RefreshCw className={refreshing ? "spin" : ""} size={17} />
            </button>
            <span className="user-avatar">运</span>
          </div>
        </header>

        <div className="content" key={activeView}>
          {toast && <div className="toast"><Check size={16} />{toast}</div>}
          {error && (
            <div className="global-error">
              <AlertTriangle size={18} />
              <span>{error}</span>
              <button onClick={() => void load()}>重试</button>
            </div>
          )}

          {viewContent}

          <footer>
            <span>AdPilot foundation v0.1</span>
            <span>当前模式：L0 只读 · 写入功能关闭</span>
          </footer>
        </div>
      </main>
      {assistantOpen && (
        <div
          className="ai-modal-backdrop"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setAssistantOpen(false);
          }}
        >
          <section className="ai-modal-dialog" role="dialog" aria-modal="true" aria-label="AI 助手">
            <button
              type="button"
              className="ai-modal-close"
              aria-label="关闭 AI 助手"
              onClick={() => setAssistantOpen(false)}
            >
              <X size={18} />
            </button>
            <AiAssistantWorkspace defaultAsin={selectedProduct?.asin} />
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
