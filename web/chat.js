// The browser sends messages to Python. Keep API keys on the server.
const form = document.querySelector("#chat");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");

function setBusy(busy) {
  reset.disabled = busy;
  send.disabled = busy;
}

function addMessage(role, message) {
  const row = document.createElement("article");
  row.className = role;
  // Plain text keeps user and model text from becoming executable HTML.
  row.textContent = (role === "user" ? "You: " : "🌷 Flora: ") + message;
  messages.append(row);
}

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) {
    throw new Error(typeof result.detail === "string" ? result.detail : "Check the request and try again.");
  }
  return result;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  setBusy(true);
  status.textContent = "Waiting for a reply…";
  try {
    const result = await request("/api/chat", { message });
    addMessage("user", message);
    addMessage("assistant", result.answer);
    input.value = "";
    // TODO: Adjust this line if your demo needs a different way to show tool use.
    status.textContent = result.tools.length ? "Tools requested: " + result.tools.join(", ") : "Reply received.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

reset.addEventListener("click", async () => {
  setBusy(true);
  try {
    await request("/api/reset", {});
    messages.replaceChildren();
    input.value = "";
    status.textContent = "New conversation started.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

request("/api/session").then((session) => {
  for (const message of session.messages) addMessage(message.role, message.content);
  status.textContent = session.configured ? "Ready" : "Add your project prompt and API key to begin.";
  setBusy(false);
}).catch((error) => {
  status.textContent = error.message + " Refresh the page to reconnect.";
});
// ========================================
// PETAL & PIXEL - PIXEL ART ICONS
// ========================================

// Artwork by SerenityOS contributors.
// BSD 2-Clause License.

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
  "✿": "1F338",
  "✨": "2728"
};

function applyPixelIcons() {
  const elements = document.querySelectorAll(
    ".brand-icon, .flora-avatar, .nav-item, " +
    ".garden-note span, .progress-card span, #send"
  );

  elements.forEach(element => {
    Array.from(element.childNodes).forEach(node => {
      if (node.nodeType !== Node.TEXT_NODE) return;

      const fragment = document.createDocumentFragment();

      for (const character of node.textContent) {
        if (pixelIcons[character]) {
          const image = document.createElement("img");

          image.src =
            pixelBase +
            "U%2B" +
            pixelIcons[character] +
            ".png";

          image.className = "pixel-icon";
          image.alt = "";

          image.onerror = () => {
            image.replaceWith(
              document.createTextNode(character)
            );
          };

          fragment.appendChild(image);
        } else {
          fragment.appendChild(
            document.createTextNode(character)
          );
        }
      }

      node.replaceWith(fragment);
    });
  });
}

if (document.readyState === "loading") {
  document.addEventListener(
    "DOMContentLoaded",
    applyPixelIcons
  );
} else {
  applyPixelIcons();
}