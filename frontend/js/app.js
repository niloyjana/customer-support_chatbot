/* js/app.js — main application controller */

(function () {
  "use strict";

  // ── State ──────────────────────────────────────────────────────────────
  let activeSid = null;
  let sessions  = [];
  let sidebarVisible = true;
  let lastDate = null;

  // ── DOM refs ───────────────────────────────────────────────────────────
  const $ = id => document.getElementById(id);
  const msgArea      = $("messages");
  const msgInput     = $("msgInput");
  const sendBtn      = $("sendBtn");
  const sessionList  = $("sessionList");
  const emptyState   = $("emptyState");
  const escBanner    = $("escBanner");
  const ticketBadge  = $("ticketBadge");
  const statusDot    = $("statusDot");
  const statusText   = $("statusText");
  const cntOpen      = $("cntOpen");
  const cntEsc       = $("cntEsc");
  const cntRes       = $("cntRes");

  // ── Boot ───────────────────────────────────────────────────────────────
  async function boot() {
    sessions = await API.getSessions();
    renderSidebar();
    if (sessions.length > 0) {
      loadSession(sessions[0].id);
    } else {
      showEmpty();
    }
  }

  // ── Sidebar ────────────────────────────────────────────────────────────
  function renderSidebar() {
    sessionList.innerHTML = "";
    if (sessions.length === 0) {
      sessionList.innerHTML = '<div class="empty-sessions">No conversations yet.<br>Click + to start.</div>';
    } else {
      sessions.forEach(s => {
        sessionList.appendChild(Render.sessionItem(s, s.id === activeSid, loadSession, deleteSession));
      });
    }
    const open = sessions.filter(s => s.status === "open").length;
    const esc  = sessions.filter(s => s.status === "escalated").length;
    const res  = sessions.filter(s => s.status === "resolved").length;
    cntOpen.textContent = open;
    cntEsc.textContent  = esc;
    cntRes.textContent  = res;
  }

  // ── Load session ───────────────────────────────────────────────────────
  async function loadSession(sid) {
    activeSid = sid;
    const session = sessions.find(s => s.id === sid);
    if (!session) return;
    lastDate = null;

    // Clear messages
    msgArea.innerHTML = "";
    emptyState.style.display = "none";

    // Topbar
    ticketBadge.textContent = session.ticketId;
    ticketBadge.style.display = "inline";
    updateStatus(session);

    // Render messages
    if (!session.messages || session.messages.length === 0) {
      showEmpty();
    } else {
      session.messages.forEach(m => appendMessage(m));
    }

    // Escalation banner
    if (session.escalated || session.status === "escalated") {
      escBanner.style.display = "flex";
      disableInput();
    } else {
      escBanner.style.display = "none";
      enableInput();
    }

    renderSidebar();
    scrollBottom();
  }

  function showEmpty() {
    if (emptyState.parentElement !== msgArea) {
      msgArea.appendChild(emptyState);
    }
    emptyState.style.display = "flex";
  }

  // ── Append message ─────────────────────────────────────────────────────
  function appendMessage(msg) {
    // Remove empty state if present
    if (emptyState.parentElement === msgArea) emptyState.style.display = "none";

    const dateStr = Render.fmtDate(msg.timestamp);
    if (dateStr !== lastDate) {
      msgArea.appendChild(Render.dateSep(dateStr));
      lastDate = dateStr;
    }
    const el = Render.message(msg, text => submitMessage(text));
    msgArea.appendChild(el);
  }

  // ── Send message ───────────────────────────────────────────────────────
  async function submitMessage(text) {
    text = (text || "").trim();
    if (!text) return;

    // Auto-create session if none
    if (!activeSid) {
      const s = await API.newSession();
      sessions.unshift(s);
      activeSid = s.id;
      renderSidebar();
    }

    const session = sessions.find(s => s.id === activeSid);
    if (session && (session.escalated || session.status === "escalated")) return;

    msgInput.value = "";
    sendBtn.disabled = true;
    adjustTextarea();

    // Render user message immediately
    const userMsg = { role: "user", content: text, timestamp: new Date().toISOString() };
    appendMessage(userMsg);

    // Typing indicator
    const typing = Render.typingIndicator();
    msgArea.appendChild(typing);
    scrollBottom();

    try {
      const data = await API.sendMessage(activeSid, text);
      typing.remove();

      if (data.error) {
        appendMessage({ role: "assistant", content: "Error: " + data.error, timestamp: new Date().toISOString(), meta: {} });
      } else {
        appendMessage({ role: "assistant", content: data.reply, timestamp: new Date().toISOString(), meta: data.meta });
        // Refresh session list
        sessions = await API.getSessions();
        renderSidebar();
        const updated = sessions.find(s => s.id === activeSid);
        if (updated) updateStatus(updated);
        if (updated && (updated.escalated || updated.status === "escalated")) {
          escBanner.style.display = "flex";
          disableInput();
        }
      }
    } catch (e) {
      typing.remove();
      appendMessage({ role: "assistant", content: "Connection error: " + e.message, timestamp: new Date().toISOString(), meta: {} });
    }

    sendBtn.disabled = msgInput.value.trim() === "";
    scrollBottom();
  }

  // ── Session management ─────────────────────────────────────────────────
  async function newSession() {
    const s = await API.newSession();
    sessions.unshift(s);
    activeSid = s.id;
    lastDate = null;
    msgArea.innerHTML = "";
    escBanner.style.display = "none";
    ticketBadge.textContent = s.ticketId;
    ticketBadge.style.display = "inline";
    updateStatus(s);
    enableInput();
    showEmpty();
    renderSidebar();
  }

  async function deleteSession(sid) {
    await API.deleteSession(sid);
    sessions = sessions.filter(s => s.id !== sid);
    if (activeSid === sid) {
      activeSid = null;
      msgArea.innerHTML = "";
      ticketBadge.style.display = "none";
      escBanner.style.display = "none";
      if (sessions.length > 0) loadSession(sessions[0].id);
      else showEmpty();
    }
    renderSidebar();
  }

  // ── Status helpers ─────────────────────────────────────────────────────
  function updateStatus(session) {
    if (!session) return;
    const btnRes = $("btnResolve");
    if (session.escalated || session.status === "escalated") {
      statusDot.className = "status-dot escalated";
      statusText.textContent = "Escalated to human agent";
      if (btnRes) btnRes.style.display = "none";
    } else if (session.status === "resolved") {
      statusDot.className = "status-dot offline";
      statusText.textContent = "Conversation resolved";
      if (btnRes) btnRes.style.display = "none";
    } else {
      statusDot.className = "status-dot";
      statusText.textContent = "AI Support Agent · ARIA";
      if (btnRes) btnRes.style.display = "flex";
    }
  }

  function disableInput() {
    msgInput.disabled = true;
    msgInput.placeholder = "Chat ended — start a new conversation";
    sendBtn.disabled = true;
  }

  function enableInput() {
    msgInput.disabled = false;
    msgInput.placeholder = "Ask Replica anything…";
  }


  // ── Helpers ────────────────────────────────────────────────────────────
  function scrollBottom() {
    msgArea.scrollTop = msgArea.scrollHeight;
  }

  function adjustTextarea() {
    msgInput.style.height = "auto";
    msgInput.style.height = Math.min(msgInput.scrollHeight, 120) + "px";
  }

  // ── Event listeners ────────────────────────────────────────────────────
  $("btnNewChat").onclick     = newSession;
  $("btnToggleSidebar").onclick = () => {
    sidebarVisible = !sidebarVisible;
    $("sidebar").classList.toggle("hidden", !sidebarVisible);
  };
  $("btnNewAfterEsc").onclick = newSession;
  if ($("btnResolve")) {
    $("btnResolve").onclick = async () => {
      if (!activeSid) return;
      await API.resolve(activeSid);
      sessions = await API.getSessions();
      renderSidebar();
      const updated = sessions.find(s => s.id === activeSid);
      if (updated) { updateStatus(updated); disableInput(); }
    };
  }

  sendBtn.onclick = () => submitMessage(msgInput.value);

  msgInput.addEventListener("input", () => {
    sendBtn.disabled = msgInput.value.trim() === "";
    adjustTextarea();
  });

  msgInput.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!sendBtn.disabled) submitMessage(msgInput.value);
    }
  });

  // Quick chips
  document.querySelectorAll(".quick-chip").forEach(btn => {
    btn.onclick = () => submitMessage(btn.dataset.q);
  });

  // ── Start ──────────────────────────────────────────────────────────────
  boot();
})();
