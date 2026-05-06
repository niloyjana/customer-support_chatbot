/* js/render.js — builds DOM elements for chat messages */

const Render = {
  fmtTime(iso) {
    try { return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); }
    catch { return ""; }
  },
  fmtDate(iso) {
    try { return new Date(iso).toLocaleDateString([], { month: "short", day: "numeric", year: "numeric" }); }
    catch { return ""; }
  },

  dateSep(text) {
    const d = document.createElement("div");
    d.className = "date-sep";
    d.textContent = text;
    return d;
  },

  message(msg, onChipClick) {
    const isUser = msg.role === "user";
    const isSystem = msg.meta && msg.meta.isSystemMessage;
    const row = document.createElement("div");
    row.className = `msg-row ${isUser ? "user" : "bot"}`;

    // Avatar (bot only)
    if (!isUser) {
      const av = document.createElement("div");
      av.className = "msg-av"; av.textContent = "R";
      row.appendChild(av);
    }

    const body = document.createElement("div");
    body.className = "msg-body";

    // Bubble
    const bbl = document.createElement("div");
    bbl.className = "bubble" + (isSystem ? " system" : "");
    bbl.textContent = msg.content;
    body.appendChild(bbl);

    // Timestamp
    const ts = document.createElement("div");
    ts.className = "msg-time";
    ts.textContent = this.fmtTime(msg.timestamp);
    body.appendChild(ts);

    // Bot metadata
    if (!isUser && !isSystem && msg.meta) {
      const m = msg.meta;

      // Category + confidence
      const metaRow = document.createElement("div");
      metaRow.className = "msg-meta";
      if (m.category) {
        const b = document.createElement("span");
        b.className = `cat-badge cat-${m.category}`;
        b.textContent = m.category.replace(/_/g, " ");
        metaRow.appendChild(b);
      }
      if (m.confidence && m.confidence > 0) {
        const c = document.createElement("span");
        c.className = "conf-lbl";
        c.textContent = Math.round(m.confidence * 100) + "% confident";
        metaRow.appendChild(c);
      }
      if (metaRow.children.length) body.appendChild(metaRow);

      // Suggested actions
      if (m.suggestedActions && m.suggestedActions.length) {
        const chips = document.createElement("div");
        chips.className = "action-chips";
        m.suggestedActions.slice(0, 3).forEach(a => {
          const ch = document.createElement("button");
          ch.className = "action-chip";
          ch.textContent = "→ " + a;
          ch.onclick = () => onChipClick(a);
          chips.appendChild(ch);
        });
        body.appendChild(chips);
      }

      // Quick replies
      if (m.quickReplies && m.quickReplies.length) {
        const qr = document.createElement("div");
        qr.className = "quick-replies";
        m.quickReplies.slice(0, 3).forEach(q => {
          const ch = document.createElement("button");
          ch.className = "qr-chip";
          ch.textContent = q;
          ch.onclick = () => onChipClick(q);
          qr.appendChild(ch);
        });
        body.appendChild(qr);
      }

      // Escalation card
      if (m.shouldEscalate) {
        const card = document.createElement("div");
        card.className = "esc-card";
        card.innerHTML = `
          <div class="esc-card-title">⚠ Escalating to human support</div>
          <div class="esc-card-body">${m.escalationReason || "A human agent will contact you shortly."}</div>
          <div class="esc-card-btns">
            <button class="esc-btn-call">📞 Request callback</button>
            <button class="esc-btn-email">✉ Email me</button>
          </div>`;
        body.appendChild(card);
      }
    }

    row.appendChild(body);
    return row;
  },

  typingIndicator() {
    const row = document.createElement("div");
    row.className = "typing-row"; row.id = "typingIndicator";
    const av = document.createElement("div");
    av.className = "msg-av"; av.textContent = "R";
    const bbl = document.createElement("div");
    bbl.className = "typing-bubble";
    bbl.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';
    row.appendChild(av); row.appendChild(bbl);
    return row;
  },

  sessionItem(session, isActive, onSelect, onDelete) {
    const el = document.createElement("div");
    el.className = "session-item" + (isActive ? " active" : "");
    el.dataset.id = session.id;

    const dot = document.createElement("span");
    dot.className = `sess-dot ${session.status || "open"}`;

    const title = document.createElement("span");
    title.className = "sess-title";
    title.textContent = session.title || "New conversation";

    const del = document.createElement("button");
    del.className = "sess-del"; del.textContent = "×"; del.title = "Delete";
    del.onclick = e => { e.stopPropagation(); onDelete(session.id); };

    el.appendChild(dot); el.appendChild(title); el.appendChild(del);
    el.onclick = () => onSelect(session.id);
    return el;
  },
};
