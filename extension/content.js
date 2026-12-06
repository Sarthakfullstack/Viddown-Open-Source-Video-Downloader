/**
 * Viddown Content Script (v2.0.0)
 * - YouTube Watch Page split button + quick quality/MP3 menu
 * - YouTube Shorts action rail button
 * - Generic HTML5 video player quick-grab pill (avoids invalid blob:/data: URLs)
 * - In-page toast notifications for background shortcuts & context menus
 */

function showPageToast(message, isSuccess = true) {
  const existing = document.getElementById("ytdlp-active-toast");
  if (existing) existing.remove();

  const toast = document.createElement("div");
  toast.id = "ytdlp-active-toast";
  toast.className = "ytdlp-toast-notification";
  toast.style.borderLeftColor = isSuccess ? "#10b981" : "#ef4444";
  toast.textContent = message;

  (document.body || document.documentElement).appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 3800);
}

function sendViaBackground(payload) {
  chrome.runtime.sendMessage({ action: "sendDownload", payload }, (res) => {
    if (chrome.runtime.lastError || !res || !res.ok) {
      showPageToast("⚠️ Viddown Desktop is offline. Open Viddown first!", false);
    } else {
      showPageToast("✓ Sent to Viddown Desktop!", true);
    }
  });
}

// Listen for toast messages from background context menus / shortcuts
chrome.runtime.onMessage.addListener((msg) => {
  if (msg && msg.action === "showToast") {
    showPageToast(msg.message, msg.success);
  }
});

// --- 1. YouTube Watch Page Split Button ---
function injectYouTubeButton() {
  if (!window.location.hostname.includes("youtube.com")) return;
  if (!window.location.pathname.includes("/watch")) return;
  if (document.getElementById("ytdlp-yt-split")) return;

  const targetContainer =
    document.querySelector("#top-level-buttons-computed") ||
    document.querySelector("#actions-inner #menu") ||
    document.querySelector("#actions #top-level-buttons") ||
    document.querySelector(".ytd-watch-metadata #actions");

  if (!targetContainer) return;

  const wrap = document.createElement("div");
  wrap.id = "ytdlp-yt-split";
  wrap.className = "ytdlp-yt-split";

  const mainBtn = document.createElement("button");
  mainBtn.className = "ytdlp-yt-btn";
  mainBtn.innerHTML = `
    <svg viewBox="0 0 24 24">
      <path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM17 13l-5 5-5-5h3V9h4v4h3z"/>
    </svg>
    <span>Viddown</span>
  `;

  const caretBtn = document.createElement("button");
  caretBtn.className = "ytdlp-yt-caret";
  caretBtn.textContent = "▾";
  caretBtn.title = "Quick Format Options";

  const menu = document.createElement("div");
  menu.className = "ytdlp-dropdown";

  const presets = [
    { label: "🎬 Best Video (Auto)", mode: "video", quality: "Best (Auto)", format_ext: "mp4", auto_start: true },
    { label: "📺 1080p Full HD (MP4)", mode: "video", quality: "1080p (FHD)", format_ext: "mp4", auto_start: true },
    { label: "🎵 Audio Only (MP3 320k)", mode: "audio", quality: "320k", format_ext: "mp3", auto_start: true },
    { label: "📥 Open in App (Preview)", mode: "video", quality: "Best (Auto)", format_ext: "mp4", auto_start: false }
  ];

  for (const p of presets) {
    const item = document.createElement("button");
    item.className = "ytdlp-drop-item";
    item.textContent = p.label;
    item.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      menu.classList.remove("open");
      sendViaBackground({
        url: window.location.href,
        title: document.title,
        mode: p.mode,
        quality: p.quality,
        format_ext: p.format_ext,
        auto_start: p.auto_start
      });
    });
    menu.appendChild(item);
  }

  mainBtn.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    sendViaBackground({
      url: window.location.href,
      title: document.title,
      mode: "video",
      quality: "Best (Auto)",
      format_ext: "mp4",
      auto_start: false
    });
  });

  caretBtn.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    menu.classList.toggle("open");
  });

  document.addEventListener("click", () => {
    menu.classList.remove("open");
  });

  wrap.appendChild(mainBtn);
  wrap.appendChild(caretBtn);
  wrap.appendChild(menu);
  targetContainer.appendChild(wrap);
}

// --- 2. YouTube Shorts Action Rail Button ---
function injectYouTubeShortsButton() {
  if (!window.location.hostname.includes("youtube.com")) return;
  if (!window.location.pathname.includes("/shorts/")) return;

  const activeRenderer = document.querySelector("ytd-reel-video-renderer[is-active] #actions") ||
                         document.querySelector("ytd-reel-video-renderer #actions");
  if (!activeRenderer || activeRenderer.querySelector(".ytdlp-shorts-btn")) return;

  const btn = document.createElement("button");
  btn.className = "ytdlp-shorts-btn";
  btn.title = "Download Short with Viddown";
  btn.innerHTML = `<svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor"><path d="M5 20h14v-2H5v2zm7-18v10.17l3.59-3.58L17 10l-5 5-5-5 1.41-1.41L11 12.17V2h1z"/></svg>`;

  btn.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    sendViaBackground({
      url: window.location.href,
      title: document.title,
      mode: "video",
      quality: "Best (Auto)",
      format_ext: "mp4",
      auto_start: true
    });
  });

  activeRenderer.appendChild(btn);
}

// --- 3. Generic Streaming Video Pill Injection ---
function resolveSafeVideoUrl(video) {
  const candidate = video.currentSrc || video.src || "";
  if (candidate && candidate.startsWith("http")) {
    return candidate;
  }
  return window.location.href;
}

function injectGenericVideoPills() {
  if (window.location.hostname.includes("youtube.com")) return;

  const videos = document.querySelectorAll("video");
  videos.forEach((video) => {
    if (video.dataset.ytdlpInjected) return;
    const rect = video.getBoundingClientRect();
    if (rect.width < 160 || rect.height < 100) return;

    const parent = video.parentElement;
    if (!parent) return;

    video.dataset.ytdlpInjected = "true";
    const compStyle = window.getComputedStyle(parent);
    if (compStyle.position === "static") {
      parent.style.position = "relative";
    }

    const pill = document.createElement("div");
    pill.className = "ytdlp-floating-pill";

    const label = document.createElement("span");
    label.textContent = "Viddown";

    const btnVid = document.createElement("button");
    btnVid.className = "ytdlp-pill-action";
    btnVid.textContent = "⬇ Video";
    btnVid.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      sendViaBackground({
        url: resolveSafeVideoUrl(video),
        title: document.title,
        mode: "video",
        quality: "Best (Auto)",
        format_ext: "mp4",
        auto_start: true
      });
    });

    const btnAud = document.createElement("button");
    btnAud.className = "ytdlp-pill-action audio";
    btnAud.textContent = "🎵 MP3";
    btnAud.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      sendViaBackground({
        url: resolveSafeVideoUrl(video),
        title: document.title,
        mode: "audio",
        quality: "320k",
        format_ext: "mp3",
        auto_start: true
      });
    });

    pill.appendChild(label);
    pill.appendChild(btnVid);
    pill.appendChild(btnAud);
    parent.appendChild(pill);
  });
}

function runInjectors() {
  injectYouTubeButton();
  injectYouTubeShortsButton();
  injectGenericVideoPills();
}

window.addEventListener("yt-navigate-finish", () => {
  setTimeout(runInjectors, 600);
});

const observer = new MutationObserver(() => {
  runInjectors();
});

observer.observe(document.body || document.documentElement, {
  childList: true,
  subtree: true
});

setTimeout(runInjectors, 1000);
