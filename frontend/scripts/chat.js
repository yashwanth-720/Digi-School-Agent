import ApiService from "../services/enhancedApiService.js";

const AgentName = "Digi_School_Agent";
let activeSessionId = "";
let isListening = false;
let recognition = null;

document.addEventListener("DOMContentLoaded", () => {
  initChat();
  initVoiceRecognition();
});

// DOM elements
const messagesEl = document.getElementById("messages");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const micBtn = document.getElementById("mic-btn");
const fileInput = document.getElementById("file-input");
const sessionsListWrapper = document.getElementById("sessions-list");
const newSessionButton = document.getElementById("new-session");

function initChat() {
  if (newSessionButton) {
    newSessionButton.addEventListener("click", createSession);
  }
  const promptChipsBar = document.getElementById("promptChipsBar");
  if (promptChipsBar) {
    promptChipsBar.addEventListener("click", (e) => {
      const chip = e.target.closest(".prompt-chip");
      if (!chip) return;
      const prompt = chip.dataset.prompt;
      if (prompt) {
        input.value = prompt;
        sendMessage(prompt);
      }
    });
  }
  const clearChatButton = document.getElementById("clearChatBtn");
  if (clearChatButton) {
    clearChatButton.addEventListener("click", () => {
      messagesEl.innerHTML = "";
      if (activeSessionId) updateActiveSession(activeSessionId);
    });
  }
  listSessions();
}


// ===============================
// VOICE RECOGNITION (SPEECH TO TEXT)
// ===============================
function initVoiceRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    if (micBtn) micBtn.style.display = "none";
    return;
  }

  recognition = new SpeechRecognition();
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.lang = "en-US";

  recognition.onstart = () => {
    isListening = true;
    if (micBtn) micBtn.classList.add("listening");
  };

  recognition.onresult = (event) => {
    let transcript = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript;
    }
    input.value = transcript;
  };

  recognition.onerror = (event) => {
    console.error("Speech recognition error:", event.error);
    stopListening();
  };

  recognition.onend = () => {
    stopListening();
  };

  if (micBtn) {
    micBtn.addEventListener("click", () => {
      if (isListening) {
        recognition.stop();
      } else {
        recognition.start();
      }
    });
  }
}

function stopListening() {
  isListening = false;
  if (micBtn) micBtn.classList.remove("listening");
}

// ===============================
// TEXT TO SPEECH READOUT
// ===============================
function speakText(text) {
  if (!window.speechSynthesis) return;
  window.speechSynthesis.cancel(); // Stop active speech
  const cleanText = text.replace(/[*#_`]/g, ""); // Strip markdown chars
  const utterance = new SpeechSynthesisUtterance(cleanText);
  utterance.rate = 1.0;
  utterance.pitch = 1.0;
  window.speechSynthesis.speak(utterance);
}

// ===============================
// SESSIONS MANAGEMENT
// ===============================
function listSessions() {
  ApiService.get(`/apps/${AgentName}/users/user/sessions`)
    .then((sessions) => {
      sessionsListWrapper.innerHTML = "";
      if (sessions && sessions.length) {
        activeSessionId = sessions[0].id;
        for (let i = 0; i < sessions.length; i++) {
          createSessionElement(sessions[i].id);
        }
      } else {
        console.log("No sessions found, creating new session...");
        createSession();
      }
    })
    .catch((error) => {
      console.error("Error listing sessions:", error);
      createSession();
    });
}

function createSessionElement(id) {
  const li = document.createElement("li");
  li.setAttribute("id", `id-${id}`);
  li.setAttribute("class", "session-item");

  const spanEl = document.createElement("span");
  spanEl.innerHTML = `<i class="fa-solid fa-message"></i> ${escapeHtml(id.slice(0, 14))}...`;

  const deleteIcon = document.createElement("i");
  deleteIcon.setAttribute("class", "fa fa-trash delete-session");
  deleteIcon.onclick = (event) => deleteSession(event, id);

  if (activeSessionId === id) {
    const existingSessions = sessionsListWrapper.querySelectorAll(".session-item");
    existingSessions.forEach(s => s.classList.remove("active"));
    li.classList.add("active");
    updateActiveSession(id);
  }

  li.onclick = () => updateActiveSession(id);
  li.appendChild(spanEl);
  li.appendChild(deleteIcon);
  sessionsListWrapper.appendChild(li);
}

function createSession() {
  ApiService.post(`/apps/${AgentName}/users/user/sessions`)
    .then((session) => {
      activeSessionId = session.id;
      createSessionElement(session.id);
    })
    .catch((error) => console.error("Error creating session:", error));
}

function deleteSession(event, id) {
  event.stopPropagation();
  ApiService.delete(`/apps/${AgentName}/users/user/sessions/${id}`)
    .then(() => {
      const session = document.getElementById(`id-${id}`);
      if (session) {
        const wasActive = session.classList.contains("active");
        session.remove();
        if (wasActive) {
          const firstSession = document.querySelector(".session-item");
          if (firstSession) {
            const newId = firstSession.id.replace("id-", "");
            updateActiveSession(newId);
          } else {
            createSession();
          }
        }
      }
    })
    .catch((error) => console.error("Error deleting session:", error));
}

function updateActiveSession(id) {
  ApiService.get(`/apps/${AgentName}/users/user/sessions/${id}`)
    .then((sessionResponse) => {
      const existingSessions = sessionsListWrapper.querySelectorAll(".session-item");
      existingSessions.forEach(s => s.classList.remove("active"));

      const listEl = document.getElementById(`id-${id}`);
      if (listEl) listEl.classList.add("active");
      activeSessionId = id;
      messagesEl.innerHTML = "";
      renderEvents(sessionResponse.events || []);
    })
    .catch((error) => console.error("Error retrieving session events:", error));
}

function renderEvents(events) {
  for (let i = 0; i < events.length; i++) {
    if (events[i].content) {
      appendMessage(events[i].content, events[i].content.role);
    }
  }
}

// ===============================
// MESSAGE RENDERING & STREAMING AGGREGATION
// ===============================
let activeStreamBubble = null;
let activeStreamText = "";

function parseMarkdown(text) {
  if (!text) return "";
  try {
    if (typeof marked !== "undefined") {
      if (typeof marked.parse === "function") return marked.parse(text);
      if (typeof marked === "function") return marked(text);
    }
  } catch (e) {
    console.warn("Markdown parsing warning:", e);
  }
  return escapeHtml(text)
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\n/g, '<br/>');
}

function startOrUpdateStreamBubble(chunkText) {
  if (!activeStreamBubble) {
    activeStreamBubble = document.createElement("div");
    activeStreamBubble.className = "message model";
    messagesEl.appendChild(activeStreamBubble);
    activeStreamText = "";
  }
  activeStreamText += chunkText;

  const contentDiv = document.createElement("div");
  contentDiv.className = "message-body";
  contentDiv.innerHTML = parseMarkdown(activeStreamText);

  activeStreamBubble.innerHTML = "";
  activeStreamBubble.appendChild(contentDiv);

  if (window.speechSynthesis) {
    const speakBtn = document.createElement("button");
    speakBtn.className = "speak-btn";
    speakBtn.title = "Read message aloud";
    speakBtn.innerHTML = `<i class="fa-solid fa-volume-high"></i>`;
    const speechCopy = activeStreamText;
    speakBtn.onclick = () => speakText(speechCopy);
    activeStreamBubble.appendChild(speakBtn);
  }

  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function finalizeStreamBubble() {
  activeStreamBubble = null;
  activeStreamText = "";
}

function appendMessage(content, who = "model") {
  finalizeStreamBubble();
  const el = document.createElement("div");
  let plainTextForSpeech = "";

  if (content.parts) {
    for (let i = 0; i < content.parts.length; i++) {
      const part = content.parts[i];
      if (part.functionResponse) {
        el.className = `message model function`;
        el.innerHTML = `<i class="fa fa-check"></i> Executed tool: <strong>${escapeHtml(part.functionResponse.name)}</strong>`;
      } else {
        el.className = `message ${who}`;
        if (part.text) {
          plainTextForSpeech = part.text;
          el.innerHTML = parseMarkdown(part.text);
          if (who === "model" && window.speechSynthesis) {
            const speakBtn = document.createElement("button");
            speakBtn.className = "speak-btn";
            speakBtn.title = "Read message aloud";
            speakBtn.innerHTML = `<i class="fa-solid fa-volume-high"></i>`;
            speakBtn.onclick = () => speakText(plainTextForSpeech);
            el.appendChild(speakBtn);
          }
        }
        if (part.functionCall) {
          el.classList.add("function");
          el.innerHTML = `<i class="fa fa-bolt"></i> Calling tool: <strong>${escapeHtml(part.functionCall.name)}</strong>`;
        }
        if (part.inlineData) {
          const mediaEl = createMediaElement(part.inlineData);
          if (mediaEl) el.appendChild(mediaEl);
        }
      }
    }
  }

  messagesEl.appendChild(el);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return el;
}

function createMediaElement({ data, mimeType, displayName }) {
  const wrapper = document.createElement("div");
  wrapper.className = "message-media";
  const encryptedData = data.replace(/_/g, "/").replace(/-/g, "+");
  if (mimeType.startsWith("image/")) {
    const img = document.createElement("img");
    img.src = `data:${mimeType};base64,${encryptedData}`;
    img.alt = displayName || "Attachment";
    img.loading = "lazy";
    wrapper.appendChild(img);
  } else {
    const link = document.createElement("a");
    link.href = `data:${mimeType};base64,${encryptedData}`;
    link.download = displayName || "attachment";
    link.innerHTML = `<i class="fa fa-download"></i> Download ${escapeHtml(displayName || "File")}`;
    wrapper.appendChild(link);
  }
  return wrapper;
}

function setSending(isSending) {
  sendBtn.disabled = isSending;
  input.disabled = isSending;
}

// ===============================
// FILE PREVIEW ATTACHMENT
// ===============================
let currentFile = null;
const filePreview = document.getElementById("file-preview");

async function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = () => {
      const base64Data = reader.result.split(",")[1];
      resolve({
        data: base64Data,
        displayName: file.name,
        mimeType: file.type,
      });
    };
    reader.onerror = (error) => reject(error);
  });
}

function showFilePreview(file) {
  filePreview.innerHTML = "";
  if (!file) return;

  const wrapper = document.createElement("div");
  wrapper.className = "preview-wrapper";

  if (file.type.startsWith("image/")) {
    const img = document.createElement("img");
    img.className = "message-media preview";
    const reader = new FileReader();
    reader.onload = (e) => (img.src = e.target.result);
    reader.readAsDataURL(file);
    wrapper.appendChild(img);
  } else {
    const fileInfo = document.createElement("div");
    fileInfo.className = "file-info";
    fileInfo.innerHTML = `<i class="fa fa-file"></i> ${escapeHtml(file.name)}`;
    wrapper.appendChild(fileInfo);
  }

  const removeBtn = document.createElement("button");
  removeBtn.className = "remove-preview";
  removeBtn.innerHTML = '<i class="fa fa-times"></i>';
  removeBtn.onclick = clearFilePreview;
  wrapper.appendChild(removeBtn);

  filePreview.appendChild(wrapper);
}

function clearFilePreview() {
  filePreview.innerHTML = "";
  currentFile = null;
  fileInput.value = "";
}

// ===============================
// SEND MESSAGE IMPLEMENTATION
// ===============================
async function sendMessage(text, attachedFile = null) {
  if (!text && !attachedFile) return;

  setSending(true);
  const parts = [];
  if (text) parts.push({ text });

  if (attachedFile) {
    const base64Data = await fileToBase64(attachedFile);
    parts.push({ inlineData: base64Data });
  }

  appendMessage({ parts }, "user");
  clearFilePreview();

  try {
    const response = await ApiService.post("/chat", {
      message: text || "Please summarize the attached file.",
      session_id: activeSessionId || null,
    });
    appendMessage({ parts: [{ text: response.response }] }, "model");
  } catch (err) {
    console.error("Chat request error:", err);
    appendMessage({
      parts: [{ text: `I could not reach the school assistant. ${err.message || "Please try again."}` }],
    }, "model");
  } finally {
    setSending(false);
  }
}

// ===============================
// EVENT HANDLERS
// ===============================
fileInput.addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) {
    currentFile = file;
    showFilePreview(file);
  }
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  input.value = "";
  await sendMessage(text, currentFile);
});

function escapeHtml(str = "") {
  return String(str).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

