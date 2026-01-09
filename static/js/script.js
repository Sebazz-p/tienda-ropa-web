// ===== Menú hamburguesa =====
const menuBtn = document.getElementById("menuBtn");
const navMenu = document.getElementById("navMenu");

if (menuBtn && navMenu) {
  menuBtn.addEventListener("click", () => {
    const isOpen = navMenu.classList.toggle("open");
    menuBtn.classList.toggle("open", isOpen);
    menuBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
  });
}

// ===== Cambiar imagen del producto (galería) =====
function cambiarImagen(productoId, nombreImg) {
  const img = document.getElementById(`img-${productoId}`);
  if (img) {
    img.src = `/static/imagenes/${nombreImg}`;
  }
}
// ===== Chatbot =====
const chatFab = document.getElementById("chatFab");
const chatBox = document.getElementById("chatBox");
const chatClose = document.getElementById("chatClose");
const chatForm = document.getElementById("chatForm");
const chatText = document.getElementById("chatText");
const chatBody = document.getElementById("chatBody");

// ✅ Cambia este número al tuyo (sin +)
const WHATSAPP_NUMBER = "593984606983";

function scrollChat() {
  chatBody.scrollTop = chatBody.scrollHeight;
}

function renderButtons(buttons = []) {
  if (!buttons.length) return null;

  const wrap = document.createElement("div");
  wrap.className = "chat-actions";

  buttons.forEach((b) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chat-action-btn";
    btn.textContent = b.label || "Acción";

    btn.addEventListener("click", async () => {
      if (b.type === "link" && b.url) {
        window.location.href = b.url;
        return;
      }

      if (b.type === "send" && b.text) {
        // Enviar mensaje rápido al chat
        addMsg(b.text, "user");
        await sendToBot(b.text);
        return;
      }

      if (b.type === "whatsapp") {
        const text = encodeURIComponent("Hola UrbanStyle, necesito ayuda con mi compra 🙂");
        window.open(`https://wa.me/${WHATSAPP_NUMBER}?text=${text}`, "_blank");
        return;
      }
    });

    wrap.appendChild(btn);
  });

  return wrap;
}

function addMsg(text, who = "bot", buttons = []) {
  const bubble = document.createElement("div");
  bubble.className = `chat-msg ${who}`;
  bubble.textContent = text;
  chatBody.appendChild(bubble);

  if (who === "bot" && buttons && buttons.length) {
    const actions = renderButtons(buttons);
    if (actions) chatBody.appendChild(actions);
  }

  scrollChat();
}

async function sendToBot(message) {
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });

    const data = await res.json();
    addMsg(data.reply || "No entendí 😅", "bot", data.buttons || []);
  } catch (err) {
    addMsg("Error de conexión. Intenta nuevamente.", "bot");
  }
}

if (chatFab && chatBox) {
  chatFab.addEventListener("click", () => {
    chatBox.classList.add("open");
    chatBox.setAttribute("aria-hidden", "false");
    setTimeout(() => chatText?.focus(), 150);
  });
}

if (chatClose && chatBox) {
  chatClose.addEventListener("click", () => {
    chatBox.classList.remove("open");
    chatBox.setAttribute("aria-hidden", "true");
  });
}

if (chatForm) {
  chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = (chatText.value || "").trim();
    if (!msg) return;

    addMsg(msg, "user");
    chatText.value = "";
    await sendToBot(msg);
  });
}
