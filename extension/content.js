/**
 * YT-DLP Universal Content Script
 * Automatically injects Download buttons into YouTube and streaming video pages.
 */

const BRIDGE_URL = "http://127.0.0.1:48922";

function showPageToast(message, isSuccess = true) {
  const existing = document.getElementById("ytdlp-active-toast");
  if (existing) existing.remove();

  const toast = document.createElement("div");
  toast.id = "ytdlp-active-toast";
  toast.className = "ytdlp-toast-notification";
  toast.style.borderLeftColor = isSuccess ? "#10b981" : "#ef4444";
  toast.textContent = message;

  document.body.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 4000);
}

async function sendUrlToDownloader(url, title = "", mode = "video") {
  try {
    const response = await fetch(`${BRIDGE_URL}/api/download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: url || window.location.href,
        title: title || document.title,
        mode: mode,
        auto_start: false
      })
    });

    if (response.ok) {
      showPageToast("✓ Sent video to YT-DLP Downloader!", true);
    } else {
      showPageToast("❌ Error sending to Downloader", false);
    }
  } catch (err) {
    showPageToast("⚠️ Downloader App is not running. Launch the app first!", false);
  }
}

// --- 1. YouTube Specific Button Injection ---
function injectYouTubeButton() {
  if (!window.location.hostname.includes("youtube.com")) return;
  if (!window.location.pathname.includes("/watch")) return;

  if (document.getElementById("ytdlp-yt-download-btn")) return;

  const targetContainer =
    document.querySelector("#top-level-buttons-computed") ||
    document.querySelector("#actions-inner #menu") ||
    document.querySelector("#actions #top-level-buttons") ||
    document.querySelector(".ytd-watch-metadata #actions");

  if (!targetContainer) return;

  const btn = document.createElement("button");
  btn.id = "ytdlp-yt-download-btn";
  btn.className = "ytdlp-yt-btn";
  btn.innerHTML = `
    <svg viewBox="0 0 24 24">
      <path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM17 13l-5 5-5-5h3V9h4v4h3z"/>
    </svg>
    <span>Download</span>
  `;

  btn.addEventListener("click", (e) => {
    e.preventDefault();
    e.stopPropagation();
    sendUrlToDownloader(window.location.href, document.title, "video");
  });

  targetContainer.appendChild(btn);
}

// --- 2. Generic Streaming Video Pill Injection ---
function injectGenericVideoPills() {
  if (window.location.hostname.includes("youtube.com")) return;

  const videos = document.querySelectorAll("video");
  videos.forEach((video) => {
    if (video.dataset.ytdlpInjected) return;
    video.dataset.ytdlpInjected = "true";

    const parent = video.parentElement;
    if (!parent) return;

    // Ensure parent is positioned
    const compStyle = window.getComputedStyle(parent);
    if (compStyle.position === "static") {
      parent.style.position = "relative";
    }

    const pill = document.createElement("div");
    pill.className = "ytdlp-floating-pill";
    pill.innerHTML = `⬇ Download Stream`;
    pill.title = "Send this video stream to YT-DLP Downloader";

    pill.addEventListener("click", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const videoSrc = video.src || video.currentSrc || window.location.href;
      sendUrlToDownloader(videoSrc, document.title, "video");
    });

    parent.appendChild(pill);
  });
}

// Observe DOM mutations to handle Single Page Applications (YouTube, Twitch, TikTok, etc.)
const observer = new MutationObserver(() => {
  injectYouTubeButton();
  injectGenericVideoPills();
});

observer.observe(document.body || document.documentElement, {
  childList: true,
  subtree: true
});

// Initial run
setTimeout(() => {
  injectYouTubeButton();
  injectGenericVideoPills();
}, 1000);
