// 前端逻辑：上传、录音、TTS 播放
const API_BASE = "http://127.0.0.1:8001";

// 1. 视觉识别
document.getElementById("uploadBtn").onclick = async () => {
  const file = document.getElementById("imageInput").files[0];
  if (!file) return alert("请选择图片");
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/diagnose/image`, { method: "POST", body: form });
  const data = await res.json();
  document.getElementById("visionResult").textContent = JSON.stringify(data, null, 2);
  document.getElementById("chatInput").value =
    `我上传了一张叶片照片，识别结果是：${data.disease}，症状：${data.symptoms}。请给出护理建议。`;
};

// 2. 上传音频识别
document.getElementById("uploadAudioBtn").onclick = async () => {
  const file = document.getElementById("audioInput").files[0];
  if (!file) return alert("请选择音频");
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/asr`, { method: "POST", body: form });
  const data = await res.json();
  document.getElementById("asrResult").textContent = JSON.stringify(data, null, 2);
  document.getElementById("chatInput").value = data.text || "";
};

// 2b. 浏览器 Web Speech API 录音
let recognition = null;
document.getElementById("recordBtn").onclick = () => {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) return alert("当前浏览器不支持 Web Speech API，请用上传音频方式");
  if (!recognition) {
    recognition = new SpeechRecognition();
    recognition.lang = "zh-CN";
    recognition.interimResults = false;
    recognition.onresult = (e) => {
      const text = e.results[0][0].transcript;
      document.getElementById("asrResult").textContent = text;
      document.getElementById("chatInput").value = text;
    };
    recognition.onerror = (e) => {
      document.getElementById("recordStatus").textContent = "识别失败: " + e.error;
    };
  }
  recognition.start();
  document.getElementById("recordStatus").textContent = "正在录音...";
};

// 3. 智能体对话
let lastAnswer = "";
document.getElementById("chatBtn").onclick = async () => {
  const content = document.getElementById("chatInput").value.trim();
  if (!content) return;
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages: [{ role: "user", content }] }),
  });
  const data = await res.json();
  lastAnswer = data.content || "";
  document.getElementById("chatResult").textContent = JSON.stringify(data, null, 2);
};

// 4. TTS 朗读
document.getElementById("speakBtn").onclick = () => {
  if (!lastAnswer) return;
  const utter = new SpeechSynthesisUtterance(lastAnswer);
  utter.lang = "zh-CN";
  speechSynthesis.speak(utter);
};