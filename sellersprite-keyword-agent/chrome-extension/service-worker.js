const DEFAULT_BRIDGE_URL = "ws://127.0.0.1:8001/ws/browser-bridge";
const CONFIG_URL = "http://127.0.0.1:8001/api/browser/bridge-config";
const SELLERSPRITE_URL = "https://www.sellersprite.com/v3/keyword-reverse/";
const KEYWORD_MINER_URL = "https://www.sellersprite.com/v3/keyword-miner/";
const ABA_RESEARCH_URL = "https://www.sellersprite.com/v3/aba-research";
const ABA_RESEARCH_API_URL = "https://www.sellersprite.com/v3/api/aba-research";
const ABA_PRODUCT_DETAIL_LIMIT = 6;
const KEEPALIVE_MS = 20_000;

let socket = null;
let heartbeat = null;
let reconnectTimer = null;
let reconnectDelay = 1_000;
let requestQueue = Promise.resolve();

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function bridgeUrlIsSafe(value) {
  try {
    const url = new URL(value);
    return url.protocol === "ws:"
      && url.hostname === "127.0.0.1"
      && url.port === "8001"
      && url.pathname === "/ws/browser-bridge";
  } catch {
    return false;
  }
}

async function readConfig() {
  const stored = await chrome.storage.local.get(["bridgeUrl", "bridgeToken", "clientId"]);
  let bridgeToken = stored.bridgeToken || "";
  let bridgeUrl = stored.bridgeUrl || DEFAULT_BRIDGE_URL;
  const clientId = stored.clientId || crypto.randomUUID();
  if (!stored.clientId) await chrome.storage.local.set({ clientId });
  if (!bridgeToken) {
    try {
      const response = await fetch(CONFIG_URL, { cache: "no-store" });
      if (response.ok) {
        const detected = await response.json();
        bridgeToken = detected.token || "";
        bridgeUrl = detected.websocketUrl || bridgeUrl;
        await chrome.storage.local.set({ bridgeToken, bridgeUrl });
      }
    } catch {
      // 后端尚未启动时保留未配置状态，稍后自动重试。
    }
  }
  return { bridgeToken, bridgeUrl, clientId };
}

async function setBadge(state, title) {
  const states = {
    connected: { text: "ON", color: "#2f7a55" },
    connecting: { text: "…", color: "#9a7a35" },
    error: { text: "!", color: "#a94732" },
    idle: { text: "", color: "#6d7772" },
  };
  const selected = states[state] || states.idle;
  await chrome.action.setBadgeText({ text: selected.text });
  await chrome.action.setBadgeBackgroundColor({ color: selected.color });
  await chrome.action.setTitle({ title });
  await chrome.storage.local.set({ bridgeState: state, bridgeMessage: title });
}

function clearConnectionTimers() {
  if (heartbeat) clearInterval(heartbeat);
  if (reconnectTimer) clearTimeout(reconnectTimer);
  heartbeat = null;
  reconnectTimer = null;
}

function scheduleReconnect() {
  if (reconnectTimer) return;
  reconnectTimer = setTimeout(() => {
    reconnectTimer = null;
    void connect();
  }, reconnectDelay);
  reconnectDelay = Math.min(reconnectDelay * 2, 15_000);
}

async function connect() {
  if (socket && [WebSocket.OPEN, WebSocket.CONNECTING].includes(socket.readyState)) return;
  const { bridgeToken, bridgeUrl, clientId } = await readConfig();
  if (!bridgeToken || !bridgeUrlIsSafe(bridgeUrl)) {
    await setBadge("error", "桥接未配置：请打开扩展设置");
    scheduleReconnect();
    return;
  }
  await setBadge("connecting", "正在连接本机卖家精灵 Agent");
  socket = new WebSocket(bridgeUrl);

  socket.onopen = () => {
    socket.send(JSON.stringify({
      type: "auth",
      token: bridgeToken,
      clientId,
      version: chrome.runtime.getManifest().version,
      userAgent: navigator.userAgent,
    }));
  };

  socket.onmessage = (event) => {
    let message;
    try {
      message = JSON.parse(event.data);
    } catch {
      return;
    }
    if (message.type === "hello_ack") {
      reconnectDelay = 1_000;
      void setBadge("connected", "已连接本机卖家精灵 Agent");
      if (heartbeat) clearInterval(heartbeat);
      heartbeat = setInterval(() => {
        if (socket?.readyState === WebSocket.OPEN) {
          socket.send(JSON.stringify({ type: "ping", at: Date.now() }));
        }
      }, KEEPALIVE_MS);
      return;
    }
    if (message.type !== "request") return;
    const responseSocket = socket;
    requestQueue = requestQueue
      .then(() => processRequest(message, responseSocket))
      .catch(() => undefined);
  };

  socket.onerror = () => void setBadge("error", "本机浏览器桥接连接失败");
  socket.onclose = async (event) => {
    clearConnectionTimers();
    socket = null;
    if (event.code === 1008) {
      await chrome.storage.local.remove("bridgeToken");
      await setBadge("error", "桥接认证已失效，正在自动刷新配置");
    } else {
      await setBadge("error", "本机浏览器桥接已断开，正在重连");
    }
    scheduleReconnect();
  };
}

function sendResponse(responseSocket, id, ok, result, error) {
  if (responseSocket !== socket || responseSocket?.readyState !== WebSocket.OPEN) return;
  responseSocket.send(JSON.stringify({ type: "response", id, ok, result: result || null, error: error || null }));
}

async function processRequest(message, responseSocket) {
  try {
    let result;
    if (message.action === "status") result = await getStatus();
    else if (message.action === "open") result = await openSellerSprite();
    else if (message.action === "scrape") result = await scrapeSellerSprite(message.params || {});
    else if (message.action === "mine") result = await scrapeKeywordMiner(message.params || {});
    else if (message.action === "aba") result = await scrapeAbaResearch(message.params || {});
    else throw new Error(`不支持的浏览器动作：${message.action}`);
    sendResponse(responseSocket, message.id, true, result, null);
  } catch (error) {
    sendResponse(responseSocket, message.id, false, null, error instanceof Error ? error.message : String(error));
  }
}

async function getAutomationTab(createIfMissing = false) {
  const stored = await chrome.storage.session.get("automationTabId");
  if (stored.automationTabId) {
    try {
      const tab = await chrome.tabs.get(stored.automationTabId);
      if (tab.url?.startsWith("https://www.sellersprite.com/")) return tab;
    } catch {
      await chrome.storage.session.remove("automationTabId");
    }
  }
  if (!createIfMissing) return null;
  // 首次连接时始终创建扩展自己的自动化标签页，避免抢占或改写用户正在浏览的页面。
  const tab = await chrome.tabs.create({ url: SELLERSPRITE_URL, active: true });
  await chrome.storage.session.set({ automationTabId: tab.id });
  return tab;
}

async function waitForTab(tabId, timeoutMs = 30_000) {
  const current = await chrome.tabs.get(tabId);
  if (current.status === "complete") return current;
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      chrome.tabs.onUpdated.removeListener(listener);
      reject(new Error("卖家精灵页面加载超时"));
    }, timeoutMs);
    function listener(updatedId, changeInfo, tab) {
      if (updatedId !== tabId || changeInfo.status !== "complete") return;
      clearTimeout(timer);
      chrome.tabs.onUpdated.removeListener(listener);
      resolve(tab);
    }
    chrome.tabs.onUpdated.addListener(listener);
  });
}

async function execute(tabId, func, args = []) {
  for (let attempt = 0; attempt < 3; attempt += 1) {
    try {
      const result = await chrome.scripting.executeScript({ target: { tabId }, func, args });
      return result[0]?.result;
    } catch (error) {
      const transient = /Frame with ID .* was removed|frame was removed/i.test(error?.message || "");
      if (!transient || attempt === 2) throw error;
      await sleep(300);
      await waitForTab(tabId, 15_000);
    }
  }
  return undefined;
}

async function getStatus() {
  const tab = await getAutomationTab(false);
  const extensionVersion = chrome.runtime.getManifest().version;
  if (!tab) {
    return {
      authenticated: false,
      pageUrl: null,
      message: `扩展 v${extensionVersion} 已连接，尚未打开卖家精灵`,
    };
  }
  const page = await execute(tab.id, () => ({
    authenticated: Boolean(document.querySelector('.asin-info, img[alt="avatar"]')),
    hasQueryInput: Boolean(document.querySelector('input[placeholder*="请输入单个ASIN"]')),
  }));
  return {
    authenticated: Boolean(page?.authenticated),
    pageUrl: tab.url,
    message: page?.authenticated
      ? `扩展 v${extensionVersion} 已连接，并检测到卖家精灵登录态`
      : `扩展 v${extensionVersion} 已连接；请确认卖家精灵账号仍处于登录状态`,
  };
}

async function openSellerSprite() {
  const tab = await getAutomationTab(true);
  await chrome.tabs.update(tab.id, { active: true });
  await waitForTab(tab.id);
  return { tabId: tab.id, pageUrl: (await chrome.tabs.get(tab.id)).url };
}

async function submitQuery(tabId, asin) {
  return execute(tabId, (value) => {
    const input = document.querySelector('input[placeholder*="请输入单个ASIN"]');
    if (!input) throw new Error("未找到卖家精灵 ASIN 输入框，请确认页面和登录状态");
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
    if (!setter) throw new Error("当前页面无法设置 ASIN 输入框");
    setter.call(input, value);
    input.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertText", data: value }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
    const button = Array.from(document.querySelectorAll("button")).find(
      (element) => element.innerText.trim() === "立即查询",
    );
    if (!button) throw new Error("未找到卖家精灵“立即查询”按钮");
    button.click();
    return true;
  }, [asin]);
}

async function waitForResult(tabId, asin, timeoutMs = 50_000) {
  const started = Date.now();
  let lastState = null;
  while (Date.now() - started < timeoutMs) {
    const state = await execute(tabId, (expectedAsin) => {
      const login = Array.from(document.querySelectorAll("a,button")).some(
        (element) => element.innerText.trim() === "登录",
      );
      const tables = Array.from(document.querySelectorAll("table.el-table__body"));
      const tableRows = tables.map((table) => Array.from(table.querySelectorAll("tbody tr")));
      const metricRow = tableRows
        .flat()
        .find((row) => row.querySelectorAll("td").length >= 18);
      const keywordCell = tableRows
        .map((rows) => rows[0]?.querySelector("td:nth-child(2)"))
        .find((cell) => Boolean(
          cell?.querySelector("[title]")?.getAttribute("title")
          || cell?.innerText.trim(),
        ));
      const currentAsin = new URL(location.href).searchParams.get("q")?.toUpperCase() || null;
      return {
        ready: Boolean(document.querySelector(".asin-info"))
          && currentAsin === expectedAsin
          && Boolean(metricRow)
          && Boolean(keywordCell),
        login,
        currentAsin,
        tableCount: tables.length,
        rowCounts: tableRows.map((rows) => rows.length),
      };
    }, [asin]);
    lastState = state;
    if (state?.ready) return;
    if (state?.login) throw new Error("日常 Chrome 的卖家精灵登录态已失效，请重新登录");
    await sleep(500);
  }
  const diagnostics = lastState
    ? `（页面 ASIN: ${lastState.currentAsin || "未生成"}，表格: ${lastState.tableCount || 0}，行数: ${(lastState.rowCounts || []).join("/") || "0"}）`
    : "";
  throw new Error(`卖家精灵查询结果等待超时，请检查套餐权限或页面结构${diagnostics}`);
}

async function waitForKeywordMinerResult(tabId, keyword, timeoutMs = 50_000) {
  const started = Date.now();
  let lastState = null;
  while (Date.now() - started < timeoutMs) {
    const state = await execute(tabId, (expectedKeyword) => {
      const login = Array.from(document.querySelectorAll("a,button")).some(
        (element) => element.innerText.trim() === "登录",
      );
      const rows = Array.from(document.querySelectorAll("table.el-table__body tbody tr"));
      const currentKeyword = new URL(location.href).searchParams.get("q") || null;
      return {
        ready: currentKeyword === expectedKeyword
          && rows.some((row) => row.querySelectorAll("td").length >= 17),
        login,
        currentKeyword,
        rowCount: rows.length,
      };
    }, [keyword]);
    lastState = state;
    if (state?.ready) return;
    if (state?.login) throw new Error("日常 Chrome 的卖家精灵登录态已失效，请重新登录");
    await sleep(500);
  }
  const diagnostics = lastState
    ? `（页面关键词: ${lastState.currentKeyword || "未生成"}，行数: ${lastState.rowCount || 0}）`
    : "";
  throw new Error(`关键词挖掘结果等待超时，请检查套餐权限或页面结构${diagnostics}`);
}

async function waitForAbaResearchResult(tabId, query, timeoutMs = 50_000) {
  const started = Date.now();
  let lastState = null;
  while (Date.now() - started < timeoutMs) {
    const state = await execute(tabId, (expectedQuery) => {
      const login = Array.from(document.querySelectorAll("a,button")).some(
        (element) => element.innerText.trim() === "登录",
      );
      const rows = Array.from(document.querySelectorAll("table.el-table__body tbody tr"));
      const currentQuery = new URL(location.href).searchParams.get("q") || null;
      return {
        ready: currentQuery === expectedQuery
          && rows.some((row) => row.querySelectorAll("td").length >= 16),
        login,
        currentQuery,
        rowCount: rows.length,
      };
    }, [query]);
    lastState = state;
    if (state?.ready) return;
    if (state?.login) throw new Error("日常 Chrome 的卖家精灵登录态已失效，请重新登录");
    await sleep(500);
  }
  const diagnostics = lastState
    ? `（页面查询: ${lastState.currentQuery || "未生成"}，行数: ${lastState.rowCount || 0}）`
    : "";
  throw new Error(`ABA 数据选品结果等待超时，请检查套餐权限或页面结构${diagnostics}`);
}

async function applyFilter(tabId, preset) {
  const label = preset === "primary" ? "主要流量词" : preset === "long_tail" ? "精准长尾词" : null;
  if (!label) return;
  await execute(tabId, async (filterLabel) => {
    const reset = Array.from(document.querySelectorAll("button")).find(
      (element) => element.innerText.includes("重置条件"),
    );
    reset?.click();
    await new Promise((resolve) => setTimeout(resolve, 350));
    const checkbox = Array.from(document.querySelectorAll(".el-checkbox")).find(
      (element) => element.innerText.trim().includes(filterLabel),
    );
    if (!checkbox) throw new Error(`未找到筛选项：${filterLabel}`);
    checkbox.click();
    const start = Array.from(document.querySelectorAll("button")).find(
      (element) => element.innerText.includes("开始筛选"),
    );
    if (!start) throw new Error("未找到“开始筛选”按钮");
    start.click();
  }, [label]);
  await sleep(1_500);
}

async function extractPage(tabId) {
  return execute(tabId, () => {
    const tables = Array.from(document.querySelectorAll("table.el-table__body"));
    const tableProfiles = tables.map((table, index) => {
      const rows = Array.from(table.querySelectorAll("tbody tr"));
      const firstWidth = rows[0]?.querySelectorAll("td").length || 0;
      const keywordScore = rows.reduce((score, row) => {
        const cell = row.querySelector("td:nth-child(2)");
        if (!cell) return score;
        const hasTitle = Boolean(cell.querySelector("[title]")?.getAttribute("title"));
        const hasText = Boolean(cell.innerText.trim());
        return score + (hasTitle ? 1 : 0) + (hasText ? 2 : 0);
      }, 0);
      const fixedPenalty = table.parentElement?.className.includes("fixed") ? 1 : 0;
      return { table, rows, index, firstWidth, keywordScore, fixedPenalty };
    }).filter((profile) => profile.rows.length > 0);

    const metricProfile = tableProfiles
      .filter((profile) => profile.firstWidth >= 18)
      .sort((left, right) => (
        right.firstWidth - left.firstWidth
        || left.fixedPenalty - right.fixedPenalty
        || right.rows.length - left.rows.length
        || left.index - right.index
      ))[0];
    const keywordProfiles = [...tableProfiles].sort((left, right) => (
      right.keywordScore - left.keywordScore
      || right.rows.length - left.rows.length
      || left.index - right.index
    ));
    const metrics = metricProfile?.rows || [];
    const rawRows = metrics.map((row, index) => {
      const keywordCell = keywordProfiles
        .map((profile) => profile.rows[index]?.querySelector("td:nth-child(2)"))
        .find((cell) => Boolean(cell?.innerText.trim()))
        || row.querySelector("td:nth-child(2)");
      const lines = (keywordCell?.innerText || "").split("\n").map((value) => value.trim()).filter(Boolean);
      const titled = keywordCell?.querySelector("[title]")?.getAttribute("title");
      const keyword = titled || lines[0] || "";
      return {
        metric: Array.from(row.querySelectorAll("td")).map((cell) => cell.innerText.trim()),
        keyword,
        translation: lines.find((line) => line !== keyword) || null,
      };
    }).filter((row) => row.keyword && row.metric.length >= 18);
    const info = document.querySelector(".asin-info");
    const infoText = info?.querySelector(".info")?.innerText || "";
    const match = (pattern) => infoText.match(pattern)?.[1]?.trim() || null;
    const totalText = document.body.innerText.match(/搜索结果数:\s*([\d,]+)/)?.[1];
    const next = Array.from(document.querySelectorAll("button")).find(
      (element) => element.innerText.trim() === "下一页",
    );
    return {
      rawRows,
      firstKeyword: rawRows[0]?.keyword || null,
      hasNext: Boolean(next && !next.disabled && !next.classList.contains("is-disabled")),
      product: {
        title: info?.querySelector(".title")?.getAttribute("title") || null,
        seller: match(/卖家:\s*([^\n]+?)(?=\s+BSR:|$)/),
        price: match(/价格:\s*([^\s]+)/),
        rating: match(/评分\/评分数:\s*([\d.]+)/),
        rating_count: match(/评分\/评分数:\s*[\d.]+\s*\/\s*([\d,]+)/),
        listed_at: match(/上架时间:\s*([\d-]+)/),
        total_results: totalText ? Number(totalText.replaceAll(",", "")) : null,
      },
    };
  });
}

async function extractKeywordMinerPage(tabId) {
  return execute(tabId, () => {
    const profiles = Array.from(document.querySelectorAll("table.el-table__body"))
      .map((table, index) => {
        const rows = Array.from(table.querySelectorAll("tbody tr"));
        return {
          table,
          rows,
          index,
          width: rows[0]?.querySelectorAll("td").length || 0,
          fixed: table.parentElement?.className.includes("fixed") ? 1 : 0,
        };
      })
      .filter((profile) => profile.rows.length > 0 && profile.width >= 17)
      .sort((left, right) => (
        right.width - left.width
        || left.fixed - right.fixed
        || right.rows.length - left.rows.length
        || left.index - right.index
      ));
    const rows = profiles[0]?.rows || [];
    const rawRows = rows.map((row) => {
      const cells = Array.from(row.querySelectorAll("td"));
      const keywordCell = cells[1];
      const keyword = keywordCell?.querySelector("[title]")?.getAttribute("title")
        || keywordCell?.innerText.split("\n")[0]?.replace(/\s+AC$/, "").trim()
        || "";
      const lines = (keywordCell?.innerText || "").split("\n")
        .map((value) => value.trim()).filter(Boolean);
      const translation = [...lines].reverse().find(
        (value) => value !== keyword && value !== "AC" && value !== `${keyword} AC`,
      ) || null;
      return {
        metric: cells.map((cell) => cell.innerText.trim()),
        keyword,
        translation,
      };
    }).filter((row) => row.keyword && row.metric.length >= 17);
    const totalText = document.body.innerText.match(/搜索结果数:\s*([\d,]+)/)?.[1];
    return {
      rawRows,
      totalResults: totalText ? Number(totalText.replaceAll(",", "")) : null,
    };
  });
}

async function extractAbaResearchPage(tabId) {
  return execute(tabId, () => {
    const profiles = Array.from(document.querySelectorAll("table.el-table__body"))
      .map((table, index) => ({
        table,
        rows: Array.from(table.querySelectorAll("tbody tr")),
        index,
        fixed: table.parentElement?.className.includes("fixed") ? 1 : 0,
      }))
      .filter((profile) => profile.rows.some((row) => row.querySelectorAll("td").length >= 16))
      .sort((left, right) => (
        left.fixed - right.fixed
        || right.rows.length - left.rows.length
        || left.index - right.index
      ));
    const rows = profiles[0]?.rows || [];
    const rawRows = [];
    for (let index = 0; index < rows.length; index += 1) {
      const row = rows[index];
      const cells = Array.from(row.querySelectorAll("td"));
      if (cells.length < 16) continue;
      const keywordCell = cells[2];
      const keyword = keywordCell?.querySelector("[title]")?.getAttribute("title")
        || keywordCell?.innerText.split("\n")[0]?.trim()
        || "";
      const lines = (keywordCell?.innerText || "").split("\n")
        .map((value) => value.trim()).filter(Boolean);
      const translation = [...lines].reverse().find((value) => value !== keyword) || null;
      const detailRow = rows[index + 1];
      const detail = detailRow?.querySelectorAll("td").length === 1
        ? detailRow.innerText.trim()
        : "";
      rawRows.push({
        metric: cells.map((cell) => cell.innerText.trim()),
        keyword,
        translation,
        detail,
      });
    }
    const totalText = document.querySelector(".all-page-num")?.textContent || "";
    const total = totalText.match(/[\d,]+/)?.[0];
    const selectors = Array.from(document.querySelectorAll('input[placeholder="请选择"]'))
      .map((input) => input.value).filter(Boolean);
    return {
      rawRows: rawRows.filter((row) => row.keyword && row.metric.length >= 16),
      totalResults: total ? Number(total.replaceAll(",", "")) : null,
      period: {
        interval: selectors[1] || null,
        label: selectors[2] || null,
      },
    };
  });
}

async function fetchAbaProductRows(tabId, request, maxKeywords) {
  return execute(tabId, async (requestBody, rowLimit, detailLimit, apiUrl) => {
    const requestJson = async (url, options = {}) => {
      const response = await fetch(url, {
        credentials: "include",
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
      });
      if (!response.ok) throw new Error(`ABA 接口返回 HTTP ${response.status}`);
      const payload = await response.json();
      if (payload?.code && payload.code !== "OK") {
        throw new Error(payload.message || payload.msg || `ABA 接口返回 ${payload.code}`);
      }
      return payload?.data?.data || payload?.data || payload;
    };
    const safeText = (value, maxLength = 500) => {
      if (value === null || value === undefined) return null;
      const normalized = String(value).trim();
      return normalized ? normalized.slice(0, maxLength) : null;
    };
    const safeNumber = (value) => {
      if (value === null || value === undefined || value === "") return null;
      const number = Number(value);
      return Number.isFinite(number) ? number : null;
    };
    const safeImageUrl = (value) => {
      try {
        const url = new URL(String(value || ""));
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
    };
    const normalizeProduct = (product, detail = null) => {
      const asin = safeText(product?.asin || detail?.asin, 10)?.toUpperCase() || "";
      if (!/^[A-Z0-9]{10}$/.test(asin)) return null;
      const rawSubcategories = Array.isArray(detail?.subcategories)
        ? detail.subcategories.slice(0, 5)
        : [];
      return {
        asin,
        imageUrl: safeImageUrl(
          product?.imageUrl || detail?.zoomImageUrl || detail?.imageUrl,
        ),
        title: safeText(product?.title),
        brand: safeText(product?.brand, 200),
        availableDate: safeText(product?.availableDate, 40),
        price: safeNumber(product?.price),
        reviews: safeNumber(product?.reviews),
        rating: safeNumber(
          product?.rating
          ?? product?.stars
          ?? product?.starRating
          ?? detail?.rating
          ?? detail?.stars
          ?? detail?.starRating
          ?? detail?.asinRating,
        ),
        reviewRate: safeNumber(product?.reviewsRate ?? detail?.reviewsRate),
        bsrRank: safeNumber(product?.bsrRank),
        clickRate: safeNumber(product?.clickRate),
        conversionRate: safeNumber(product?.conversionRate),
        detail: detail ? {
          asin,
          title: safeText(detail.title),
          brand: safeText(detail.brand, 200),
          zoomImageUrl: safeImageUrl(detail.zoomImageUrl || detail.imageUrl),
          sellerName: safeText(detail.sellerName, 200),
          sellerNation: safeText(detail.sellerNation, 80),
          sellerType: safeText(detail.sellerType, 40),
          sellers: safeNumber(detail.sellers),
          variations: safeNumber(detail.variations),
          availableDate: safeText(detail.availableDate, 40),
          totalUnits: safeNumber(detail.totalUnits),
          price: safeNumber(detail.price),
          fba: safeNumber(detail.fba),
          profit: safeNumber(detail.profit),
          reviews: safeNumber(detail.reviews),
          rating: safeNumber(
            detail.rating
            ?? detail.stars
            ?? detail.starRating
            ?? detail.asinRating,
          ),
          reviewRate: safeNumber(detail.reviewsRate),
          bsrRank: safeNumber(detail.bsrRank),
          subcategories: rawSubcategories.map((item) => ({
            label: safeText(item?.label, 160),
            rank: safeNumber(item?.rank),
          })).filter((item) => item.label),
        } : null,
      };
    };

    let table = requestBody.table || "";
    if (!table) {
      try {
        const tables = await requestJson(`${apiUrl}/tables`, {
          method: "GET",
          headers: {},
        });
        table = tables?.weekTables?.[0]?.table || "";
      } catch {
        table = "";
      }
    }
    const searchData = await requestJson(apiUrl, {
      method: "POST",
      body: JSON.stringify({ ...requestBody, table }),
    });
    const items = Array.isArray(searchData?.items)
      ? searchData.items.slice(0, rowLimit)
      : [];
    const detailMaps = await Promise.all(items.slice(0, detailLimit).map(async (item) => {
      const asins = (item?.top3AsinDtoList || [])
        .map((product) => safeText(product?.asin, 10)?.toUpperCase())
        .filter((asin) => /^[A-Z0-9]{10}$/.test(asin))
        .slice(0, 3);
      if (!asins.length) return {};
      try {
        const details = await requestJson(`${apiUrl}/asin/past-position`, {
          method: "POST",
          body: JSON.stringify({
            asins,
            keyword: item.keyword,
            market: "COM",
            reverseType: "W",
          }),
        });
        return details && typeof details === "object" ? details : {};
      } catch {
        return {};
      }
    }));

    let detailedKeywordCount = 0;
    const rows = items.map((item, index) => {
      const details = index < detailMaps.length ? detailMaps[index] : {};
      const topProducts = (item?.top3AsinDtoList || [])
        .slice(0, 3)
        .map((product) => normalizeProduct(product, details?.[product?.asin] || null))
        .filter(Boolean);
      if (topProducts.some((product) => product.detail)) detailedKeywordCount += 1;
      return {
        keyword: safeText(item?.keyword, 200),
        topProducts,
      };
    }).filter((item) => item.keyword && item.topProducts.length);
    return {
      rows,
      detailedKeywordCount,
      asinCount: rows.reduce((total, item) => total + item.topProducts.length, 0),
    };
  }, [request, maxKeywords, ABA_PRODUCT_DETAIL_LIMIT, ABA_RESEARCH_API_URL]);
}

async function clickNext(tabId) {
  return execute(tabId, () => {
    const next = Array.from(document.querySelectorAll("button")).find(
      (element) => element.innerText.trim() === "下一页",
    );
    if (!next || next.disabled || next.classList.contains("is-disabled")) return false;
    next.click();
    return true;
  });
}

async function waitForFirstKeywordChange(tabId, previous, timeoutMs = 15_000) {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    const current = await execute(tabId, () => {
      const cells = Array.from(document.querySelectorAll("table.el-table__body"))
        .map((table) => table.querySelector("tbody tr td:nth-child(2)"));
      for (const cell of cells) {
        const keyword = cell?.querySelector("[title]")?.getAttribute("title")
          || cell?.innerText.split("\n")[0]?.trim();
        if (keyword) return keyword;
      }
      return null;
    });
    if (current && current !== previous) return;
    await sleep(400);
  }
  throw new Error("卖家精灵翻页等待超时");
}

async function scrapeSellerSprite(params) {
  const asin = String(params.asin || "").trim().toUpperCase();
  const filterPreset = ["all", "primary", "long_tail"].includes(params.filterPreset)
    ? params.filterPreset : "all";
  const maxKeywords = Math.max(1, Math.min(200, Number(params.maxKeywords) || 50));
  if (!/^[A-Z0-9]{10}$/.test(asin)) throw new Error("ASIN 必须是 10 位大写字母或数字");

  const tab = await getAutomationTab(true);
  await chrome.tabs.update(tab.id, { url: SELLERSPRITE_URL, active: true });
  await waitForTab(tab.id);
  await submitQuery(tab.id, asin);
  await waitForResult(tab.id, asin);
  await applyFilter(tab.id, filterPreset);

  const rawRows = [];
  let product = {};
  let pagesScraped = 0;
  const maxPages = Math.max(1, Math.ceil(maxKeywords / 50) + 1);
  while (rawRows.length < maxKeywords && pagesScraped < maxPages) {
    const page = await extractPage(tab.id);
    if (!page?.rawRows?.length) throw new Error("卖家精灵结果表没有可读取的关键词行");
    product = page.product || product;
    rawRows.push(...page.rawRows);
    pagesScraped += 1;
    if (rawRows.length >= maxKeywords || !page.hasNext) break;
    const previous = page.firstKeyword;
    if (!await clickNext(tab.id)) break;
    await waitForFirstKeywordChange(tab.id, previous);
  }
  const current = await chrome.tabs.get(tab.id);
  return { rawRows: rawRows.slice(0, maxKeywords), product, pagesScraped, pageUrl: current.url };
}

async function scrapeKeywordMiner(params) {
  const keyword = String(params.keyword || "").trim().replace(/\s+/g, " ");
  const maxKeywords = Math.max(1, Math.min(50, Number(params.maxKeywords) || 50));
  if (!keyword || keyword.length > 120) throw new Error("关键词必须为 1 至 120 个字符");

  const query = new URLSearchParams({ q: keyword, marketId: "1", batch: "0" });
  const tab = await getAutomationTab(true);
  await chrome.tabs.update(tab.id, { url: `${KEYWORD_MINER_URL}?${query}`, active: true });
  await waitForTab(tab.id);
  await waitForKeywordMinerResult(tab.id, keyword);
  const page = await extractKeywordMinerPage(tab.id);
  if (!page?.rawRows?.length) throw new Error("关键词挖掘结果表没有可读取的数据");
  const current = await chrome.tabs.get(tab.id);
  return {
    rawRows: page.rawRows.slice(0, maxKeywords),
    totalResults: page.totalResults,
    pageUrl: current.url,
  };
}

async function scrapeAbaResearch(params) {
  const queryType = params.queryType === "asin" ? "asin" : "keyword";
  let query = String(params.query || "").trim().replace(/\s+/g, " ");
  const maxKeywords = Math.max(1, Math.min(50, Number(params.maxKeywords) || 50));
  if (!query || query.length > 120) throw new Error("ABA 查询条件必须为 1 至 120 个字符");
  if (queryType === "asin") {
    query = query.toUpperCase();
    if (!/^[A-Z0-9]{10}$/.test(query)) throw new Error("ABA ASIN 查询必须使用 10 位 ASIN");
  }

  const queryString = new URLSearchParams({
    rankGrowthType: "W1",
    size: "50",
    page: "1",
    market: "COM",
    q: query,
    reverseType: "W",
    keywordBidMatchType: "exact",
    "order[field]": "searchfrequencyrank",
    "order[desc]": "false",
  });
  const tab = await getAutomationTab(true);
  await chrome.tabs.update(tab.id, { url: `${ABA_RESEARCH_URL}?${queryString}`, active: true });
  await waitForTab(tab.id);
  await waitForAbaResearchResult(tab.id, query);
  const page = await extractAbaResearchPage(tab.id);
  if (!page?.rawRows?.length) throw new Error("ABA 数据选品结果表没有可读取的数据");
  let productData = { rows: [], detailedKeywordCount: 0, asinCount: 0 };
  try {
    productData = await fetchAbaProductRows(tab.id, {
      rankGrowthType: "W1",
      size: 50,
      page: 1,
      market: "COM",
      q: query,
      reverseType: "W",
      keywordBidMatchType: "exact",
      order: { field: "searchfrequencyrank", desc: false },
    }, maxKeywords);
  } catch {
    // 页面表格仍可作为降级结果；商品 ASIN 详情会在下次连接正常时恢复。
  }
  const productsByKeyword = new Map(
    productData.rows.map((row) => [row.keyword, row.topProducts]),
  );
  const enrichedRows = page.rawRows.slice(0, maxKeywords).map((row) => ({
    ...row,
    topProducts: productsByKeyword.get(row.keyword) || [],
  }));
  const current = await chrome.tabs.get(tab.id);
  return {
    rawRows: enrichedRows,
    totalResults: page.totalResults,
    period: page.period,
    productCoverage: {
      keywordCount: productData.rows.length,
      asinCount: productData.asinCount,
      detailedKeywordCount: productData.detailedKeywordCount,
      detailKeywordLimit: ABA_PRODUCT_DETAIL_LIMIT,
    },
    pageUrl: current.url,
  };
}

chrome.runtime.onInstalled.addListener(() => void connect());
chrome.runtime.onStartup.addListener(() => void connect());
chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== "local" || (!changes.bridgeToken && !changes.bridgeUrl)) return;
  if (socket) socket.close(1000, "配置已更新");
  else void connect();
});
chrome.runtime.onMessage.addListener((message, _sender, sendResponseToPage) => {
  if (message?.type === "bridge_status") {
    chrome.storage.local.get(["bridgeState", "bridgeMessage"]).then(sendResponseToPage);
    return true;
  }
  if (message?.type === "bridge_reconnect") {
    if (socket) socket.close(1000, "手动重连");
    else void connect();
    sendResponseToPage({ ok: true });
  }
  if (message?.type === "open_sellersprite") {
    openSellerSprite().then(() => sendResponseToPage({ ok: true })).catch((error) => {
      sendResponseToPage({ ok: false, error: error.message });
    });
    return true;
  }
  return false;
});
chrome.action.onClicked.addListener(() => chrome.runtime.openOptionsPage());

void connect();
