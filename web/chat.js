// ==========================================
// PETAL & PIXEL
// Chat Interaction and Pixel Art Interface
// ==========================================

const form = document.querySelector("#chat");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");

let busy = true;
let typingRow = null;
let typingTimer = null;

// ==========================================
// PIXEL ART ASSETS
// SerenityOS contributors - BSD 2-Clause
// ==========================================

const pixelBase =
  "https://cdn.jsdelivr.net/gh/SerenityOS/serenity@80baeb29708ae10f4a4cc8a07ca57e9876c3e3d8/Base/res/emoji/";

const pixelIcons = {
  "🌷": "1F337",
  "🌸": "1F338",
  "☕": "2615",
  "📚": "1F4DA",
  "🎮": "1F3AE",
  "🎒": "1F392",
  "🌱": "1F331",
  "📖": "1F4D6",
  "⭐": "2B50",
  "🌻": "1F33B",
  "🏆": "1F3C6",
  "✨": "2728",
  "🌿": "1F33F",
  "🌹": "1F339",
  "🌼": "1F33C",
  "💐": "1F490",
  "🎉": "1F389",
  "💖": "1F496",
  "🪙": "1FA99",
  "✿": "1F338"
};

function createPixelIcon(character, size = 24) {
  const image = document.createElement("img");

  image.src =
    pixelBase +
    "U%2B" +
    pixelIcons[character] +
    ".png";

  image.className = "pixel-icon";
  image.alt = character;

  image.style.width = `${size}px`;
  image.style.height = `${size}px`;

  image.onerror = () => {
    image.replaceWith(
      document.createTextNode(character)
    );
  };

  return image;
}

// Convert supported emojis into pixel images.
// All other text remains safe, plain text.

function renderPixelText(element, text, size = 20) {
  const fragment = document.createDocumentFragment();

  for (const character of String(text)) {
    if (pixelIcons[character]) {
      fragment.appendChild(
        createPixelIcon(character, size)
      );
    } else if (character !== "\uFE0F") {
      fragment.appendChild(
        document.createTextNode(character)
      );
    }
  }

  element.appendChild(fragment);
}

function applyPixelIcons() {
  const elements = document.querySelectorAll(
    ".brand-icon, .flora-avatar, .nav-item, " +
    ".garden-note span, .progress-card span, #send"
  );

  elements.forEach(element => {
    let size = 30;

    if (element.matches(".brand-icon")) size = 44;
    if (element.matches(".flora-avatar")) size = 38;

    if (
      element.matches(
        ".garden-note span, .progress-card span"
      )
    ) {
      size = 40;
    }

    if (element.id === "send") size = 18;

    Array.from(element.childNodes).forEach(node => {
      if (node.nodeType !== Node.TEXT_NODE) return;

      const replacement =
        document.createDocumentFragment();

      renderPixelText(
        replacement,
        node.textContent,
        size
      );

      node.replaceWith(replacement);
    });
  });
}

// ==========================================
// CHAT STATE
// ==========================================

function setBusy(value) {
  busy = value;

  reset.disabled = value;
  send.disabled = value;
  input.readOnly = value;

  form.setAttribute(
    "aria-busy",
    String(value)
  );
}

function scrollToBottom() {
  messages.scrollTop = messages.scrollHeight;
}

// ==========================================
// MESSAGE DESIGN
// ==========================================

function addMessage(role, message) {
  const row = document.createElement("article");

  const isUser = role === "user";

  row.className = isUser
    ? "user"
    : "assistant";

  // Separate name and avatar.

  const header = document.createElement("div");

  header.style.display = "flex";
  header.style.alignItems = "center";
  header.style.gap = "8px";
  header.style.marginBottom = "10px";
  header.style.fontSize = "12px";
  header.style.fontWeight = "bold";

  const avatar = createPixelIcon(
    isUser ? "🎮" : "🌸",
    22
  );

  const name = document.createElement("span");

  name.textContent = isUser
    ? "Adventurer"
    : "Flora";

  name.style.color = isUser
    ? "#35482e"
    : "#854d69";

  header.append(avatar, name);

  // Message content remains safe plain text.

  const content = document.createElement("div");

  content.style.lineHeight = "1.8";

  if (isUser) {
    content.textContent = message;
  } else {
    renderPixelText(content, message, 20);
  }

  row.append(header, content);
  messages.appendChild(row);

  row.querySelectorAll("img").forEach(image => {
    image.addEventListener("load", scrollToBottom);
  });

  scrollToBottom();

  return row;
}

// ==========================================
// FLORA THINKING ANIMATION
// ==========================================

function showTyping() {
  hideTyping();

  typingRow = addMessage(
    "assistant",
    "Flora is thinking"
  );

  typingRow.style.fontStyle = "italic";
  typingRow.style.opacity = "0.8";

  const content = typingRow.lastElementChild;

  let dots = 0;

  typingTimer = setInterval(() => {
    dots = (dots + 1) % 4;

    content.textContent =
      "Flora is thinking" + ".".repeat(dots);

    scrollToBottom();
  }, 400);
}

function hideTyping() {
  if (typingTimer !== null) {
    clearInterval(typingTimer);
    typingTimer = null;
  }

  if (typingRow) {
    typingRow.remove();
    typingRow = null;
  }
}

// ==========================================
// API REQUESTS
// Original Python backend
// ==========================================

async function request(path, body) {
  const options = body === undefined
    ? {}
    : {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(body)
      };

  const response = await fetch(path, options);
  const result = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof result.detail === "string"
        ? result.detail
        : "Something went wrong. Please try again."
    );
  }

  return result;
}

// ==========================================
// SEND MESSAGE
// ==========================================

form.addEventListener("submit", async event => {
  event.preventDefault();

  const message = input.value.trim();

  if (!message || busy) return;

  setBusy(true);

  status.textContent =
    "Flora is preparing your reply...";

  const userRow = addMessage(
    "user",
    message
  );

  input.value = "";

  showTyping();

  try {
    const result = await request(
      "/api/chat",
      { message }
    );

    hideTyping();

    addMessage(
      "assistant",
      result.answer
    );

    // Retain visible tool information
    // for the DS314 demonstration.

    const tools = Array.isArray(result.tools)
      ? result.tools
      : [];

    status.textContent = tools.length
      ? "Tools requested: " + tools.join(", ")
      : "Flora is ready.";

  } catch (error) {
    hideTyping();

    userRow.remove();

    input.value = message;

    status.textContent =
      "Unable to reply: " + error.message;

  } finally {
    setBusy(false);

    input.focus();

    scrollToBottom();
  }
});

// ==========================================
// KEYBOARD CONTROLS
// ==========================================

input.addEventListener("keydown", event => {
  if (
    event.key === "Enter" &&
    !event.shiftKey &&
    !event.isComposing
  ) {
    event.preventDefault();

    if (!busy && input.value.trim()) {
      form.requestSubmit();
    }
  }
});

// ==========================================
// NEW CONVERSATION
// ==========================================

reset.addEventListener("click", async () => {
  if (busy) return;

  setBusy(true);

  status.textContent =
    "Opening a new chapter...";

  try {
    await request("/api/reset", {});

    hideTyping();

    messages.replaceChildren();

    input.value = "";

    status.textContent =
      "A new adventure begins!";

  } catch (error) {
    status.textContent = error.message;

  } finally {
    setBusy(false);

    input.focus();
  }
});

// ==========================================
// SIDEBAR NAVIGATION
// Learning shortcuts for the current version
// ==========================================

const navigationActions = [
  {
    prompt: "",
    notice: "Welcome to the Cafe Lounge."
  },
  {
    prompt:
      "Recommend a book that can help me learn something new.",
    notice: "Welcome to the Book Corner."
  },
  {
    prompt:
      "What educational adventures can I try? Tell me if quest tools are not available yet.",
    notice: "Welcome to Adventure Quests."
  },
  {
    prompt:
      "Teach me an interesting fact about flowers and plants.",
    notice: "Welcome to the Flower Garden."
  },
  {
    prompt: "",
    notice:
      "Inventory will become available when the game reward system is connected."
  }
];

function setupNavigation() {
  const items =
    document.querySelectorAll(".nav-item");

  items.forEach((item, index) => {
    const button = document.createElement("button");

    button.type = "button";
    button.className = item.className;

    button.style.width = "100%";
    button.style.textAlign = "left";

    button.title =
      "Open learning shortcut";

    button.setAttribute(
      "aria-pressed",
      String(item.classList.contains("active"))
    );

    button.append(...item.childNodes);
    item.replaceWith(button);

    button.addEventListener("click", () => {
      if (busy) return;

      const action = navigationActions[index];

      if (!action) return;

      // Preserve any unfinished user message.

      if (action.prompt && input.value.trim()) {
        status.textContent =
          "Finish or clear your current message first.";

        input.focus();
        return;
      }

      document
        .querySelectorAll(".nav-item")
        .forEach(nav => {
          nav.classList.remove("active");

          nav.setAttribute(
            "aria-pressed",
            "false"
          );
        });

      button.classList.add("active");

      button.setAttribute(
        "aria-pressed",
        "true"
      );

      status.textContent = action.notice;

      if (action.prompt) {
        input.value = action.prompt;
      }

      if (index !== 4) {
        input.focus();

        input.scrollIntoView({
          behavior: "smooth",
          block: "nearest"
        });
      }
    });
  });
}

// ==========================================
// INITIALIZE PETAL & PIXEL
// ==========================================

async function initialize() {
  applyPixelIcons();

  setupNavigation();

  setBusy(true);

  try {
    const session = await request("/api/session");

    messages.replaceChildren();

    for (const message of session.messages) {
      addMessage(
        message.role,
        message.content
      );
    }

    status.textContent = session.configured
      ? "Flora is ready."
      : "Add your project prompt and API key.";

    setBusy(false);

    scrollToBottom();

  } catch (error) {
    status.textContent =
      error.message + " Refresh to reconnect.";
  }
}

initialize();