const DEFAULT_BRIDGE_URL = "http://127.0.0.1:48922";

let currentTab = null;
let isConnected = false;

document.addEventListener("DOMContentLoaded", async () => {
  const statusIndicator = document.getElementById("bridge-status");
  const statusText = document.getElementById("status-text");
  const videoTitle = document.getElementById("video-title");
  const videoUrl = document.getElementById("video-url");
  const toast = document.getElementById("toast");

  const btnVideo = document.getElementById("btn-download-video");
  const btnAudio = document.getElementById("btn-download-audio");
  const btnSend = document.getElementById("btn-send-app");
  const chkAutostart = document.getElementById("chk-autostart");

  // Load autostart pref from storage
  chrome.storage.local.get(["autostart"], (res) => {
    if (res.autostart !== undefined) {
      chkAutostart.checked = res.autostart;
    }
  });

  chkAutostart.addEventListener("change", () => {
    chrome.storage.local.set({ autostart: chkAutostart.checked });
  });

  // Get current active tab
  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tabs && tabs.length > 0) {
      currentTab = tabs[0];
      videoTitle.textContent = currentTab.title || "Current Page";
      videoUrl.textContent = currentTab.url || "--";
    }
  } catch (e) {
    videoTitle.textContent = "Could not detect tab";
  }

  // Check connection to Desktop App
  async function checkBridge() {
    try {
      const resp = await fetch(`${DEFAULT_BRIDGE_URL}/api/status`, { method: "GET" });
      if (resp.ok) {
        const data = await resp.json();
        isConnected = true;
        statusIndicator.className = "status-indicator online";
        statusText.textContent = "Desktop Ready";
        enableButtons(true);
      } else {
        throw new Error("Bad response");
      }
    } catch (e) {
      isConnected = false;
      statusIndicator.className = "status-indicator offline";
      statusText.textContent = "App Offline";
      enableButtons(false);
    }
  }

  function enableButtons(enabled) {
    btnVideo.disabled = !enabled;
    btnAudio.disabled = !enabled;
    btnSend.disabled = !enabled;
  }

  function showToast(msg, type = "success") {
    toast.textContent = msg;
    toast.className = `toast ${type}`;
    setTimeout(() => {
      toast.className = "toast hidden";
    }, 3500);
  }

  async function sendToApp(mode = "video", autoStart = false) {
    if (!currentTab || !currentTab.url) {
      showToast("No valid URL found", "error");
      return;
    }

    try {
      const payload = {
        url: currentTab.url,
        title: currentTab.title || "",
        mode: mode,
        auto_start: autoStart || chkAutostart.checked
      };

      const resp = await fetch(`${DEFAULT_BRIDGE_URL}/api/download`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (resp.ok) {
        showToast("Sent to Desktop Downloader!", "success");
      } else {
        showToast("Error sending to App", "error");
      }
    } catch (err) {
      showToast("Could not reach Desktop App", "error");
    }
  }

  btnVideo.addEventListener("click", () => sendToApp("video", true));
  btnAudio.addEventListener("click", () => sendToApp("audio", true));
  btnSend.addEventListener("click", () => sendToApp("video", false));

  // Run initial bridge check
  await checkBridge();
});
