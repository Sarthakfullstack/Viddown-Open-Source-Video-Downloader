/**
 * Background Service Worker for YT-DLP Extension
 */

const BRIDGE_URL = "http://127.0.0.1:48922";

chrome.runtime.onInstalled.addListener(() => {
  // Create Context Menu Items
  chrome.contextMenus.create({
    id: "ytdlp-download-video",
    title: "📥 Download Video with YT-DLP",
    contexts: ["page", "link", "video", "audio"]
  });

  chrome.contextMenus.create({
    id: "ytdlp-download-audio",
    title: "🎵 Extract Audio (MP3) with YT-DLP",
    contexts: ["page", "link", "video", "audio"]
  });
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const targetUrl = info.linkUrl || info.srcUrl || info.pageUrl || (tab ? tab.url : "");
  if (!targetUrl) return;

  const isAudio = info.menuItemId === "ytdlp-download-audio";
  const mode = isAudio ? "audio" : "video";

  try {
    await fetch(`${BRIDGE_URL}/api/download`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: targetUrl,
        title: tab ? tab.title : "",
        mode: mode,
        auto_start: false
      })
    });
  } catch (err) {
    console.error("Could not send link to Desktop Downloader:", err);
  }
});
