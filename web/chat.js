// ==========================================
// PETAL & PIXEL
// Final Frontend and User Experience
// ==========================================

const form = document.querySelector("#chat");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");

let busy = true;
let configured = false;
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
  "⚔": "2694",
  "🛡": "1F6E1",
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
  send.disabled = value || !configured;
  input.readOnly = value || !configured;

  form.setAttribute(
    "aria-busy",
    String(value)
  );

  document
    .querySelectorAll(".nav-item, .starter-question")
    .forEach(button => {
      button.disabled = value || !configured;
    });
}

function scrollToBottom() {
  messages.scrollTop = messages.scrollHeight;
}

// ==========================================
// SAFE CLICKABLE SOURCE LINKS
// ==========================================

function renderAssistantText(element, text) {
  const parts = String(text).split(
    /(https?:\/\/[^\s<>"']+)/g
  );

  parts.forEach(part => {
    if (!/^https?:\/\//i.test(part)) {
      renderPixelText(element, part);
      return;
    }

    const cleanURL = part.replace(/[.,;!?]+$/, "");
    const trailing = part.slice(cleanURL.length);

    try {
      const url = new URL(cleanURL);

      if (
        url.protocol !== "https:" &&
        url.protocol !== "http:"
      ) {
        throw new Error("Unsupported URL");
      }

      const link = document.createElement("a");

      link.href = url.href;
      link.textContent = cleanURL;

      link.target = "_blank";
      link.rel = "noopener noreferrer";

      link.style.color = "#742630";
      link.style.fontWeight = "bold";
      link.style.textDecoration = "underline";
      link.style.overflowWrap = "anywhere";

      element.appendChild(link);

      if (trailing) {
        element.appendChild(
          document.createTextNode(trailing)
        );
      }

    } catch {
      renderPixelText(element, part);
    }
  });
}

// ==========================================
// MESSAGE DESIGN
// ==========================================

function addMessage(role, message) {
  const welcome =
    document.querySelector("#welcome-screen");

  if (welcome) welcome.remove();

  const row = document.createElement("article");

  const isUser = role === "user";

  row.className = isUser
    ? "user"
    : "assistant";

  const header = document.createElement("div");

  Object.assign(header.style, {
    display: "flex",
    alignItems: "center",
    gap: "8px",
    marginBottom: "10px",
    fontSize: "12px",
    fontWeight: "bold"
  });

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

  const content = document.createElement("div");

  content.style.lineHeight = "1.8";

  if (isUser) {
    content.textContent = message;
  } else {
    renderAssistantText(content, message);
  }

  row.append(header, content);
  messages.appendChild(row);

  scrollToBottom();

  return row;
}

// ==========================================
// WELCOME SCREEN
// ==========================================

function createGuild(name, icon, description, dark) {
  const card = document.createElement("div");

  Object.assign(card.style, {
    padding: "15px",
    borderRadius: "8px",
    textAlign: "center",

    background: dark
      ? "#302126"
      : "#dce8cc",

    color: dark
      ? "#f3cbd4"
      : "#35482e",

    border: dark
      ? "1px solid #b53845"
      : "1px solid #8fa779",

    boxShadow: dark
      ? "3px 3px 0 #742630"
      : "3px 3px 0 #a9c28b"
  });

  const image = createPixelIcon(icon, 38);

  const heading = document.createElement("h3");
  heading.textContent = name;

  heading.style.fontFamily = "Georgia, serif";
  heading.style.fontSize = "17px";
  heading.style.margin = "8px 0";

  const text = document.createElement("p");
  text.textContent = description;
  text.style.fontSize = "11px";

  card.append(image, heading, text);

  return card;
}

const starterQuestions = [
  {
    label: "Discover a book",
    icon: "📚",
    prompt:
      "Recommend a book from the Petal & Pixel library.",
    background: "#ebc6d6",
    color: "#503b48"
  },
  {
    label: "Explore the Crimson Archive",
    icon: "⚔",
    prompt:
      "What is the Crimson Archive in Petal & Pixel?",
    background: "#742630",
    color: "#ffffff"
  },
  {
    label: "Visit Moonbloom Garden",
    icon: "🌷",
    prompt:
      "Tell me about the Silver Moonbloom flower.",
    background: "#a9c28b",
    color: "#35482e"
  },
  {
    label: "Learn a study technique",
    icon: "📖",
    prompt:
      "Teach me an effective study technique from the library.",
    background: "#302930",
    color: "#f4e0e9"
  }
];

function fillPrompt(prompt) {
  if (busy || !configured) return;

  if (input.value.trim()) {
    status.textContent =
      "Finish or clear your current message first.";

    input.focus();
    return;
  }

  input.value = prompt;
  input.focus();
}

function showWelcome() {
  messages.replaceChildren();

  const welcome = document.createElement("div");

  welcome.id = "welcome-screen";

  Object.assign(welcome.style, {
    width: "100%",
    padding: "18px 6px",
    textAlign: "center"
  });

  const emblem = createPixelIcon("🌸", 52);

  const title = document.createElement("h2");

  title.textContent = "Welcome, Adventurer!";

  Object.assign(title.style, {
    fontFamily: "Georgia, serif",
    color: "#4e663f",
    fontSize: "28px",
    margin: "12px 0 5px"
  });

  const subtitle = document.createElement("p");

  subtitle.textContent =
    "Two guilds. One world. Endless discoveries.";

  subtitle.style.color = "#8c7469";
  subtitle.style.fontSize = "13px";

  // Matcha and Crimson guild cards.

  const guilds = document.createElement("div");

  Object.assign(guilds.style, {
    display: "grid",
    gridTemplateColumns:
      "repeat(auto-fit, minmax(145px, 1fr))",
    gap: "14px",
    margin: "22px 0"
  });

  guilds.append(
    createGuild(
      "Matcha Guild",
      "🌿",
      "Creativity. Curiosity. Growth.",
      false
    ),

    createGuild(
      "Crimson Guild",
      "⚔",
      "Courage. Strategy. Determination.",
      true
    )
  );

  const questionHeading =
    document.createElement("h3");

  questionHeading.textContent =
    "Where shall your journey begin?";

  questionHeading.style.color = "#453940";
  questionHeading.style.fontSize = "14px";

  // Clickable starter questions.

  const questionGrid =
    document.createElement("div");

  Object.assign(questionGrid.style, {
    display: "grid",
    gridTemplateColumns:
      "repeat(auto-fit, minmax(145px, 1fr))",
    gap: "10px",
    margin: "14px 0"
  });

  starterQuestions.forEach(question => {
    const button = document.createElement("button");

    button.type = "button";
    button.className = "starter-question";

    Object.assign(button.style, {
      background: question.background,
      color: question.color,
      border: "1px solid #00000020",
      borderRadius: "6px",
      padding: "12px",
      fontSize: "12px",
      fontWeight: "bold",
      minHeight: "52px",
      boxShadow: "2px 2px 0 #00000020"
    });

    button.appendChild(
      createPixelIcon(question.icon, 22)
    );

    button.appendChild(
      document.createTextNode(
        " " + question.label
      )
    );

    button.disabled = busy || !configured;

    button.addEventListener("click", () => {
      fillPrompt(question.prompt);
    });

    questionGrid.appendChild(button);
  });

  const footer = document.createElement("p");

  footer.textContent =
    "Knowledge grows one petal at a time.";

  Object.assign(footer.style, {
    fontFamily: "Georgia, serif",
    fontStyle: "italic",
    color: "#8c7469",
    fontSize: "12px",
    marginTop: "18px"
  });

  welcome.append(
    emblem,
    title,
    subtitle,
    guilds,
    questionHeading,
    questionGrid,
    footer
  );

  messages.appendChild(welcome);

  messages.scrollTop = 0;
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
// RAG AND TOOL ACTIVITY INDICATOR
// ==========================================

function displayToolStatus(tools) {
  const names = Array.isArray(tools)
    ? tools
    : [];

  status.replaceChildren();

  if (names.includes("search_library")) {
    status.appendChild(
      createPixelIcon("📚", 18)
    );

    status.appendChild(
      document.createTextNode(
        "Library consulted - search_library"
      )
    );

    status.title =
      "The library tool was called. " +
      "Check the answer for retrieved information.";

    const otherTools = names.filter(
      name => name !== "search_library"
    );

    if (otherTools.length) {
      status.appendChild(
        document.createTextNode(
          " | Other tools: " + otherTools.join(", ")
        )
      );
    }

  } else if (names.length) {
    status.appendChild(
      createPixelIcon("🎮", 18)
    );

    status.appendChild(
      document.createTextNode(
        "Game tools used: " + names.join(", ")
      )
    );

  } else {
    status.textContent = "Flora is ready.";
    status.title = "";
  }
}

// ==========================================
// GAME PANELS (journey, flowers, inventory)
// ==========================================

let lastGame = null;

function pulseCard(id) {
  const card = document.querySelector(id);

  if (!card) return;

  card.classList.remove("pulse");

  // Restart the animation.
  void card.offsetWidth;

  card.classList.add("pulse");
}

function renderGame(game) {
  if (!game) return;

  // ----- Journey -----

  const percent = game.max_level
    ? 100
    : Math.round((game.xp_into_level / game.xp_for_next) * 100);

  document.querySelector("#journey-level").textContent =
    "Level " + game.level + (game.max_level ? " (max)" : "") +
    " - " + game.xp + " XP";

  document.querySelector("#xp-fill").style.width =
    percent + "%";

  document
    .querySelector(".xp-bar")
    .setAttribute("aria-valuenow", String(percent));

  document.querySelector("#journey-detail").textContent =
    game.active_quest
      ? "Active quest: " + game.active_quest.title +
        " (" + game.active_quest.guild + ")"
      : game.quests_completed + " of " + game.quests_total +
        " quests completed.";

  // ----- Flower garden -----

  const grid = document.querySelector("#flower-grid");

  const collected = game.flowers.filter(
    flower => flower.count > 0
  ).length;

  document.querySelector("#flower-count").textContent =
    collected + " of " + game.flowers.length +
    " blooms collected";

  grid.replaceChildren();

  game.flowers.forEach(flower => {
    const slot = document.createElement("div");

    slot.className = "flower-slot";

    if (flower.count === 0) slot.classList.add("locked");
    if (flower.rarity === "rare" && flower.count > 0) {
      slot.classList.add("rare");
    }

    slot.title = flower.count > 0
      ? flower.name + " (" + flower.rarity + ") x" + flower.count
      : "Undiscovered bloom";

    slot.appendChild(createPixelIcon(flower.icon, 28));

    if (flower.count > 1) {
      const badge = document.createElement("span");

      badge.className = "slot-count";
      badge.textContent = "x" + flower.count;

      slot.appendChild(badge);
    }

    grid.appendChild(slot);
  });

  // ----- Inventory -----

  const list = document.querySelector("#item-list");

  list.replaceChildren();

  if (!game.items.length) {
    const empty = document.createElement("li");

    empty.className = "empty";
    empty.textContent =
      "Your bag is empty. Complete a quest to earn items.";

    list.appendChild(empty);

  } else {
    game.items.forEach(item => {
      const row = document.createElement("li");

      const name = document.createElement("span");
      name.textContent = item.name;

      const count = document.createElement("span");
      count.className = "item-count";
      count.textContent = "x" + item.count;

      row.append(createPixelIcon(item.icon, 22), name, count);

      list.appendChild(row);
    });
  }

  // ----- Highlight what changed -----

  if (lastGame) {
    if (game.xp !== lastGame.xp) pulseCard("#card-journey");

    const flowerTotal = list => list.reduce(
      (sum, flower) => sum + flower.count, 0
    );

    if (flowerTotal(game.flowers) !== flowerTotal(lastGame.flowers)) {
      pulseCard("#card-flowers");
    }

    const itemTotal = list => list.reduce(
      (sum, item) => sum + item.count, 0
    );

    if (itemTotal(game.items) !== itemTotal(lastGame.items)) {
      pulseCard("#card-inventory");
    }
  }

  lastGame = game;
}

// ==========================================
// SEND MESSAGE
// ==========================================

form.addEventListener("submit", async event => {
  event.preventDefault();

  const message = input.value.trim();

  if (!message || busy || !configured) return;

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

    displayToolStatus(result.tools);

    renderGame(result.game);

  } catch (error) {
    hideTyping();

    userRow.remove();

    if (!messages.children.length) {
      showWelcome();
    }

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

    if (
      !busy &&
      configured &&
      input.value.trim()
    ) {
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

    lastGame = null;

    renderGame((await request("/api/session")).game);

    hideTyping();

    input.value = "";

    showWelcome();

    const navItems =
      document.querySelectorAll(".nav-item");

    navItems.forEach((item, index) => {
      item.classList.toggle(
        "active",
        index === 0
      );

      item.setAttribute(
        "aria-pressed",
        String(index === 0)
      );
    });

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
// ==========================================

const navigationActions = [
  {
    prompt: "",
    notice: "Welcome to the Cafe Lounge."
  },
  {
    prompt:
      "Recommend a book from the Petal & Pixel library.",
    notice: "Welcome to the Book Corner."
  },
  {
    prompt: "Give me a quest!",
    notice: "Welcome to Adventure Quests."
  },
  {
    prompt:
      "Show my flower collection and tell me how to earn more blooms.",
    notice: "Welcome to the Flower Garden."
  },
  {
    prompt: "What is in my inventory?",
    notice: "Opening your inventory."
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

    button.title = "Open learning shortcut";

    button.setAttribute(
      "aria-pressed",
      String(item.classList.contains("active"))
    );

    button.append(...item.childNodes);

    item.replaceWith(button);

    button.addEventListener("click", () => {
      if (busy || !configured) return;

      const action = navigationActions[index];

      if (!action) return;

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
        fillPrompt(action.prompt);
      }

      input.focus();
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

    configured = Boolean(session.configured);

    renderGame(session.game);

    messages.replaceChildren();

    const history = Array.isArray(session.messages)
      ? session.messages
      : [];

    if (history.length) {
      history.forEach(message => {
        addMessage(
          message.role,
          message.content
        );
      });

      scrollToBottom();

    } else {
      showWelcome();
    }

    status.textContent = configured
      ? "Flora is ready."
      : "Add your project prompt and API key.";

    setBusy(false);

  } catch (error) {
    status.textContent =
      error.message + " Refresh to reconnect.";
  }
}

initialize();