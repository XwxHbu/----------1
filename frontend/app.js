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
const importModal = document.getElementById("importModal");
const importText = document.getElementById("importText");
const importFile = document.getElementById("importFile");
const selectionBar = document.getElementById("selectionBar");
const selectionCount = document.getElementById("selectionCount");
const modeToggleBtn = document.getElementById("modeToggleBtn");
const voiceStatus = document.getElementById("voiceStatus");
const voiceHint = document.getElementById("voiceHint");
const voiceHintText = document.getElementById("voiceHintText");
const textModeArea = document.getElementById("textModeArea");
const voiceModeArea = document.getElementById("voiceModeArea");
const voiceRecordArea = document.getElementById("voiceRecordArea");
const voiceAreaText = document.getElementById("voiceAreaText");
const voiceAreaSub = document.getElementById("voiceAreaSub");
const chatBtn = document.getElementById("chatBtn");

let lastAnswer = "";
let pendingImage = null;
let cameraStream = null;
let isGenerating = false;
let inputMode = "text";
let voiceState = "idle";
let mediaRecorder = null;
let mediaStream = null;
let chunks = [];
let currentConversationId = null;
let currentConversationTitle = "会话";
let selectionMode = null;

let typeQueue = [];
let typing = false;

/* 文字模式：长按输入框语音转文字（不自动发送） */
let holdTimer = null;
let holdActive = false;
let holdCancelled = false;
let holdStartY = 0;
let holdRecognition = null;
let holdTranscript = "";
const LONG_PRESS_MS = 350;
const CANCEL_MOVE_PX = 60;

/* 语音模式：按住录音，松手发送，上滑取消 */
let recPressed = false;
let recCancelled = false;
let recStartY = 0;

function stripBrackets(title) {
  return String(title || "会话").replace(/[\(（][^\)）]*[\)）]/g, "").trim() || "会话";
}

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

function addMsgRow(role, innerEl, msgId = null) {
  const row = document.createElement("div");
  row.className = `msg-row ${role}`;

  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.className = "msg-check";
  checkbox.checked = true;
  if (msgId !== null && msgId !== undefined) checkbox.dataset.msgId = msgId;
  checkbox.dataset.role = role;
  checkbox.dataset.content = innerEl.dataset.raw || innerEl.textContent || "";
  checkbox.onclick = (e) => {
    e.stopPropagation();
    updateSelectionCount();
  };

  row.onclick = () => {
    if (!chatBox.classList.contains("selecting")) return;
    checkbox.checked = !checkbox.checked;
    updateSelectionCount();
  };

  if (role === "user") {
    row.appendChild(innerEl);
    row.appendChild(checkbox);
  } else {
    row.appendChild(checkbox);
    row.appendChild(innerEl);
  }
  chatBox.appendChild(row);
  chatBox.scrollTop = chatBox.scrollHeight;
  return { row, checkbox, innerEl };
}

function addMsg(role, text, msgId = null) {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  if (role === "assistant") {
    div.dataset.raw = text;
    renderAssistant(div, text);
  } else {
    div.textContent = text;
  }
  return addMsgRow(role, div, msgId);
}

function addImageMsg(url, name, msgId = null) {
  const div = document.createElement("div");
  div.className = "msg image";
  const img = document.createElement("img");
  img.src = url;
  img.alt = name || "图片";
  div.appendChild(img);
  return addMsgRow("user", div, msgId);
}

function addAudioMsg(audioUrl, initialText = "识别中...") {
  const div = document.createElement("div");
  div.className = "msg audio";

  const audio = document.createElement("audio");
  audio.controls = true;
  audio.src = audioUrl;

  const asr = document.createElement("div");
  asr.className = "asr-text pending";
  asr.textContent = initialText;

  div.appendChild(audio);
  div.appendChild(asr);

  const wrap = addMsgRow("user", div, null);
  return { wrap, asrEl: asr, audioEl: audio };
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


function fileToDataURL(file) {
  return new Promise((resolve) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => resolve("");
    reader.readAsDataURL(file);
  });
}

function escapeHtml(s) {
  return String(s || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function resetChatBox() {
  chatBox.innerHTML = "";
  const div = document.createElement("div");
  div.className = "msg assistant";
  div.textContent = "你好，我是助农问诊顾问。可以拍照或上传叶片图片，也可以直接说话或输入问题。";
  const row = document.createElement("div");
  row.className = "msg-row assistant";
  row.appendChild(div);
  chatBox.appendChild(row);
  exitSelectionMode();
}

/* ===== 选择模式 ===== */
function enterSelectionMode(mode) {
  selectionMode = mode;
  chatBox.classList.add("selecting");
  selectionBar.classList.remove("hidden");
  document.getElementById("exportSelectedBtn").style.display = mode === "export" ? "" : "none";
  document.getElementById("shareSelectedBtn").style.display = mode === "share" ? "" : "none";
  chatBox.querySelectorAll(".msg-check").forEach((c) => (c.checked = true));
  updateSelectionCount();
}

function exitSelectionMode() {
  selectionMode = null;
  chatBox.classList.remove("selecting");
  selectionBar.classList.add("hidden");
}

function updateSelectionCount() {
  const total = chatBox.querySelectorAll(".msg-check").length;
  const checked = chatBox.querySelectorAll(".msg-check:checked").length;
  selectionCount.textContent = `已选 ${checked}/${total} 条`;
}

document.getElementById("selectAllBtn").onclick = () => {
  chatBox.querySelectorAll(".msg-check").forEach((c) => (c.checked = true));
  updateSelectionCount();
};

document.getElementById("selectNoneBtn").onclick = () => {
  chatBox.querySelectorAll(".msg-check").forEach((c) => (c.checked = false));
  updateSelectionCount();
};

document.getElementById("cancelSelectionBtn").onclick = exitSelectionMode;

function getSelectedMessageObjects() {
  return Array.from(chatBox.querySelectorAll(".msg-check:checked"))
    .map((c) => ({
      role: c.dataset.role === "assistant" ? "assistant" : "user",
      content: c.dataset.content || "",
      id: c.dataset.msgId || "",
    }))
    .filter((m) => m.content);
}

document.getElementById("exportSelectedBtn").onclick = () => {
  if (!getSelectedMessageObjects().length) return alert("请至少选择一条消息");
  exportModal.classList.remove("hidden");
};
document.getElementById("shareSelectedBtn").onclick = () => {
  if (!getSelectedMessageObjects().length) return alert("请至少选择一条消息");
  shareModal.classList.remove("hidden");
};

/* ===== 会话 ===== */
async function createConversation(title = "新对话") {
  try {
    const res = await fetch(`${API_BASE}/conversations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    });
    if (!res.ok) return null;
    const conv = await res.json();
    currentConversationId = conv.id;
    currentConversationTitle = conv.title || title;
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
        menu.querySelector('[data-action="export"]').onclick = async (ev) => {
          ev.stopPropagation();
          menu.remove();
          await selectConversation(c.id);
          enterSelectionMode("export");
        };
        menu.querySelector('[data-action="share"]').onclick = async (ev) => {
          ev.stopPropagation();
          menu.remove();
          await selectConversation(c.id);
          enterSelectionMode("share");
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
      currentConversationTitle = "会话";
      resetChatBox();
    }
    await loadConversations();
  } catch (e) {
    alert(e.message || "删除失败");
  }
}

/* ===== 导出 ===== */
document.getElementById("cancelExportBtn").onclick = () => {
  exportModal.classList.add("hidden");
};
document.getElementById("confirmExportBtn").onclick = async () => {
  const fmt = document.querySelector('input[name="exportFmt"]:checked').value;
  const msgs = getSelectedMessageObjects();
  if (!msgs.length) return alert("请至少选择一条消息");

  try {
    let content, mime, ext;
    const title = currentConversationTitle || "会话";
    if (fmt === "json") {
      const payload = {
        title,
        messages: msgs.map((m) => ({ role: m.role, content: m.content })),
      };
      content = JSON.stringify(payload, null, 2);
      mime = "application/json;charset=utf-8";
      ext = "json";
    } else if (fmt === "txt") {
      content = msgs
        .map((m) => `${m.role === "user" ? "用户" : "助手"}：${m.content}`)
        .join("\n\n");
      mime = "text/plain;charset=utf-8";
      ext = "txt";
    } else {
      content = msgs
        .map((m) => `**${m.role === "user" ? "用户" : "助手"}**：${m.content}`)
        .join("\n\n");
      mime = "text/markdown;charset=utf-8";
      ext = "md";
    }
    const fileNameBase = stripBrackets(title).replace(/[\\/:*?"<>|]/g, "_");
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${fileNameBase}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
    exportModal.classList.add("hidden");
    exitSelectionMode();
  } catch (e) {
    alert(e.message || "导出失败");
  }
};

/* ===== 分享 ===== */
document.getElementById("cancelShareBtn").onclick = () => {
  shareModal.classList.add("hidden");
};

function buildGenericText() {
  const msgs = getSelectedMessageObjects();
  return msgs
    .map((m) => `${m.role === "user" ? "用户" : "助手"}：${m.content}`)
    .join("\n\n");
}

document.getElementById("shareCopyGenericBtn").onclick = async () => {
  const text = buildGenericText();
  if (!text) return alert("请至少选择一条消息");
  try {
    await navigator.clipboard.writeText(text);
    alert("已复制为通用对话文本，可粘贴给其他大模型");
    shareModal.classList.add("hidden");
    exitSelectionMode();
  } catch (e) {
    alert("复制失败，请手动复制");
  }
};

document.getElementById("shareGenerateLinkBtn").onclick = async () => {
  const msgs = getSelectedMessageObjects();
  if (!msgs.length) return alert("请至少选择一条消息");

  const payload = {
    title: currentConversationTitle || "分享对话",
    messages: msgs.map((m) => ({ role: m.role, content: m.content })),
  };
  const json = JSON.stringify(payload);
  const encoded = btoa(unescape(encodeURIComponent(json)));
  const link = `${location.origin}/?import=${encoded}`;

  try {
    await navigator.clipboard.writeText(link);
    alert("已生成并复制本地分享链接，对方打开后可临时查看（不写入历史）");
    shareModal.classList.add("hidden");
    exitSelectionMode();
  } catch (e) {
    alert("生成链接失败，请重试");
  }
};

/* ===== 导入 ===== */
document.getElementById("importBtn").onclick = () => {
  importText.value = "";
  if (importFile) importFile.value = "";
  importModal.classList.remove("hidden");
};
document.getElementById("cancelImportBtn").onclick = () => {
  importModal.classList.add("hidden");
};

if (importFile) {
  importFile.onchange = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      importText.value = String(reader.result || "");
    };
    reader.readAsText(file, "utf-8");
  };
}

function parseImportText(text) {
  const trimmed = (text || "").trim();
  if (!trimmed) return null;

  try {
    const obj = JSON.parse(trimmed);
    if (obj && Array.isArray(obj.messages)) {
      return {
        title: obj.title || "导入对话",
        messages: obj.messages.map((m) => ({
          role: m.role === "assistant" ? "assistant" : "user",
          content: String(m.content || ""),
        })),
      };
    }
    if (Array.isArray(obj)) {
      return {
        title: "导入对话",
        messages: obj.map((m) => ({
          role: m.role === "assistant" ? "assistant" : "user",
          content: String(m.content || ""),
        })),
      };
    }
  } catch (e) {}

  const lines = trimmed.split(/\r?\n/);
  const messages = [];
  let currentRole = null;
  let buffer = [];

  const flush = () => {
    if (currentRole && buffer.length) {
      messages.push({ role: currentRole, content: buffer.join("\n").trim() });
      buffer = [];
    }
  };

  for (const line of lines) {
    const m = line.match(/^\s*(用户|我|User|user|Human|human|你)\s*[:：]\s*(.*)$/);
    const a = line.match(/^\s*(助手|AI|ai|Assistant|assistant|Bot|bot|模型)\s*[:：]\s*(.*)$/);
    if (m) {
      flush();
      currentRole = "user";
      buffer.push(m[2] || "");
    } else if (a) {
      flush();
      currentRole = "assistant";
      buffer.push(a[2] || "");
    } else {
      if (currentRole) buffer.push(line);
    }
  }
  flush();

  if (!messages.length) return null;
  return { title: "导入对话", messages };
}

document.getElementById("confirmImportBtn").onclick = async () => {
  const parsed = parseImportText(importText.value);
  if (!parsed || !parsed.messages.length) {
    return alert("无法解析导入内容，请选择 JSON 文件或粘贴“用户：/助手：”格式文本");
  }
  try {
    const res = await fetch(`${API_BASE}/conversations/import`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed),
    });
    if (!res.ok) throw new Error("导入失败");
    const data = await res.json();
    importModal.classList.add("hidden");
    await loadConversations();
    if (data.conversation_id) {
      await selectConversation(data.conversation_id);
    }
  } catch (e) {
    alert(e.message || "导入失败");
  }
};

async function autoImportFromUrl() {
  const params = new URLSearchParams(location.search);
  const encoded = params.get("import");
  if (!encoded) return;
  try {
    const json = decodeURIComponent(escape(atob(encoded)));
    const obj = JSON.parse(json);
    const messages = Array.isArray(obj.messages) ? obj.messages : [];
    if (!messages.length) return;

    currentConversationId = null;
    currentConversationTitle = obj.title || "分享对话";
    resetChatBox();
    chatBox.innerHTML = `<div class="msg assistant">来自分享链接的对话（仅临时展示，不写入历史）</div>`;
    for (const m of messages) {
      addMsg(m.role === "assistant" ? "assistant" : "user", String(m.content || ""));
    }
  } catch (e) {
    console.warn("auto import failed", e);
  } finally {
    history.replaceState(null, "", location.pathname);
  }
}

async function selectConversation(convId) {
  currentConversationId = convId;
  exitSelectionMode();
  try {
    const res = await fetch(`${API_BASE}/messages?conversation_id=${convId}&limit=200`);
    if (!res.ok) return;
    const list = await res.json();
    resetChatBox();
    for (const m of list) {
      if (m.image_url && m.image_url.startsWith("data:")) {
        addImageMsg(m.image_url, "历史图片", m.id);
        if (m.content && m.content !== "[图片]") {
          addMsg(m.role === "user" ? "user" : "assistant", m.content, m.id);
        }
        continue;
      }
      if (m.image_url && m.image_url.startsWith("blob:")) {
        // 旧记录 blob 已失效，跳过图片与 [图片] 占位，仅保留有效文字
        if (m.content && m.content !== "[图片]") {
          addMsg(m.role === "user" ? "user" : "assistant", m.content, m.id);
        }
        continue;
      }
      if (m.content && m.content !== "[图片]") {
        addMsg(m.role === "user" ? "user" : "assistant", m.content, m.id);
      }
    }
    const convs = await fetch(`${API_BASE}/conversations`).then((r) => r.json());
    const cur = Array.isArray(convs) ? convs.find((c) => c.id === convId) : null;
    currentConversationTitle = cur?.title || "会话";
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
    const res = await fetch(`${API_BASE}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        conversation_id: currentConversationId,
        role,
        content,
        image_url: imageUrl,
      }),
    });
    if (res.ok) {
      const saved = await res.json();
      return saved.id;
    }
  } catch (e) {
    console.warn("save message failed", e);
  }
  return null;
}

window.addEventListener("DOMContentLoaded", async () => {
  await autoImportFromUrl();
  if (!currentConversationId) await loadLatestConversation();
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
  currentConversationTitle = "会话";
  resetChatBox();
  await loadConversations();
};

/* ===== 定位 ===== */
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

/* ===== 图片入口 ===== */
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

/* ===== 摄像头 ===== */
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

/* ===== 文字/语音模式切换 ===== */
function setInputMode(mode) {
  inputMode = mode;
  if (mode === "voice") {
    modeToggleBtn.textContent = "⌨️";
    modeToggleBtn.title = "切换为文字输入";
    textModeArea.classList.add("hidden");
    voiceModeArea.classList.remove("hidden");
    chatBtn.classList.add("hidden");
  } else {
    modeToggleBtn.textContent = "🎤";
    modeToggleBtn.title = "切换为语音输入";
    textModeArea.classList.remove("hidden");
    voiceModeArea.classList.add("hidden");
    chatBtn.classList.remove("hidden");
  }
}

modeToggleBtn.onclick = () => {
  setInputMode(inputMode === "text" ? "voice" : "text");
};

/* ===== 文字模式：输入框长按语音转文字（不自动发送） ===== */
function showVoiceHint(text) {
  if (!voiceHint || !voiceHintText) return;
  voiceHintText.textContent = text;
  voiceHint.classList.remove("hidden");
}
function hideVoiceHint() {
  if (!voiceHint) return;
  voiceHint.classList.add("hidden");
}

async function beginHoldRecognition() {
  holdActive = true;
  holdCancelled = false;
  holdTranscript = "";
  showVoiceHint("正在聆听…松手填入文字，上滑取消");

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    showVoiceHint("当前浏览器暂不支持语音识别");
    holdActive = false;
    setTimeout(hideVoiceHint, 1000);
    return;
  }
  holdRecognition = new SpeechRecognition();
  holdRecognition.lang = "zh-CN";
  holdRecognition.interimResults = true;
  holdRecognition.maxAlternatives = 1;

  holdRecognition.onresult = (e) => {
    if (holdCancelled) return;
    let transcript = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      transcript += e.results[i][0].transcript;
    }
    const t = transcript.trim();
    if (t) {
      holdTranscript = t;
      chatInput.value = t;
      showVoiceHint(`识别中：${t}（松手保留文字）`);
    }
  };

  holdRecognition.onerror = () => {
    holdActive = false;
    hideVoiceHint();
  };

  holdRecognition.onend = () => {
    holdActive = false;
    hideVoiceHint();
    // 若用户已松手（不是长按中），确保提示消失、文字保留
    if (!holdCancelled && holdTranscript) {
      chatInput.value = holdTranscript;
    }
  };

  try {
    holdRecognition.start();
  } catch (e) {
    holdActive = false;
    hideVoiceHint();
  }
}

function endHoldRecognition() {
  if (holdTimer) {
    clearTimeout(holdTimer);
    holdTimer = null;
  }

  hideVoiceHint();

  if (holdRecognition) {
    try { holdRecognition.stop(); } catch (e) {}
    holdRecognition = null;
  }
  holdActive = false;
}

(function bindHoldOnInput() {
  if (!chatInput) return;

  chatInput.addEventListener("pointerdown", (e) => {
    if (inputMode !== "text") return;
    if (isGenerating) {
      setStatus("正在生成回答，请稍后");
      return;
    }
    holdCancelled = false;
    holdTranscript = "";
    holdStartY = e.clientY;
    try { chatInput.setPointerCapture(e.pointerId); } catch (err) {}

    holdTimer = setTimeout(() => {
      holdTimer = null;
      beginHoldRecognition();
    }, LONG_PRESS_MS);
  });

  chatInput.addEventListener("pointermove", (e) => {
    if (!holdActive) return;
    const dy = e.clientY - holdStartY;
    if (dy < -CANCEL_MOVE_PX) {
      if (!holdCancelled) {
        holdCancelled = true;
        showVoiceHint("松手取消语音输入");
        if (holdRecognition) {
          try { holdRecognition.abort(); } catch (err) {}
        }
      }
    } else if (holdCancelled && dy > -CANCEL_MOVE_PX / 2) {
      holdCancelled = false;
      showVoiceHint("继续按住说话…");
    }
  });

  const finish = () => {
    if (holdTimer) {
      clearTimeout(holdTimer);
      holdTimer = null;
      hideVoiceHint();
      chatInput.focus();
      return;
    }

    if (holdCancelled) {
      holdActive = false;
      if (holdRecognition) {
        try { holdRecognition.abort(); } catch (e) {}
        holdRecognition = null;
      }
      chatInput.value = "";
      hideVoiceHint();
      return;
    }

    endHoldRecognition();
    // 关键：松手后立即隐藏提示，并把已识别文字保留在输入框
    hideVoiceHint();
    if (holdTranscript) chatInput.value = holdTranscript;
  };

  chatInput.addEventListener("pointerup", finish);
  chatInput.addEventListener("pointercancel", () => {
    holdCancelled = true;
    finish();
  });
})();

/* ===== 语音模式：按住录音，松手自动发送，上滑取消 ===== */
function audioBufferToWav(buffer, sampleRate = 16000) {
  const numChannels = 1;
  const length = Math.floor(buffer.duration * sampleRate);
  const src = buffer.getChannelData(0);

  const pcm = new Float32Array(length);
  const ratio = buffer.sampleRate / sampleRate;
  for (let i = 0; i < length; i++) {
    pcm[i] = src[Math.floor(i * ratio)] || 0;
  }

  const wavBuffer = new ArrayBuffer(44 + pcm.length * 2);
  const view = new DataView(wavBuffer);

  function writeString(offset, str) {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  }

  writeString(0, "RIFF");
  view.setUint32(4, 36 + pcm.length * 2, true);
  writeString(8, "WAVE");
  writeString(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * numChannels * 2, true);
  view.setUint16(32, numChannels * 2, true);
  view.setUint16(34, 16, true);
  writeString(36, "data");
  view.setUint32(40, pcm.length * 2, true);

  let offset = 44;
  for (let i = 0; i < pcm.length; i++, offset += 2) {
    const s = Math.max(-1, Math.min(1, pcm[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }

  return new Blob([view], { type: "audio/wav" });
}

async function startVoiceRecord() {
  if (voiceState === "recording") return;
  if (isGenerating) {
    voiceStatus.textContent = "正在生成回答，请稍候...";
    return;
  }
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    alert("当前浏览器不支持录音，请换 Chrome/Edge");
    return;
  }
  try {
    mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder = new MediaRecorder(mediaStream);
    chunks = [];

    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunks.push(e.data);
    };

    mediaRecorder.onstop = async () => {
      if (mediaStream) {
        mediaStream.getTracks().forEach((t) => t.stop());
        mediaStream = null;
      }
      mediaRecorder = null;

      const webmBlob = new Blob(chunks, { type: "audio/webm" });
      chunks = [];

      if (recCancelled) {
        voiceState = "idle";
        voiceStatus.textContent = "";
        voiceAreaText.textContent = "按住说话，松手自动发送";
        voiceAreaSub.textContent = "上滑取消";
        return;
      }

      if (!webmBlob.size) {
        voiceState = "idle";
        voiceStatus.textContent = "未录到声音";
        voiceAreaText.textContent = "按住说话，松手自动发送";
        voiceAreaSub.textContent = "上滑取消";
        return;
      }

      let wavBlob;
      try {
        const arrayBuffer = await webmBlob.arrayBuffer();
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const audioBuffer = await audioCtx.decodeAudioData(arrayBuffer);
        wavBlob = audioBufferToWav(audioBuffer, 16000);
        audioCtx.close();
      } catch (e) {
        console.warn("decode to wav failed", e);
        voiceState = "idle";
        voiceStatus.textContent = "录音格式转换失败";
        voiceAreaText.textContent = "按住说话，松手自动发送";
        voiceAreaSub.textContent = "上滑取消";
        return;
      }

      const audioUrl = URL.createObjectURL(wavBlob);
      const { asrEl } = addAudioMsg(audioUrl, "识别中...");

      voiceState = "uploading";
      voiceStatus.textContent = "识别中...";
      voiceAreaText.textContent = "识别中...";
      voiceAreaSub.textContent = "请稍候";

      const form = new FormData();
      form.append("file", wavBlob, "record.wav");

      try {
        const res = await fetch(`${API_BASE}/asr`, { method: "POST", body: form });
        if (!res.ok) {
          let detail = friendlyError(res.status);
          try {
            const errData = await res.json();
            detail = errData.detail || detail;
          } catch (e) {}
          throw new Error(detail);
        }
        const data = await res.json();
        const text = (data.text || "").trim();

        asrEl.classList.remove("pending");
        asrEl.textContent = text ? `识别文字：${text}` : "未识别到内容";
        voiceStatus.textContent = "";
        voiceAreaText.textContent = "按住说话，松手自动发送";
        voiceAreaSub.textContent = "上滑取消";

        voiceState = "idle";

        if (text) {
          await saveMessage("user", text);
          await handleSendText(text, true);
        }
      } catch (err) {
        asrEl.classList.remove("pending");
        asrEl.textContent = `识别失败：${err.message || "请稍后重试"}`;
        voiceState = "idle";
        voiceStatus.textContent = "";
        voiceAreaText.textContent = "按住说话，松手自动发送";
        voiceAreaSub.textContent = "上滑取消";
      }
    };

    mediaRecorder.start();
    voiceState = "recording";
    recCancelled = false;
    voiceAreaText.textContent = "正在录音... 松手发送";
    voiceAreaSub.textContent = "上滑取消";
    voiceStatus.textContent = "";
  } catch (err) {
    voiceState = "idle";
    voiceStatus.textContent = "麦克风不可用";
    voiceAreaText.textContent = "按住说话，松手自动发送";
    voiceAreaSub.textContent = "上滑取消";
  }
}

function stopVoiceRecord() {
  if (mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
  }
}

if (voiceRecordArea) {
  voiceRecordArea.addEventListener("pointerdown", (e) => {
    if (voiceState === "uploading") {
      voiceStatus.textContent = "识别中，请稍候...";
      return;
    }
    recPressed = true;
    recCancelled = false;
    recStartY = e.clientY;
    voiceRecordArea.classList.add("pressing");
    try { voiceRecordArea.setPointerCapture(e.pointerId); } catch (err) {}
    startVoiceRecord();
  });

  voiceRecordArea.addEventListener("pointermove", (e) => {
    if (!recPressed || voiceState !== "recording") return;
    const dy = e.clientY - recStartY;
    if (dy < -CANCEL_MOVE_PX) {
      if (!recCancelled) {
        recCancelled = true;
        voiceAreaText.textContent = "松开取消";
        voiceAreaSub.textContent = "不发送";
      }
    } else if (recCancelled && dy > -CANCEL_MOVE_PX / 2) {
      recCancelled = false;
      voiceAreaText.textContent = "正在录音... 松手发送";
      voiceAreaSub.textContent = "上滑取消";
    }
  });

  const finishRecord = () => {
    if (!recPressed) return;
    recPressed = false;
    voiceRecordArea.classList.remove("pressing");
    stopVoiceRecord();
  };

  voiceRecordArea.addEventListener("pointerup", finishRecord);
  voiceRecordArea.addEventListener("pointercancel", () => {
    recCancelled = true;
    finishRecord();
  });
}

/* ===== 发送核心 ===== */
async function handleSendText(rawText, skipUserBubble = false) {
  if (isGenerating) return;
  let text = (rawText || "").trim();
  if (!text) return;

  await ensureConversation();
  exitSelectionMode();

  if (/天气/.test(text) && !/北京|上海|广州|深圳|武汉|成都|杭州|南京|郑州|长沙|重庆|西安/.test(text)) {
    setStatus("正在获取当前位置...");
    const city = await getCurrentCity();
    setStatus("");
    if (city) text = `${city}${text}`;
  }

  if (!skipUserBubble) {
    const uid = await saveMessage("user", text);
    addMsg("user", text, uid);
    await loadConversations();
  }

  chatInput.value = "";
  await sendChatStream(text);
}

chatBtn.onclick = async () => {
  if (isGenerating) {
    setStatus("正在生成回答，请稍候...");
    return;
  }
  let text = chatInput.value.trim();
  await ensureConversation();
  exitSelectionMode();

  if (pendingImage) {
    const file = pendingImage;
    const dataUrl = await fileToDataURL(file);

    const msgId = await saveMessage("user", "", dataUrl);
    addImageMsg(dataUrl, file.name, msgId);

    if (text) {
      const textId = await saveMessage("user", text);
      addMsg("user", text, textId);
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
        const diagnosisText =
          (data.disease || data.symptoms || data.treatment)
            ? `识别结果：${data.disease || "未识别"}\n` +
              `症状：${data.symptoms || "未识别"}\n` +
              `方案：${data.treatment || "未识别"}`
            : (data.description || "未识别到内容");

        const bubbleWrap = addMsg("assistant", "", null);
        const bubble = bubbleWrap.innerEl;
        bubble.dataset.raw = "";
        typeQueue = Array.from(diagnosisText);
        typing = false;
        startTyping(bubble);
        lastAnswer = diagnosisText;
        const aid = await saveMessage("assistant", diagnosisText);
        bubbleWrap.checkbox.dataset.msgId = aid || "";
        isGenerating = false;
      }
    } catch (err) {
      const errText = err.message || "识图失败，请稍后重试";
      const aid = await saveMessage("assistant", errText);
      addMsg("assistant", errText, aid);
      isGenerating = false;
    } finally {
      setStatus("");
      await loadConversations();
    }
    return;
  }

  if (!text) return;
  await handleSendText(text);
};

async function sendChatStream(content) {
  if (isGenerating) return;
  await ensureConversation();
  isGenerating = true;
  setStatus("思考中...");
  const bubbleWrap = addMsg("assistant", "", null);
  const bubble = bubbleWrap.innerEl;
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
    const aid = await saveMessage("assistant", fullText);
    bubbleWrap.checkbox.dataset.msgId = aid || "";
  } catch (err) {
    const errText = err.message || "当前服务繁忙，请稍后重试";
    bubble.textContent = errText;
    const aid = await saveMessage("assistant", errText);
    bubbleWrap.checkbox.dataset.msgId = aid || "";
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
    chatBtn.click();
  }
});