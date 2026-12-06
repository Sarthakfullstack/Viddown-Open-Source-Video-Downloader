const DEFAULT_PORT = 48922;

const VIDEO_QUALITIES = [
  "Best (Auto)",
  "2160p (4K)",
  "1440p (2K)",
  "1080p (FHD)",
  "720p (HD)",
  "480p",
  "360p"
];
const VIDEO_FORMATS = ["mp4", "mkv", "webm"];

const AUDIO_QUALITIES = ["320k", "256k", "192k", "128k"];
const AUDIO_FORMATS = ["mp3", "m4a", "flac", "aac", "wav", "opus"];

const VIDEO_SITE_REGEX = /(youtube\.com\/(watch|shorts|playlist)|youtu\.be\/|twitch\.tv\/|tiktok\.com\/|vimeo\.com\/|instagram\.com\/(reel|p)\/|x\.com\/.*\/status|twitter\.com\/.*\/status|kick\.com\/|dailymotion\.com\/)/i;

let currentTab = null;
let currentMode = "video";
let bridgePort = DEFAULT_PORT;
let openVideoTabs = [];

function getBridgeBase() {
  return `http://127.0.0.1:${bridgePort}`;
}

function populateSelectors(mode, savedQuality = null, savedFormat = null) {
  const selQ = document.getElementById("sel-quality");
  const selF = document.getElementById("sel-format");
  const qualities = mode === "audio" ? AUDIO_QUALITIES : VIDEO_QUALITIES;
  const formats = mode === "audio" ? AUDIO_FORMATS : VIDEO_FORMATS;

  selQ.innerHTML = "";
  for (const q of qualities) {
    const opt = document.createElement("option");
    opt.value = q;
    opt.textContent = mode === "audio" ? `${q}bps` : q;
    selQ.appendChild(opt);
  }
  if (savedQuality && qualities.includes(savedQuality)) {
    selQ.value = savedQuality;
  }

  selF.innerHTML = "";
  for (const f of formats) {
    const opt = document.createElement("option");
    opt.value = f;
    opt.textContent = f.toUpperCase();
    selF.appendChild(opt);
  }
  if (savedFormat && formats.includes(savedFormat)) {
    selF.value = savedFormat;
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const statusIndicator = document.getElementById("bridge-status");
  const statusText = document.getElementById("status-text");
  const videoTitle = document.getElementById("video-title");
  const videoUrl = document.getElementById("video-url");
  const toast = document.getElementById("toast");

  const tabVideo = document.getElementById("tab-video");
  const tabAudio = document.getElementById("tab-audio");
  const selQuality = document.getElementById("sel-quality");
  const selFormat = document.getElementById("sel-format");
  const chkSubs = document.getElementById("chk-subs");
  const chkAutostart = document.getElementById("chk-autostart");
  const inputPort = document.getElementById("input-port");

  const btnDownloadNow = document.getElementById("btn-download-now");
  const btnSendApp = document.getElementById("btn-send-app");
  const btnBatchTabs = document.getElementById("btn-batch-tabs");
  const openTabsCount = document.getElementById("open-tabs-count");

  const btnToggleSettings = document.getElementById("btn-toggle-settings");
  const settingsDrawer = document.getElementById("settings-drawer");
  const btnSaveSettings = document.getElementById("btn-save-settings");

  const streamsSection = document.getElementById("streams-section");
  const streamsList = document.getElementById("streams-list");
  const btnClearStreams = document.getElementById("btn-clear-streams");

  const recentSection = document.getElementById("recent-section");
  const recentList = document.getElementById("recent-list");

  function showToast(msg, type = "success") {
    toast.textContent = msg;
    toast.className = `toast ${type}`;
    setTimeout(() => {
      toast.className = "toast hidden";
    }, 3500);
  }

  function setControlsEnabled(enabled) {
    btnDownloadNow.disabled = !enabled;
    btnSendApp.disabled = !enabled;
    btnBatchTabs.disabled = !enabled || openVideoTabs.length === 0;
  }

  // Load saved preferences
  const prefs = await chrome.storage.local.get([
    "bridgePort",
    "autostart",
    "mode",
    "quality",
    "format",
    "subs"
  ]);

  bridgePort = parseInt(prefs.bridgePort, 10) || DEFAULT_PORT;
  inputPort.value = String(bridgePort);
  chkAutostart.checked = prefs.autostart !== undefined ? prefs.autostart : true;
  chkSubs.checked = Boolean(prefs.subs);
  currentMode = prefs.mode === "audio" ? "audio" : "video";

  if (currentMode === "audio") {
    tabAudio.classList.add("active");
    tabVideo.classList.remove("active");
  }
  populateSelectors(currentMode, prefs.quality, prefs.format);

  function savePresetPrefs() {
    chrome.storage.local.set({
      mode: currentMode,
      quality: selQuality.value,
      format: selFormat.value,
      subs: chkSubs.checked
    });
  }

  tabVideo.addEventListener("click", () => {
    currentMode = "video";
    tabVideo.classList.add("active");
    tabAudio.classList.remove("active");
    populateSelectors("video");
    savePresetPrefs();
  });

  tabAudio.addEventListener("click", () => {
    currentMode = "audio";
    tabAudio.classList.add("active");
    tabVideo.classList.remove("active");
    populateSelectors("audio");
    savePresetPrefs();
  });

  selQuality.addEventListener("change", savePresetPrefs);
  selFormat.addEventListener("change", savePresetPrefs);
  chkSubs.addEventListener("change", savePresetPrefs);

  btnToggleSettings.addEventListener("click", () => {
    settingsDrawer.classList.toggle("hidden");
  });

  btnSaveSettings.addEventListener("click", async () => {
    const parsed = parseInt(inputPort.value, 10);
    bridgePort = parsed >= 1024 && parsed <= 65535 ? parsed : DEFAULT_PORT;
    inputPort.value = String(bridgePort);
    await chrome.storage.local.set({
      bridgePort,
      autostart: chkAutostart.checked
    });
    settingsDrawer.classList.add("hidden");
    await checkBridge();
    showToast("Settings saved!", "success");
  });

  // Load tabs (active tab + all open video tabs)
  try {
    const allTabs = await chrome.tabs.query({ currentWindow: true });
    openVideoTabs = allTabs.filter((t) => t.url && VIDEO_SITE_REGEX.test(t.url));
    openTabsCount.textContent = String(openVideoTabs.length);

    const active = allTabs.find((t) => t.active);
    if (active) {
      currentTab = active;
      videoTitle.textContent = active.title || "Active Page";
      videoUrl.textContent = active.url || "--";

      // Load detected streams for this tab from background
      chrome.runtime.sendMessage({ action: "getTabStreams", tabId: active.id }, (res) => {
        const streams = (res && res.streams) || [];
        renderStreams(streams);
      });
    }
  } catch {
    videoTitle.textContent = "Could not detect tab";
  }

  function renderStreams(streams) {
    if (!streams || streams.length === 0) {
      streamsSection.classList.add("hidden");
      return;
    }
    streamsSection.classList.remove("hidden");
    streamsList.innerHTML = "";

    for (const s of streams) {
      const row = document.createElement("div");
      row.className = "stream-item";

      const badge = document.createElement("span");
      badge.className = "stream-badge";
      badge.textContent = s.type;

      const label = document.createElement("span");
      label.className = "stream-url";
      label.textContent = s.url;
      label.title = s.url;

      const grab = document.createElement("button");
      grab.className = "grab-btn";
      grab.textContent = "Grab";
      grab.addEventListener("click", () => {
        sendDownload(s.url, currentTab ? currentTab.title : "Detected Stream", true);
      });

      row.appendChild(badge);
      row.appendChild(label);
      row.appendChild(grab);
      streamsList.appendChild(row);
    }
  }

  btnClearStreams.addEventListener("click", () => {
    if (!currentTab) return;
    chrome.runtime.sendMessage({ action: "clearTabStreams", tabId: currentTab.id }, () => {
      renderStreams([]);
    });
  });

  function renderRecent(recent) {
    if (!recent || recent.length === 0) {
      recentSection.classList.add("hidden");
      return;
    }
    recentSection.classList.remove("hidden");
    recentList.innerHTML = "";

    for (const item of recent.slice(0, 3)) {
      const row = document.createElement("div");
      row.className = "recent-item";

      const title = document.createElement("span");
      title.className = "recent-title";
      title.textContent = item.title || "Untitled";
      title.title = item.title || "";

      const meta = document.createElement("span");
      const failed = item.status === "Failed";
      meta.className = `recent-meta ${failed ? "failed" : ""}`;
      meta.textContent = failed ? "Failed" : item.filesize_str || item.status;

      row.appendChild(title);
      row.appendChild(meta);
      recentList.appendChild(row);
    }
  }

  async function checkBridge() {
    try {
      const resp = await fetch(`${getBridgeBase()}/api/status`, { method: "GET" });
      if (!resp.ok) throw new Error("Bad response");
      const data = await resp.json();
      statusIndicator.className = "status-indicator online";
      statusText.textContent = `Connected v${data.version || "2.0"}`;
      setControlsEnabled(true);
      renderRecent(data.recent_downloads || []);
    } catch {
      statusIndicator.className = "status-indicator offline";
      statusText.textContent = "App Offline";
      setControlsEnabled(false);
      recentSection.classList.add("hidden");
    }
  }

  async function sendDownload(targetUrl, title, autoStart) {
    if (!targetUrl || !targetUrl.startsWith("http")) {
      showToast("Open a valid http/https page first", "error");
      return;
    }
    try {
      const resp = await fetch(`${getBridgeBase()}/api/download`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: targetUrl,
          title: title || "",
          mode: currentMode,
          quality: selQuality.value,
          format_ext: selFormat.value,
          embed_subs: chkSubs.checked,
          auto_start: autoStart
        })
      });
      if (!resp.ok) throw new Error("Server error");
      showToast(autoStart ? "Download started in Viddown!" : "Loaded in Viddown!", "success");
    } catch {
      showToast("Could not reach Viddown Desktop", "error");
    }
  }

  btnDownloadNow.addEventListener("click", () => {
    sendDownload(
      currentTab ? currentTab.url : "",
      currentTab ? currentTab.title : "",
      chkAutostart.checked
    );
  });

  btnSendApp.addEventListener("click", () => {
    sendDownload(
      currentTab ? currentTab.url : "",
      currentTab ? currentTab.title : "",
      false
    );
  });

  btnBatchTabs.addEventListener("click", async () => {
    if (openVideoTabs.length === 0) return;
    try {
      const resp = await fetch(`${getBridgeBase()}/api/batch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          urls: openVideoTabs.map((t) => t.url),
          mode: currentMode,
          format_ext: selFormat.value,
          auto_start: false
        })
      });
      if (!resp.ok) throw new Error("Batch failed");
      showToast(`Queued ${openVideoTabs.length} tabs in Batch view!`, "success");
    } catch {
      showToast("Could not send batch to Viddown", "error");
    }
  });

  await checkBridge();
});
