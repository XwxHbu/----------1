const API_BASE = "";
const chatBox = document.getElementById("chatBox");
const chatInput = document.getElementById("chatInput");
const statusText = document.getElementById("statusText");
const previewBar = document.getElementById("previewBar");
const imagePreview = document.getElementById("imagePreview");
const previewName = document.getElementById("previewName");
const imageActionModal = document.getElementById("imageActionModal");
const cameraModal = document.getElementById("cameraModal");
const cameraVideo = document.getElementById("cameraVideo");
const imageInput = document.getElementById("imageInput");
const recordList = document.getElementById("recordList");
const exportModal = document.getElementById("exportModal");
const shareModal = document.getElementById("shareModal");
const shareMessageList = document.getElementById("shareMessageList");

let lastAnswer = "";
let pendingImage = null;
let cameraStream = null;
let isGenerating = false;
let isRecording = false;
let mediaRecorder = null;
let chunks = [];
let currentConversationId = null;
let exportTargetConvId = null;
let shareTargetConvId = null;

let typeQueue = [];
let typing = false;

function startTyping(bubble) {
  if (typing) return;
  typing = true;

  function tick() {
    if (!typeQueue.length) {
      typing = false;
      renderAssistant(bubble, bubble.dataset.raw || "");
      return;
    }
    const ch = typeQueue.shift();
    bubble.dataset.raw = (bubble.dataset.raw || "") + ch;
    bubble.textContent = bubble.dataset.raw;
    chatBox.scrollTop = chatBox.scrollHeight;
    setTimeout(tick, 18);
  }
  tick();
}

function renderAssistant(el, text) {
  const html = String(text || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  el.innerHTML = html;
}

function addMsg(role, text) {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  if (role === "assistant") {
    div.dataset.raw = text;
    renderAssistant(div, text);
  } else {
    div.textContent = text;
  }
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
  return div;
}

function addImageMsg(url, name) {
  const div = document.createElement("div");
  div.className = "msg image";
  const img = document.createElement("img");
  img.src = url;
  img.alt = name || "图片";
  div.appendChild(img);
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
  return div;
}

function setStatus(text) {
  statusText.textContent = text || "";
}

function friendlyError(status) {
  if (status === 429) return "当前请求较频繁，请稍后重试";
  if (status >= 500) return "当前服务繁忙，请稍后重试";
  return "请求失败，请稍后重试";
}

function clearPreview() {
  pendingImage = null;
  imageInput.value = "";
  previewBar.classList.add("hidden");
}

function escapeHtml(s) {
  return String(s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function resetChatBox() {
  chatBox.innerHTML = `<div class="msg assistant">你好，我是助农问诊顾问。可以拍照或上传叶片图片，也可以直接说话或输入问题。</div>`;
}

// ===== 会话 =====
async function createConversation() {
  try {
    const res = await fetch(`${API_BASE}/conversations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "新对话" }),
    });
    if (!res.ok) return null;
    const conv = await res.json();
    currentConversationId = conv.id;
    return conv;
  } catch (e) {
    console.warn("create conversation failed", e);
    return null;
  }
}

async function ensureConversation() {
  if (!currentConversationId) await createConversation();
}

function closeAllPopovers() {
  document.querySelectorAll(".menu-popover").forEach((el) => el.remove());
}

async function loadConversations() {
  try {
    const res = await fetch(`${API_BASE}/conversations`);
    if (!res.ok) return;
    const list = await res.json();
    recordList.innerHTML = "";
    if (!Array.isArray(list) || !list.length) {
      recordList.innerHTML = `<div class="record-empty">暂无对话</div>`;
      return;
    }
    for (const c of list) {
      const div = document.createElement("div");
      div.className = "record-item" + (c.id === currentConversationId ? " active" : "");
      div.innerHTML = `
        <div class="title">${escapeHtml(c.title || "新对话")}</div>
        <div class="meta">${escapeHtml((c.updated_at || "").slice(0, 16).replace("T", " "))}</div>
        <button class="more-btn" title="更多">···</button>
      `;
      div.onclick = () => selectConversation(c.id);
      div.querySelector(".more-btn").onclick = (e) => {
        e.stopPropagation();
        const existing = div.querySelector(".menu-popover");
        closeAllPopovers();
        if (existing) return;

        const menu = document.createElement("div");
        menu.className = "menu-popover";
        menu.innerHTML = `
          <button data-action="export">导出</button>
          <button data-action="share">分享</button>
          <button data-action="delete" class="danger">删除</button>
        `;
        menu.querySelector('[data-action="export"]').onclick = (ev) => {
          ev.stopPropagation();
          menu.remove();
          openExportModal(c.id);
        };
        menu.querySelector('[data-action="share"]').onclick = (ev) => {
          ev.stopPropagation();
          menu.remove();
          openShareModal(c.id);
        };
        menu.querySelector('[data-action="delete"]').onclick = async (ev) => {
          ev.stopPropagation();
          menu.remove();
          if (!confirm(`删除会话「${c.title || "新对话"}」？`)) return;
          await deleteConversation(c.id);
        };
        div.appendChild(menu);
      };
      recordList.appendChild(div);
    }
  } catch (e) {
    console.warn("load conversations failed", e);
  }
}

document.addEventListener("click", () => closeAllPopovers());

async function deleteConversation(convId) {
  try {
    const res = await fetch(`${API_BASE}/conversations/${convId}`, { method: "DELETE" });
    if (!res.ok) throw new Error("删除失败");
    if (currentConversationId === convId) {
      currentConversationId = null;
      resetChatBox();
    }
    await loadConversations();
  } catch (e) {
    alert(e.message || "删除失败");
  }
}

// ===== 导出弹窗 =====
function openExportModal(convId) {
  exportTargetConvId = convId;
  exportModal.classList.remove("hidden");
}
document.getElementById("cancelExportBtn").onclick = () => {
  exportModal.classList.add("hidden");
};
document.getElementById("confirmExportBtn").onclick = async () => {
  if (!exportTargetConvId) return;
  const fmt = document.querySelector('input[name="exportFmt"]:checked').value;
  try {
    const res = await fetch(
      `${API_BASE}/conversations/${exportTargetConvId}/export?fmt=${fmt}`
    );
    if (!res.ok) throw new Error("导出失败");
    const data = await res.json();
    let content, mime, ext;
    if (fmt === "json") {
      content = JSON.stringify(data.content, null, 2);
      mime = "application/json;charset=utf-8";
      ext = "json";
    } else {
      content = data.content || "";
      mime = "text/plain;charset=utf-8";
      ext = fmt === "txt" ? "txt" : "md";
    }
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${(data.title || "会话").replace(/[\\/:*?"<>|]/g, "_")}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
    exportModal.classList.add("hidden");
  } catch (e) {
    alert(e.message || "导出失败");
  }
};

// ===== 分享弹窗：选择消息 =====
async function openShareModal(convId) {
  shareTargetConvId = convId;
  shareMessageList.innerHTML = "加载中...";
  shareModal.classList.remove("hidden");
  try {
    const res = await fetch(`${API_BASE}/messages?conversation_id=${convId}&limit=200`);
    if (!res.ok) throw new Error("加载消息失败");
    const list = await res.json();
    shareMessageList.innerHTML = "";
    if (!Array.isArray(list) || !list.length) {
      shareMessageList.innerHTML = `<div class="record-empty">没有消息</div>`;
      return;
    }
    for (const m of list) {
      const item = document.createElement("label");
      item.className = "share-msg-item";
      item.innerHTML = `
        <input type="checkbox" value="${m.id}" checked>
        <span class="role">${m.role === "user" ? "用户" : "助手"}</span>
        <span class="text">${escapeHtml(m.image_url ? "[图片]" : m.content || "")}</span>
      `;
      shareMessageList.appendChild(item);
    }
  } catch (e) {
    shareMessageList.innerHTML = `<div class="record-empty">加载失败</div>`;
  }
}
document.getElementById("cancelShareBtn").onclick = () => {
  shareModal.classList.add("hidden");
};
document.getElementById("confirmShareBtn").onclick = async () => {
  if (!shareTargetConvId) return;
  const checked = Array.from(
    shareMessageList.querySelectorAll('input[type="checkbox"]:checked')
  ).map((el) => el.value);
  if (!checked.length) return alert("请至少选择一条消息");

  try {
    const res = await fetch(
      `${API_BASE}/conversations/${shareTargetConvId}/export?fmt=markdown&message_ids=${checked.join(",")}`
    );
    if (!res.ok) throw new Error("生成分享内容失败");
    const data = await res.json();
    const text = data.content || "";

    if (navigator.share) {
      await navigator.share({ title: data.title || "助农问诊会话", text });
    } else {
      await navigator.clipboard.writeText(text);
      alert("当前浏览器不支持系统分享，已将所选消息复制到剪贴板");
    }
    shareModal.classList.add("hidden");
  } catch (e) {
    alert(e.message || "分享失败");
  }
};

async function selectConversation(convId) {
  currentConversationId = convId;
  try {
    const res = await fetch(`${API_BASE}/messages?conversation_id=${convId}&limit=200`);
    if (!res.ok) return;
    const list = await res.json();
    resetChatBox();
    for (const m of list) {
      if (m.image_url) addImageMsg(m.image_url, "历史图片");
      if (m.content) addMsg(m.role === "user" ? "user" : "assistant", m.content);
    }
  } catch (e) {
    console.warn("load messages failed", e);
  }
  await loadConversations();
}

async function loadLatestConversation() {
  try {
    const res = await fetch(`${API_BASE}/conversations`);
    if (!res.ok) return;
    const list = await res.json();
    if (Array.isArray(list) && list.length) {
      await selectConversation(list[0].id);
    } else {
      await createConversation();
      resetChatBox();
      await loadConversations();
    }
  } catch (e) {
    console.warn("load latest conversation failed", e);
  }
}

async function saveMessage(role, content, imageUrl = null) {
  await ensureConversation();
  try {
    await fetch(`${API_BASE}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        conversation_id: currentConversationId,
        role,
        content,
        image_url: imageUrl,
      }),
    });
  } catch (e) {
    console.warn("save message failed", e);
  }
}

window.addEventListener("DOMContentLoaded", async () => {
  await loadLatestConversation();
});

document.getElementById("newChatBtn").onclick = async () => {
  await createConversation();
  resetChatBox();
  await loadConversations();
};

document.getElementById("refreshRecordsBtn").onclick = loadConversations;

document.getElementById("clearHistoryBtn").onclick = async () => {
  if (!confirm("确定清空当前对话显示？")) return;
  currentConversationId = null;
  resetChatBox();
  await loadConversations();
};

// ===== 定位 =====
async function getCurrentCity() {
  if (!navigator.geolocation) return null;
  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const { latitude, longitude } = pos.coords;
          const rev = await fetch(
            `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${latitude}&longitude=${longitude}&localityLanguage=zh`
          );
          const data = await rev.json();
          const city = data.city || data.locality || data.principalSubdivision || "";
          resolve(city || null);
        } catch {
          resolve(null);
        }
      },
      () => resolve(null),
      { timeout: 5000 }
    );
  });
}

// ===== 图片入口 =====
document.getElementById("imageEntryBtn").onclick = () => {
  imageActionModal.classList.remove("hidden");
};
document.getElementById("closeActionModalBtn").onclick = () => {
  imageActionModal.classList.add("hidden");
};
document.getElementById("chooseUploadBtn").onclick = () => {
  imageActionModal.classList.add("hidden");
  imageInput.click();
};
document.getElementById("chooseCameraBtn").onclick = async () => {
  imageActionModal.classList.add("hidden");
  await openCamera();
};

imageInput.addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  pendingImage = file;
  imagePreview.src = URL.createObjectURL(file);
  previewName.textContent = file.name;
  previewBar.classList.remove("hidden");
});
document.getElementById("clearPreviewBtn").onclick = clearPreview;

// ===== 摄像头 =====
async function openCamera() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    alert("当前浏览器不支持摄像头，请改用上传图片");
    return;
  }
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" },
      audio: false,
    });
    cameraVideo.srcObject = cameraStream;
    cameraModal.classList.remove("hidden");
    setStatus("摄像头已打开，点击拍照");
  } catch (err) {
    alert("无法打开摄像头: " + (err.message || err.name));
  }
}

function closeCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach((t) => t.stop());
    cameraStream = null;
  }
  cameraVideo.srcObject = null;
  cameraModal.classList.add("hidden");
  setStatus("");
}
document.getElementById("closeCameraBtn").onclick = closeCamera;

document.getElementById("captureBtn").onclick = () => {
  if (!cameraVideo.videoWidth) return;
  const canvas = document.createElement("canvas");
  canvas.width = cameraVideo.videoWidth;
  canvas.height = cameraVideo.videoHeight;
  canvas.getContext("2d").drawImage(cameraVideo, 0, 0, canvas.width, canvas.height);

  canvas.toBlob((blob) => {
    if (!blob) return;
    const file = new File([blob], `camera_${Date.now()}.jpg`, { type: "image/jpeg" });
    pendingImage = file;
    imagePreview.src = URL.createObjectURL(blob);
    previewName.textContent = file.name;
    previewBar.classList.remove("hidden");
    closeCamera();
  }, "image/jpeg", 0.9);
};

// ===== 语音 =====
async function recognizeWithBrowser() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return null;
  return new Promise((resolve) => {
    const rec = new SpeechRecognition();
    rec.lang = "zh-CN";
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (e) => resolve(e.results[0][0].transcript);
    rec.onerror = () => resolve(null);
    rec.onend = () => resolve(null);
    try {
      rec.start();
      setStatus("浏览器语音识别中...");
    } catch {
      resolve(null);
    }
  });
}

async function recordAndSendToASR() {
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    alert("当前浏览器不支持录音，请换 Chrome/Edge");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(stream);
    chunks = [];
    isRecording = true;

    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunks.push(e.data);
    };

    mediaRecorder.onstop = async () => {
      isRecording = false;
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(chunks, { type: "audio/webm" });
      const form = new FormData();
      form.append("file", blob, "record.webm");
      setStatus("本地 ASR 识别中，请稍候...");
      try {
        const res = await fetch(`${API_BASE}/asr`, { method: "POST", body: form });
        if (!res.ok) throw new Error(friendlyError(res.status));
        const data = await res.json();
        chatInput.value = data.text || "";
        setStatus("本地 ASR 识别完成");
      } catch (err) {
        setStatus(err.message || "语音识别失败，请稍后重试");
      }
    };

    mediaRecorder.start();
    setStatus("正在录音（再点一次结束）...");
  } catch (err) {
    isRecording = false;
    setStatus("麦克风不可用，请检查权限");
  }
}

document.getElementById("voiceBtn").onclick = async () => {
  if (isGenerating) {
    setStatus("正在生成回答，请稍后再使用语音");
    return;
  }
  if (isRecording && mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
    return;
  }
  const browserText = await recognizeWithBrowser();
  if (browserText) {
    chatInput.value = browserText;
    setStatus("浏览器识别完成");
    return;
  }
  setStatus("浏览器识别不可用，切换本地 ASR 录音...");
  await recordAndSendToASR();
};

// ===== 发送 =====
document.getElementById("chatBtn").onclick = async () => {
  if (isGenerating) {
    setStatus("正在生成回答，请稍候...");
    return;
  }
  let text = chatInput.value.trim();
  await ensureConversation();

  if (pendingImage) {
    const file = pendingImage;
    const previewUrl = URL.createObjectURL(file);

    addImageMsg(previewUrl, file.name);
    await saveMessage("user", "[图片]", previewUrl);

    if (text) {
      addMsg("user", text);
      await saveMessage("user", text);
    }
    await loadConversations();

    clearPreview();
    chatInput.value = "";

    const form = new FormData();
    form.append("file", file);
    setStatus("识别叶片中...");
    isGenerating = true;

    try {
      const res = await fetch(`${API_BASE}/diagnose/image`, { method: "POST", body: form });
      if (!res.ok) throw new Error(friendlyError(res.status));
      const data = await res.json();

      if (text) {
        isGenerating = false;
        const followUp =
          `我上传了叶片照片，识别为${data.disease}，症状：${data.symptoms}，方案：${data.treatment}。` +
          `请结合我的问题回答：${text}`;
        await sendChatStream(followUp);
      } else {
        const bubble = addMsg("assistant", "");
        const diagnosisText =
          `识别结果：${data.disease}\n` +
          `症状：${data.symptoms}\n` +
          `方案：${data.treatment}`;

        bubble.dataset.raw = "";
        typeQueue = Array.from(diagnosisText);
        typing = false;
        startTyping(bubble);
        lastAnswer = diagnosisText;
        await saveMessage("assistant", diagnosisText);
        isGenerating = false;
      }
    } catch (err) {
      const errText = err.message || "识图失败，请稍后重试";
      addMsg("assistant", errText);
      await saveMessage("assistant", errText);
      isGenerating = false;
    } finally {
      setStatus("");
      await loadConversations();
    }
    return;
  }

  if (!text) return;

  if (/天气/.test(text) && !/北京|上海|广州|深圳|武汉|成都|杭州|南京|郑州|长沙|重庆|西安/.test(text)) {
    setStatus("正在获取当前位置...");
    const city = await getCurrentCity();
    setStatus("");
    if (city) {
      text = `${city}${text}`;
      chatInput.value = text;
    }
  }

  addMsg("user", text);
  await saveMessage("user", text);
  await loadConversations();
  chatInput.value = "";
  await sendChatStream(text);
};

async function sendChatStream(content) {
  if (isGenerating) return;
  await ensureConversation();
  isGenerating = true;
  setStatus("思考中...");
  const bubble = addMsg("assistant", "");
  bubble.dataset.raw = "";
  let fullText = "";

  typeQueue = [];
  typing = false;

  try {
    const res = await fetch(`${API_BASE}/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: [{ role: "user", content }] }),
    });
    if (!res.ok) throw new Error(friendlyError(res.status));

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      const chunk = decoder.decode(value, { stream: true });
      if (!chunk) continue;

      fullText += chunk;
      for (const ch of chunk) typeQueue.push(ch);
      if (!typing) startTyping(bubble);
    }

    while (typeQueue.length || typing) {
      await new Promise((r) => setTimeout(r, 20));
    }

    renderAssistant(bubble, fullText);
    lastAnswer = fullText;
    await saveMessage("assistant", fullText);
  } catch (err) {
    const errText = err.message || "当前服务繁忙，请稍后重试";
    bubble.textContent = errText;
    await saveMessage("assistant", errText);
  } finally {
    isGenerating = false;
    setStatus("");
    await loadConversations();
  }
}

document.getElementById("speakBtn").onclick = () => {
  if (!lastAnswer) return alert("还没有可朗读的回答");
  speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(lastAnswer);
  utter.lang = "zh-CN";
  speechSynthesis.speak(utter);
};
document.getElementById("stopSpeakBtn").onclick = () => speechSynthesis.cancel();

chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    document.getElementById("chatBtn").click();
  }
});