const CONFIG_URL = "http://127.0.0.1:8001/api/browser/bridge-config";
const form = document.getElementById("settings-form");
const bridgeUrl = document.getElementById("bridge-url");
const bridgeToken = document.getElementById("bridge-token");
const notice = document.getElementById("notice");
const statusDot = document.getElementById("status-dot");
const statusText = document.getElementById("status-text");

function setNotice(message, error = false) {
  notice.textContent = message;
  notice.className = error ? "error" : "success";
}

async function renderStatus() {
  const status = await chrome.runtime.sendMessage({ type: "bridge_status" });
  const connected = status?.bridgeState === "connected";
  statusDot.className = connected ? "connected" : "error";
  statusText.textContent = status?.bridgeMessage || "尚未连接";
}

async function detectConfig(showNotice = true) {
  try {
    const response = await fetch(CONFIG_URL, { cache: "no-store" });
    if (!response.ok) throw new Error("请先启动 sellersprite-keyword-agent 后端");
    const config = await response.json();
    bridgeUrl.value = config.websocketUrl;
    bridgeToken.value = config.token;
    await chrome.storage.local.set({ bridgeUrl: config.websocketUrl, bridgeToken: config.token });
    if (showNotice) setNotice("已读取本机配置，正在连接。");
    await chrome.runtime.sendMessage({ type: "bridge_reconnect" });
    setTimeout(renderStatus, 800);
  } catch (error) {
    setNotice(error instanceof Error ? error.message : String(error), true);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const url = bridgeUrl.value.trim();
  const token = bridgeToken.value.trim();
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    setNotice("WebSocket 地址格式不正确。", true);
    return;
  }
  if (
    parsed.protocol !== "ws:"
    || parsed.hostname !== "127.0.0.1"
    || parsed.port !== "8001"
    || parsed.pathname !== "/ws/browser-bridge"
  ) {
    setNotice("为安全起见，桥接地址必须是本工程的 127.0.0.1:8001 WebSocket。", true);
    return;
  }
  if (token.length < 32) {
    setNotice("桥接 Token 不完整。", true);
    return;
  }
  await chrome.storage.local.set({ bridgeUrl: url, bridgeToken: token });
  setNotice("配置已保存，正在连接。");
  await chrome.runtime.sendMessage({ type: "bridge_reconnect" });
  setTimeout(renderStatus, 800);
});

document.getElementById("detect").addEventListener("click", () => detectConfig(true));
document.getElementById("reconnect").addEventListener("click", async () => {
  await chrome.runtime.sendMessage({ type: "bridge_reconnect" });
  setNotice("正在重新连接。");
  setTimeout(renderStatus, 800);
});
document.getElementById("open-sellersprite").addEventListener("click", async () => {
  const result = await chrome.runtime.sendMessage({ type: "open_sellersprite" });
  if (!result?.ok) setNotice(result?.error || "无法打开卖家精灵", true);
});

async function initialize() {
  const stored = await chrome.storage.local.get(["bridgeUrl", "bridgeToken"]);
  bridgeUrl.value = stored.bridgeUrl || bridgeUrl.value;
  bridgeToken.value = stored.bridgeToken || "";
  if (!stored.bridgeToken) await detectConfig(false);
  await renderStatus();
}

void initialize();
