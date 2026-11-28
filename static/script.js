/* =========================================================================
   SupportAI — Frontend logic
   Talks only to the Flask backend (/api/*). The browser never sees the
   OpenRouter API key.
   ========================================================================= */

const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
const typingIndicator = document.getElementById("typing-indicator");

const historyModal = document.getElementById("history-modal");
const historyContent = document.getElementById("history-content");
const escalationModal = document.getElementById("escalation-modal");
const escalationContent = document.getElementById("escalation-content");

/* ---------------------------------------------------------------------- */
/* Helpers                                                                */
/* ---------------------------------------------------------------------- */

function confidenceClass(score) {
  if (score >= 0.7) return "confidence-high";
  if (score >= 0.4) return "confidence-medium";
  return "confidence-low";
}

function scrollChatToBottom() {
  chatLog.scrollTop = chatLog.scrollHeight;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

/* ---------------------------------------------------------------------- */
/* Rendering chat turns                                                   */
/* ---------------------------------------------------------------------- */

function displayMessage(role, text) {
  const turn = document.createElement("div");
  turn.className = `chat-turn ${role}`;

  const avatar = document.createElement("div");
  avatar.className = `avatar ${role === "user" ? "avatar-user" : "avatar-ai"}`;
  avatar.textContent = role === "user" ? "You" : "S";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  const name = document.createElement("div");
  name.className = "bubble-name";
  name.textContent = role === "user" ? "You" : "SupportAI";

  const body = document.createElement("div");
  body.className = "bubble-text";
  body.innerHTML = escapeHtml(text);

  bubble.appendChild(name);
  bubble.appendChild(body);
  turn.appendChild(avatar);
  turn.appendChild(bubble);
  chatLog.appendChild(turn);
  scrollChatToBottom();

  return bubble;
}

function displayAssistantResponse(data) {
  const bubble = displayMessage("assistant", data.response);

  // Only show FAQ / confidence tags when there was an actual FAQ match.
  if (data.faq_id) {
    const metaRow = document.createElement("div");
    metaRow.className = "meta-row";

    const faqTag = document.createElement("span");
    faqTag.className = "faq-tag";
    faqTag.textContent = `FAQ: ${data.faq_id}`;
    metaRow.appendChild(faqTag);

    const confBadge = document.createElement("span");
    confBadge.className = `confidence-badge ${confidenceClass(data.confidence)}`;
    confBadge.textContent = `Confidence: ${data.confidence.toFixed(4)}`;
    metaRow.appendChild(confBadge);

    bubble.appendChild(metaRow);
  } else {
    // Fallback case: offer an inline escalate button.
    const escalateBtn = document.createElement("button");
    escalateBtn.className = "escalate-inline-btn";
    escalateBtn.textContent = "Escalate to Human";
    escalateBtn.addEventListener("click", escalateToHuman);
    bubble.appendChild(escalateBtn);
  }

  if (data.suggest_escalation) {
    const warning = document.createElement("div");
    warning.className = "streak-warning";
    warning.textContent =
      "It looks like I may not have enough information to help. Would you like to contact human support?";
    bubble.appendChild(warning);
  }

  scrollChatToBottom();
}

function showTypingIndicator(show) {
  typingIndicator.classList.toggle("hidden", !show);
  if (show) scrollChatToBottom();
}

/* ---------------------------------------------------------------------- */
/* API calls                                                              */
/* ---------------------------------------------------------------------- */

async function sendMessage(messageText) {
  const message = (messageText !== undefined ? messageText : chatInput.value).trim();
  if (!message) return;

  displayMessage("user", message);
  chatInput.value = "";
  autoResizeInput();

  sendBtn.disabled = true;
  showTypingIndicator(true);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });

    const data = await res.json();
    showTypingIndicator(false);

    if (!res.ok) {
      displayMessage("assistant", data.error || "Something went wrong. Please try again.");
      return;
    }

    displayAssistantResponse(data);
    updateStatus();
  } catch (err) {
    showTypingIndicator(false);
    displayMessage(
      "assistant",
      "I couldn't reach the server. Please check your connection and try again."
    );
  } finally {
    sendBtn.disabled = false;
  }
}

async function loadHistory() {
  try {
    const res = await fetch("/api/history");
    const data = await res.json();

    if (!res.ok) {
      historyContent.innerHTML = `<p>${escapeHtml(data.error || "Could not load history.")}</p>`;
      return;
    }

    if (!data.history || data.history.length === 0) {
      historyContent.innerHTML = "<p>No conversation history yet.</p>";
      return;
    }

    historyContent.innerHTML = "";
    data.history.forEach((turn) => {
      const item = document.createElement("div");
      item.className = "history-item";

      const roleLabel = document.createElement("div");
      roleLabel.className = "history-role";
      roleLabel.textContent = turn.role === "user" ? "You" : "SupportAI";
      item.appendChild(roleLabel);

      const contentEl = document.createElement("div");
      contentEl.textContent = turn.content;
      item.appendChild(contentEl);

      if (turn.faq_id) {
        const meta = document.createElement("div");
        meta.className = "meta-row";
        meta.style.marginTop = "6px";

        const faqTag = document.createElement("span");
        faqTag.className = "faq-tag";
        faqTag.textContent = `FAQ: ${turn.faq_id}`;
        meta.appendChild(faqTag);

        if (turn.confidence !== null && turn.confidence !== undefined) {
          const badge = document.createElement("span");
          badge.className = `confidence-badge ${confidenceClass(turn.confidence)}`;
          badge.textContent = `Confidence: ${turn.confidence.toFixed(4)}`;
          meta.appendChild(badge);
        }

        item.appendChild(meta);
      }

      historyContent.appendChild(item);
    });
  } catch (err) {
    historyContent.innerHTML = "<p>Could not load history. Please try again.</p>";
  }

  historyModal.classList.remove("hidden");
}

async function resetConversation() {
  try {
    const res = await fetch("/api/reset", { method: "POST" });
    const data = await res.json();

    chatLog.innerHTML = "";
    if (res.ok) {
      displayMessage("assistant", "New conversation started.");
    } else {
      displayMessage("assistant", data.error || "Could not reset conversation.");
    }
    updateStatus();
  } catch (err) {
    displayMessage("assistant", "Could not reach the server to reset the conversation.");
  }
}

async function escalateToHuman() {
  try {
    const res = await fetch("/api/escalate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason: "User requested human support" }),
    });
    const data = await res.json();

    if (!res.ok) {
      escalationContent.innerHTML = `<p>${escapeHtml(data.error || "Could not escalate right now.")}</p>`;
    } else {
      escalationContent.innerHTML = `
        <div class="escalation-ticket">
          <div>Your request has been escalated to our support team.</div>
          <div class="ticket-id">${escapeHtml(data.ticket_id)}</div>
          <div>Estimated response time: within 4 business hours.</div>
          <div>Status: Escalated</div>
          <span class="mock-label">Demo / Mock Ticket</span>
        </div>
      `;
      displayMessage(
        "assistant",
        `Your request has been escalated. Ticket ID: ${data.ticket_id}. Estimated response time: within 4 business hours. (Demo/mock ticket.)`
      );
    }
    updateStatus();
  } catch (err) {
    escalationContent.innerHTML = "<p>Could not reach the server to escalate. Please try again.</p>";
  }

  escalationModal.classList.remove("hidden");
}

async function updateStatus() {
  try {
    const res = await fetch("/api/status");
    if (!res.ok) return;
    // Status is fetched for potential future UI indicators (e.g. badges);
    // currently used to keep escalation/streak state in sync silently.
    await res.json();
  } catch (err) {
    // Non-critical; fail silently.
  }
}

/* ---------------------------------------------------------------------- */
/* Input handling                                                         */
/* ---------------------------------------------------------------------- */

function autoResizeInput() {
  chatInput.style.height = "auto";
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
}

function handleQuickQuestion(event) {
  const question = event.currentTarget.dataset.question;
  sendMessage(question);
}

/* ---------------------------------------------------------------------- */
/* Event listeners                                                        */
/* ---------------------------------------------------------------------- */

chatForm.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage();
});

chatInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    sendMessage();
  }
});

chatInput.addEventListener("input", autoResizeInput);

document.querySelectorAll(".quick-btn").forEach((btn) => {
  btn.addEventListener("click", handleQuickQuestion);
});

document.getElementById("btn-new-conversation").addEventListener("click", resetConversation);
document.getElementById("btn-view-history").addEventListener("click", loadHistory);
document.getElementById("btn-escalate").addEventListener("click", escalateToHuman);

document.getElementById("close-history").addEventListener("click", () => {
  historyModal.classList.add("hidden");
});
document.getElementById("close-escalation").addEventListener("click", () => {
  escalationModal.classList.add("hidden");
});

[historyModal, escalationModal].forEach((modal) => {
  modal.addEventListener("click", (event) => {
    if (event.target === modal) modal.classList.add("hidden");
  });
});

/* Initial status sync on page load */
updateStatus();
