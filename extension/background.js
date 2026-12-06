/**
 * Viddown Companion Service Worker (v2.0.0)
 * - Live HLS/DASH/MP4 network stream sniffer per tab
 * - Context menu shortcuts (Video, 1080p MP4, MP3, Batch)
 * - Keyboard shortcut (Alt+Shift+D)
 * - Configurable bridge port communication
 */

const DEFAULT_PORT = 48922;
const MAX_STREAMS_PER_TAB = 12;

// In-memory stream store keyed by tabId -> Array<{ url, type, ts }>
const tabStreams = new Map();

const STREAM_REGEX = /\.(m3u8|mpd|mp4|webm|m4v|mp3|m4a|aac|opus)(\?|$)/i;
const IGNORE_HOST_REGEX = /(googlevideo\.com|doubleclick\.net|googlesyndication\.com|youtube\.com\/ptracking)/i;

async function getBridgeBaseUrl() {
  try {
    const res = await chrome.storage.local.get(["bridgePort"]);
    const port = parseInt(res.bridgePort, 10) || DEFAULT_PORT;
    return `http://127.0.0.1:${port}`;
  } catch {
    return `http://127.0.0.1:${DEFAULT_PORT}`;
  }
}

function classifyStream(url) {
  const lower = url.toLowerCase();
  if (lower.includes(".m3u8")) return "HLS";
  if (lower.includes(".mpd")) return "DASH";
  if (lower.includes(".mp3") || lower.includes(".m4a") || lower.includes(".aac") || lower.includes(".opus")) return "AUDIO";
  return "VIDEO";
}

function updateBadgeForTab(tabId) {
  if (tabId < 0) return;
  const list = tabStreams.get(tabId) || [];
  if (list.length > 0) {
    chrome.action.setBadgeText({ tabId, text: String(list.length) }).catch(() => {});
    chrome.action.setBadgeBackgroundColor({ tabId, color: "#FF0033" }).catch(() => {});
  } else {
    chrome.action.setBadgeText({ tabId, text: "" }).catch(() => {});
  }
}

// --- 1. Network Stream Sniffer ---
chrome.webRequest.onBeforeRequest.addListener(
  (details) => {
    const { tabId, url, type } = details;
    if (tabId < 0 || !url || !url.startsWith("http")) return;
    if (IGNORE_HOST_REGEX.test(url)) return;

    const isMediaType = type === "media" || STREAM_REGEX.test(url);
    if (!isMediaType) return;

    const existing = tabStreams.get(tabId) || [];
    if (existing.some((item) => item.url === url)) return;

    const entry = {
      url,
      type: classifyStream(url),
      ts: Date.now()
    };

    const updated = [entry, ...existing].slice(0, MAX_STREAMS_PER_TAB);
    tabStreams.set(tabId, updated);
    updateBadgeForTab(tabId);
  },
  { urls: ["<all_urls>"] }
);

chrome.tabs.onRemoved.addListener((tabId) => {
  tabStreams.delete(tabId);
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo) => {
  if (changeInfo.url) {
    tabStreams.delete(tabId);
    updateBadgeForTab(tabId);
  }
});

// --- 2. Context Menus ---
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "viddown-video-best",
      title: "🎬 Download Video (Best Quality)",
      contexts: ["page", "link", "video", "audio"]
    });
    chrome.contextMenus.create({
      id: "viddown-video-1080",
      title: "📺 Download Video (1080p MP4)",
      contexts: ["page", "link", "video", "audio"]
    });
    chrome.contextMenus.create({
      id: "viddown-audio-mp3",
      title: "🎵 Extract Audio (MP3 320k)",
      contexts: ["page", "link", "video", "audio"]
    });
    chrome.contextMenus.create({
      id: "viddown-add-batch",
      title: "📋 Send to Batch Queue",
      contexts: ["page", "link", "video"]
    });
  });
});

async function sendToBridge(endpoint, payload, tabId = null) {
  const baseUrl = await getBridgeBaseUrl();
  try {
    const resp = await fetch(`${baseUrl}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    if (tabId) {
      chrome.tabs.sendMessage(tabId, {
        action: "showToast",
        message: "✓ Sent to Viddown Desktop!",
        success: true
      }).catch(() => {});
    }
    return { ok: true };
  } catch (err) {
    if (tabId) {
      chrome.tabs.sendMessage(tabId, {
        action: "showToast",
        message: "⚠️ Viddown Desktop is offline. Open Viddown first!",
        success: false
      }).catch(() => {});
    }
    return { ok: false, error: err.message };
  }
}

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  let targetUrl = info.linkUrl || info.srcUrl || info.pageUrl || (tab ? tab.url : "");
  if (!targetUrl || targetUrl.startsWith("blob:") || targetUrl.startsWith("data:")) {
    targetUrl = info.pageUrl || (tab ? tab.url : "");
  }
  if (!targetUrl) return;

  const tabId = tab ? tab.id : null;
  const title = tab ? tab.title : "";

  if (info.menuItemId === "viddown-add-batch") {
    await sendToBridge("/api/batch", { urls: [targetUrl], mode: "video", format_ext: "mp4", auto_start: false }, tabId);
    return;
  }

  let payload = { url: targetUrl, title, auto_start: true };
  if (info.menuItemId === "viddown-audio-mp3") {
    payload = { ...payload, mode: "audio", quality: "320k", format_ext: "mp3" };
  } else if (info.menuItemId === "viddown-video-1080") {
    payload = { ...payload, mode: "video", quality: "1080p (FHD)", format_ext: "mp4" };
  } else {
    payload = { ...payload, mode: "video", quality: "Best (Auto)", format_ext: "mp4", auto_start: false };
  }

  await sendToBridge("/api/download", payload, tabId);
});

// --- 3. Keyboard Shortcut ---
chrome.commands.onCommand.addListener(async (command) => {
  if (command === "quick-send-video") {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab && tab.url && tab.url.startsWith("http")) {
      await sendToBridge(
        "/api/download",
        { url: tab.url, title: tab.title || "", mode: "video", quality: "Best (Auto)", format_ext: "mp4", auto_start: false },
        tab.id
      );
    }
  }
});

// --- 4. Message Bus for Popup & Content Script ---
chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.action === "getTabStreams") {
    const list = tabStreams.get(msg.tabId) || [];
    sendResponse({ streams: list });
    return false;
  }

  if (msg.action === "clearTabStreams") {
    tabStreams.delete(msg.tabId);
    updateBadgeForTab(msg.tabId);
    sendResponse({ ok: true });
    return false;
  }

  if (msg.action === "sendDownload") {
    sendToBridge("/api/download", msg.payload, sender.tab ? sender.tab.id : null).then(sendResponse);
    return true;
  }

  if (msg.action === "sendBatch") {
    sendToBridge("/api/batch", msg.payload, sender.tab ? sender.tab.id : null).then(sendResponse);
    return true;
  }

  return false;
});
