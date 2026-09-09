import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  Bot,
  Check,
  CircleAlert,
  Copy,
  Database,
  Download,
  ExternalLink,
  LoaderCircle,
  MessageSquareText,
  Monitor,
  Play,
  RotateCcw,
  Search,
  ServerCog,
  Sparkles,
  ThumbsUp,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type BrowserStatus = {
  running: boolean;
  mode: "extension" | "persistent" | "cdp";
  authenticated: boolean;
  connected: boolean;
  page_url: string | null;
  message: string;
};

type BridgeConfig = {
  mode: BrowserStatus["mode"];
  connected: boolean;
  websocketUrl: string;
  extensionDirectory: string;
};

type Keyword = {
  keyword: string;
  translation?: string | null;
  traffic_share_pct?: number | null;
  traffic_estimate?: number | null;
  natural_rank?: number | null;
  ad_rank?: number | null;
  monthly_searches?: number | null;
  monthly_purchases?: number | null;
  purchase_rate_pct?: number | null;
  ppc_mid?: number | null;
};

type ToolResult = {
  asin: string;
  source_url: string;
  product: {
    title?: string | null;
    seller?: string | null;
    price?: string | null;
  };
  coverage: {
    captured: number;
    reported_total?: number | null;
    pages_scraped: number;
    complete: boolean;
  };
  keywords: Keyword[];
};

type Run = {
  id: string;
  status: string;
  message: string;
  thread_id?: string | null;
  analysis: string;
  continuation: string;
  revision_draft: string;
  analysis_versions: string[];
  reviews: {
    id: string;
    round: number;
    action: "approve" | "revise";
    comment: string;
    created_at: string;
  }[];
  tool_result?: ToolResult | null;
  artifacts?: {
    directory: string;
    report: string;
    keywords: string;
    ad_plan: string;
    raw_data: string;
    reviewed_report?: string;
    review_history?: string;
  } | null;
  error?: string | null;
  events: { at: string; status: string; message: string }[];
};

const terminalStatuses = new Set(["completed", "failed"]);
const pollingPausedStatuses = new Set(["awaiting_review", "completed", "failed"]);
const progressSteps = ["启动", "浏览器提取", "AI 分析", "人工确认", "后续执行", "完成"];
const statusProgress: Record<string, number> = {
  queued: 0,
  starting_agent: 0,
  agent_running: 0,
  browsing: 1,
  analyzing: 2,
  awaiting_review: 3,
  revision_requested: 3,
  revision_running: 3,
  review_approved: 4,
  continuing: 4,
  completed: 5,
};

async function jsonRequest<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "请求失败");
  }
  return data as T;
}

const formatNumber = (value?: number | null) =>
  value == null ? "—" : new Intl.NumberFormat("en-US").format(value);

function App() {
  const [asin, setAsin] = useState("B07Z82895W");
  const [filterPreset, setFilterPreset] = useState("all");
  const [maxKeywords, setMaxKeywords] = useState(50);
  const [browserStatus, setBrowserStatus] = useState<BrowserStatus | null>(null);
  const [bridgeConfig, setBridgeConfig] = useState<BridgeConfig | null>(null);
  const [browserBusy, setBrowserBusy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reviewComment, setReviewComment] = useState("");
  const [reviewBusy, setReviewBusy] = useState(false);

  const refreshBrowserStatus = async (showError = false) => {
    try {
      setBrowserStatus(await jsonRequest<BrowserStatus>("/api/browser/status"));
    } catch (reason) {
      if (showError) setError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  useEffect(() => {
    void refreshBrowserStatus(true);
    void jsonRequest<BridgeConfig>("/api/browser/bridge-config").then(setBridgeConfig).catch(() => undefined);
    const timer = window.setInterval(() => void refreshBrowserStatus(), 2500);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    if (!run || pollingPausedStatuses.has(run.status)) return;
    const timer = window.setInterval(async () => {
      try {
        const current = await jsonRequest<Run>(`/api/runs/${run.id}`);
        setRun(current);
        if (current.status === "browsing") void refreshBrowserStatus();
      } catch (reason) {
        setError(reason instanceof Error ? reason.message : String(reason));
      }
    }, 1200);
    return () => window.clearInterval(timer);
  }, [run?.id, run?.status]);

  const openBrowser = async () => {
    setBrowserBusy(true);
    setError(null);
    try {
      setBrowserStatus(
        await jsonRequest<BrowserStatus>("/api/browser/open", { method: "POST" }),
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBrowserBusy(false);
    }
  };

  const copyExtensionDirectory = async () => {
    if (!bridgeConfig?.extensionDirectory) return;
    await navigator.clipboard.writeText(bridgeConfig.extensionDirectory);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setRun(null);
    setReviewComment("");
    try {
      const created = await jsonRequest<Run>("/api/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          asin,
          marketplace: "US",
          filter_preset: filterPreset,
          max_keywords: maxKeywords,
        }),
      });
      setRun(created);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    }
  };

  const submitReview = async (action: "approve" | "revise") => {
    if (!run) return;
    if (action === "revise" && !reviewComment.trim()) {
      setError("退回修改时，请填写需要 Codex 调整的人工意见");
      return;
    }
    setReviewBusy(true);
    setError(null);
    try {
      const updated = await jsonRequest<Run>(`/api/runs/${run.id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, comment: reviewComment }),
      });
      setRun(updated);
      setReviewComment("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setReviewBusy(false);
    }
  };

  const progressIndex = useMemo(() => {
    if (!run) return -1;
    if (run.status === "failed") {
      const previous = [...run.events].reverse().find((event) => event.status !== "failed");
      return previous ? statusProgress[previous.status] ?? 0 : 0;
    }
    return statusProgress[run.status] ?? -1;
  }, [run]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-mark"><Sparkles size={18} /></div>
        <div>
          <div className="eyebrow">CODEX APP SERVER LAB</div>
          <strong>卖家精灵关键词代理</strong>
        </div>
        <div className="topbar-spacer" />
        <span className="protocol-pill"><span /> JSON-RPC / dynamicTools</span>
      </header>

      <div className="workspace">
        <aside className="sidebar">
          <div className="eyebrow">AGENT ARCHITECTURE</div>
          <h1>让 Codex 编排，<br />让浏览器取证。</h1>
          <p className="intro">
            App Server 负责推理和工具调用；本机扩展在日常 Chrome 中复用登录态并完成结构化提取。
          </p>
          <div className="flow-list">
            <div><Bot size={17} /><span><b>Codex App Server</b><small>规划与结果分析</small></span></div>
            <i />
            <div><ServerCog size={17} /><span><b>Dynamic Tool</b><small>服务端工具分发</small></span></div>
            <i />
            <div><Monitor size={17} /><span><b>Chrome 扩展</b><small>复用日常 Chrome 登录态</small></span></div>
            <i />
            <div><MessageSquareText size={17} /><span><b>人工确认</b><small>同意继续或退回修订</small></span></div>
            <i />
            <div><Database size={17} /><span><b>可审计报告</b><small>数据 / 意见 / 执行方案</small></span></div>
          </div>
          <div className="architecture-note">
            <CircleAlert size={16} />
            <span>扩展只访问 sellersprite.com，不读取或导出 Cookie；本地桥接仅监听回环地址。</span>
          </div>
        </aside>

        <main className="main-panel">
          <section className="hero">
            <div>
              <div className="eyebrow">REVERSE KEYWORD RESEARCH</div>
              <h2>从一个 ASIN，提取可执行的关键词信号</h2>
              <p>真实访问卖家精灵，交给 Codex 分析；人工确认后再续跑同一会话生成执行方案。</p>
            </div>
            <a href="https://www.sellersprite.com/v3/keyword-reverse/" target="_blank" rel="noreferrer">
              打开目标页 <ExternalLink size={14} />
            </a>
          </section>

          <section className={`browser-card ${browserStatus?.authenticated ? "ready" : ""}`}>
            <div className="status-icon">
              {browserStatus?.authenticated ? <Check size={20} /> : <Monitor size={20} />}
            </div>
            <div>
              <div className="card-label">浏览器通道 · {
                browserStatus?.mode === "extension"
                  ? "日常 Chrome 扩展"
                  : browserStatus?.mode === "cdp"
                    ? "远程 CDP"
                    : "独立持久化 Chrome"
              }</div>
              <strong>{browserStatus?.message || "正在检查浏览器状态"}</strong>
              {browserStatus?.page_url && <small>{browserStatus.page_url}</small>}
            </div>
            <button
              className="secondary-button"
              onClick={openBrowser}
              disabled={browserBusy || (browserStatus?.mode === "extension" && !browserStatus.connected)}
            >
              {browserBusy ? <LoaderCircle className="spin" size={15} /> : <ExternalLink size={15} />}
              {browserStatus?.mode === "extension" ? "打开日常 Chrome" : "打开登录浏览器"}
            </button>
          </section>

          {browserStatus?.mode === "extension" && !browserStatus.connected && bridgeConfig && (
            <section className="extension-setup">
              <div>
                <div className="eyebrow">ONE-TIME CHROME SETUP</div>
                <h3>把本机扩展加载到日常 Chrome</h3>
                <ol>
                  <li>在日常 Chrome 地址栏打开 <code>chrome://extensions</code></li>
                  <li>开启“开发者模式”，点击“加载已解压的扩展程序”</li>
                  <li>选择下面目录；扩展会自动读取本机桥接配置并连接</li>
                </ol>
              </div>
              <div className="extension-path">
                <code>{bridgeConfig.extensionDirectory}</code>
                <button type="button" onClick={copyExtensionDirectory}>
                  <Copy size={14} /> {copied ? "已复制" : "复制目录"}
                </button>
              </div>
            </section>
          )}

          <form className="query-card" onSubmit={submit}>
            <div className="query-heading">
              <Search size={18} />
              <div><span>新建调研任务</span><small>当前仅开放 Amazon 美国站</small></div>
            </div>
            <div className="query-grid">
              <label className="field asin-field">
                <span>Amazon ASIN</span>
                <input value={asin} onChange={(event) => setAsin(event.target.value.toUpperCase())} maxLength={10} />
              </label>
              <label className="field">
                <span>关键词类型</span>
                <select value={filterPreset} onChange={(event) => setFilterPreset(event.target.value)}>
                  <option value="all">全部流量词</option>
                  <option value="primary">主要流量词</option>
                  <option value="long_tail">精准长尾词</option>
                </select>
              </label>
              <label className="field">
                <span>最大提取数</span>
                <select value={maxKeywords} onChange={(event) => setMaxKeywords(Number(event.target.value))}>
                  <option value={20}>20 条</option>
                  <option value={50}>50 条</option>
                  <option value={100}>100 条</option>
                  <option value={200}>200 条</option>
                </select>
              </label>
              <button
                className="primary-button"
                disabled={
                  Boolean(run && !terminalStatuses.has(run.status))
                  || Boolean(browserStatus?.mode === "extension" && !browserStatus.connected)
                }
              >
                {run && !terminalStatuses.has(run.status) ? <LoaderCircle className="spin" size={17} /> : <Play size={17} />}
                启动 Agent
              </button>
            </div>
          </form>

          {error && <div className="error-banner"><CircleAlert size={17} />{error}</div>}

          {run && (
            <section className="run-section">
              <div className="run-header">
                <div><div className="eyebrow">LIVE RUN · {run.id}</div><h3>{run.message}</h3></div>
                {run.thread_id && <code>{run.thread_id.slice(0, 18)}…</code>}
              </div>
              <div className="progress-track">
                {progressSteps.map((label, index) => (
                  <div className={index <= progressIndex ? "active" : ""} key={label}>
                    <span>{index < progressIndex || run.status === "completed" ? <Check size={12} /> : index + 1}</span>
                    <small>{label}</small>
                  </div>
                ))}
              </div>

              {run.error && <div className="error-banner"><CircleAlert size={17} />{run.error}</div>}

              {run.tool_result && (
                <>
                  <div className="product-summary">
                    <div><small>商品</small><strong>{run.tool_result.product.title || run.tool_result.asin}</strong></div>
                    <div><small>卖家</small><strong>{run.tool_result.product.seller || "—"}</strong></div>
                    <div><small>本次覆盖</small><strong>{run.tool_result.coverage.captured} / {run.tool_result.coverage.reported_total || "?"}</strong></div>
                    <div><small>抓取页数</small><strong>{run.tool_result.coverage.pages_scraped}</strong></div>
                  </div>
                  <div className="table-wrap">
                    <table>
                      <thead><tr><th>关键词</th><th>流量占比</th><th>月搜索量</th><th>月购买量</th><th>自然 / 广告排名</th><th>PPC 中位</th></tr></thead>
                      <tbody>
                        {run.tool_result.keywords.map((keyword) => (
                          <tr key={keyword.keyword}>
                            <td><b>{keyword.keyword}</b><small>{keyword.translation}</small></td>
                            <td>{keyword.traffic_share_pct == null ? "—" : `${keyword.traffic_share_pct}%`}</td>
                            <td>{formatNumber(keyword.monthly_searches)}</td>
                            <td>{formatNumber(keyword.monthly_purchases)}</td>
                            <td>{keyword.natural_rank || "—"} / {keyword.ad_rank || "—"}</td>
                            <td>{keyword.ppc_mid == null ? "—" : `$${keyword.ppc_mid}`}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}

              {run.analysis && (
                <div className="analysis-card">
                  <div className="analysis-heading">
                    <Sparkles size={17} />
                    <span>{run.status === "awaiting_review" ? "待人工确认的 Codex 分析" : "Codex 分析"}</span>
                  </div>
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{run.analysis}</ReactMarkdown>
                </div>
              )}

              {run.revision_draft && (
                <div className="analysis-card revision-card">
                  <div className="analysis-heading"><RotateCcw size={17} /><span>Codex 正在修订</span></div>
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{run.revision_draft}</ReactMarkdown>
                </div>
              )}

              {run.reviews.length > 0 && (
                <div className="review-history">
                  <div className="analysis-heading"><MessageSquareText size={17} /><span>人工意见记录</span></div>
                  {run.reviews.map((review) => (
                    <div className="review-history-item" key={review.id}>
                      <b>第 {review.round} 轮 · {review.action === "approve" ? "同意并继续" : "退回修改"}</b>
                      <span>{review.comment || "无补充意见"}</span>
                      <time>{new Date(review.created_at).toLocaleString("zh-CN")}</time>
                    </div>
                  ))}
                </div>
              )}

              {run.status === "awaiting_review" && (
                <div className="review-gate">
                  <div className="review-gate-heading">
                    <div className="review-icon"><MessageSquareText size={19} /></div>
                    <div>
                      <div className="eyebrow">HUMAN REVIEW GATE</div>
                      <h4>请确认分析，Codex 暂停在这里</h4>
                      <p>填写你的经验或约束。同意后会恢复同一 Codex 会话并执行下一阶段；退回后会先修订，再次等待确认。</p>
                    </div>
                  </div>
                  <textarea
                    value={reviewComment}
                    onChange={(event) => setReviewComment(event.target.value)}
                    maxLength={2000}
                    placeholder="例如：优先测试高购买率长尾词；首周预算控制在可接受范围；暂不投品牌词……"
                  />
                  <div className="review-actions">
                    <small>{reviewComment.length} / 2000</small>
                    <button
                      type="button"
                      className="revision-button"
                      disabled={reviewBusy}
                      onClick={() => void submitReview("revise")}
                    >
                      <RotateCcw size={15} />退回修改
                    </button>
                    <button
                      type="button"
                      className="approve-button"
                      disabled={reviewBusy}
                      onClick={() => void submitReview("approve")}
                    >
                      {reviewBusy ? <LoaderCircle className="spin" size={15} /> : <ThumbsUp size={15} />}
                      同意并继续
                    </button>
                  </div>
                </div>
              )}

              {run.continuation && (
                <div className="analysis-card continuation-card">
                  <div className="analysis-heading"><ThumbsUp size={17} /><span>人工确认后的 Codex 执行方案</span></div>
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{run.continuation}</ReactMarkdown>
                </div>
              )}

              {run.artifacts && (
                <div className="artifact-row">
                  <span><Download size={16} /> 下载结果</span>
                  {[
                    ["中文报告", run.artifacts.report],
                    ["关键词 CSV", run.artifacts.keywords],
                    ["广告计划", run.artifacts.ad_plan],
                    ["原始 JSON", run.artifacts.raw_data],
                  ].map(([label, file]) => (
                    <a key={file} href={`/artifacts/${run.artifacts!.directory}/${file}`} download>{label}</a>
                  ))}
                  {run.artifacts.reviewed_report && (
                    <a href={`/artifacts/${run.artifacts.directory}/${run.artifacts.reviewed_report}`} download>确认后执行报告</a>
                  )}
                  {run.artifacts.review_history && (
                    <a href={`/artifacts/${run.artifacts.directory}/${run.artifacts.review_history}`} download>人工意见 JSON</a>
                  )}
                </div>
              )}
            </section>
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
