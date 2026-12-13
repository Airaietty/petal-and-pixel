r"""Add the Petal & Pixel game features to the existing project.

This does NOT replace your files. It only inserts the game lines into:
registry.py, memory.py, main.py, prompt.py, index.html, chat.js, style.css

Before you run it, make sure tools/game.py is already in the tools folder.

Run from the project root (the folder with main.py):
    .\.venv\Scripts\python.exe apply_game_patch.py

Safe to run twice: files that are already patched are skipped. Originals are
copied to _backup_before_game/ first.
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
BACKUP = ROOT / "_backup_before_game"

# ------------------------------------------------------------
# Text added by the patch
# ------------------------------------------------------------

REG_INPUTS = r'''# ==========================================
# GAME INPUT VALIDATION
# ==========================================

class FindQuestInput(BaseModel):

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    topic: Literal["any", "botany", "books", "study", "sdg4", "lore"] = Field(
        description=(
            "Quest topic. Use any when the user does not pick one. "
            "botany = plants and flowers, books = the library books, "
            "study = study techniques, sdg4 = quality education, "
            "lore = the fictional Petal and Pixel world."
        )
    )


class CheckAnswerInput(BaseModel):

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    answer: str = Field(
        min_length=1,
        max_length=300,
        description="The user's answer to the active quest, copied from their message."
    )


class RewardInput(BaseModel):

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    quest_id: str = Field(
        min_length=1,
        max_length=60,
        description="The quest_id returned by check_answer for a correct answer."
    )


class ProgressInput(BaseModel):

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    section: Literal["all", "progress", "flowers", "inventory"] = Field(
        description=(
            "What to show: progress = level, XP, and quests, "
            "flowers = the flower collection, inventory = collected items, "
            "all = everything."
        )
    )


'''

REG_TOOLS = r'''    "find_quest": Tool(
        description=(
            "Start an educational multiple-choice quest for the user. "
            "Use when the user asks for a quest, challenge, or quiz. "
            "Returns the quest with its choices. If a quest is already "
            "active, it returns that same quest again."
        ),
        inputs=FindQuestInput,
        run=find_quest
    ),

    "check_answer": Tool(
        description=(
            "Check the user's answer to the active quest. Use when the user "
            "replies to a quest question, for example with A, B, C, D or the "
            "choice text. Never judge quest answers yourself."
        ),
        inputs=CheckAnswerInput,
        run=check_answer
    ),

    "calculate_reward": Tool(
        description=(
            "Claim the XP, flower, and item for a quest after check_answer "
            "returned status correct. Needs the quest_id from check_answer."
        ),
        inputs=RewardInput,
        run=calculate_reward
    ),

    "view_progress": Tool(
        description=(
            "Show the user's level, XP, quests completed, flower collection, "
            "or inventory. Use when the user asks about their progress, "
            "flowers, or items."
        ),
        inputs=ProgressInput,
        run=view_progress
    ),

'''

PROMPT_BLOCK = r'''Game tools (use only these, and only when they fit):

- find_quest: start a quest. Choose the topic from the
  request (botany, books, study, sdg4, lore) or use any.
- check_answer: validate the user's reply to a quest.
- calculate_reward: claim the reward after a correct answer.
- view_progress: show level, XP, flowers, or inventory.

Quest flow:

1. When the user wants a quest, challenge, or quiz, call
   find_quest. Then show the title, the guild, the question,
   and every choice exactly as returned, and ask for an answer.
2. When the user replies to the quest, call check_answer with
   their reply. Never judge quest answers yourself. Never
   reveal the correct answer before the tool does.
3. If the status is correct, call calculate_reward with the
   quest_id, then celebrate. Report only the XP, level, flower,
   and item that the result confirms, and share the explanation.
4. If the status is incorrect, encourage the user, give the
   hint, and let them try again.
5. If the status is failed, kindly share the correct answer
   and explanation, and offer a new quest.
6. If the status is unclear, ask the user to answer with A, B,
   C, or D.
7. If the status is no_active_quest, offer to start a quest.

For questions about level, XP, flowers, items, or inventory,
call view_progress. If it shows nothing yet, say so honestly
and invite the user to try a quest.

If the user asks an unrelated question during a quest, answer
it. The quest stays active until it is answered.

Quest questions about Petal & Pixel lore are fictional. Say so
when you explain them.

Ask for missing information when required.

Never invent completed quests, inventory items,
XP, levels, flowers, or rewards.

Only report successful actions confirmed by tool results.

'''

CARDS = r'''        <div class="progress-card" id="card-journey">
          <span>🎮</span>
          <h3>Your Journey</h3>
          <p id="journey-level">Level 1 - 0 XP</p>
          <div class="xp-bar" role="progressbar" aria-label="XP toward next level"
               aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
            <div class="xp-fill" id="xp-fill"></div>
          </div>
          <p id="journey-detail">Ask Flora for a quest to begin.</p>
        </div>

        <div class="progress-card" id="card-flowers">
          <span>🌷</span>
          <h3>Flower Collection</h3>
          <p id="flower-count">0 of 8 blooms collected</p>
          <div class="flower-grid" id="flower-grid"></div>
        </div>

        <div class="progress-card" id="card-inventory">
          <span>🎒</span>
          <h3>Inventory</h3>
          <ul class="item-list" id="item-list">
            <li class="empty">Your bag is empty. Complete a quest to earn items.</li>
          </ul>
        </div>

'''

GAME_JS = r'''// ==========================================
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

'''

CSS_BLOCK = r'''/* ==========================================
   GAME PANELS (quests, flowers, inventory)
   ========================================== */

.xp-bar {
  height: 12px;
  margin: 8px 0;
  background: #19171b;
  border: 1px solid #873541;
  border-radius: 4px;
  overflow: hidden;
}

.xp-fill {
  height: 100%;
  width: 0;
  background: linear-gradient(90deg, var(--red-light), var(--pink-strong));
  transition: width 0.5s ease;
}

.flower-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
  margin-top: 10px;
}

.flower-slot {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  aspect-ratio: 1;
  background: rgba(0, 0, 0, 0.25);
  border: 1px solid #6d845d;
  border-radius: 6px;
}

.flower-slot.locked img,
.flower-slot.locked .slot-text {
  filter: grayscale(1) brightness(0.35);
  opacity: 0.6;
}

.flower-slot.rare {
  border-color: var(--pink-strong);
  box-shadow: 0 0 6px rgba(213, 139, 169, 0.6);
}

.flower-slot .slot-count {
  position: absolute;
  right: 3px;
  bottom: 1px;
  font-size: 10px;
  font-weight: bold;
  color: var(--cream);
}

.item-list {
  margin: 10px 0 0;
  padding: 0;
  list-style: none;
}

.item-list li {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  font-size: 13px;
  color: var(--pink-light);
}

.item-list li.empty {
  font-size: 12px;
  font-style: italic;
  color: #b9a3b0;
}

.item-list .item-count {
  margin-left: auto;
  font-weight: bold;
}

.progress-card.pulse {
  animation: card-pulse 0.9s ease;
}

@keyframes card-pulse {
  0%, 100% { box-shadow: 3px 3px 0 #100e11; }
  40% { box-shadow: 0 0 14px 2px var(--pink-strong); }
}

@media (prefers-reduced-motion: reduce) {
  .xp-fill { transition: none; }
  .progress-card.pulse { animation: none; }
}
'''


class Skip(Exception):
    """The file already has the game code."""


class Missing(Exception):
    """A spot to insert at was not found."""


def replace_once(text, old, new, label):
    if old not in text:
        raise Missing(label)
    return text.replace(old, new, 1)


# ------------------------------------------------------------
# One function per file. Each takes the text and returns new text.
# ------------------------------------------------------------

def patch_registry(s):
    if "find_quest" in s:
        raise Skip
    s = replace_once(s, "from typing import Callable\n",
                     "from typing import Callable, Literal\n", "typing import in registry.py")
    s = replace_once(s, "from tools.retrieval import search\n",
                     "from tools.game import calculate_reward, check_answer, find_quest, view_progress\n"
                     "from tools.retrieval import search\n", "retrieval import in registry.py")
    marker = "# ==========================================\n# REGISTER AVAILABLE TOOLS"
    s = replace_once(s, marker, REG_INPUTS + marker, "REGISTER AVAILABLE TOOLS heading in registry.py")
    # Put the game tools at the end of the TOOLS dict (before its closing brace).
    end = s.rstrip().rfind("}")
    if end == -1:
        raise Missing("end of TOOLS in registry.py")
    head = s[:end]
    # Remove the placeholder comment, if it is still there.
    lines = [ln for ln in head.split("\n")
             if "gaming tools will be added" not in ln and "during project integration" not in ln]
    head = "\n".join(lines).rstrip() + "\n\n"
    return head + REG_TOOLS + "}\n"


def patch_memory(s):
    if "new_player" in s:
        raise Skip
    s = replace_once(s, "from time import monotonic\n",
                     "from time import monotonic\n\nfrom tools.game import new_player\n",
                     "monotonic import in memory.py")
    s = replace_once(s, "    lock: Lock = field(default_factory=Lock)\n",
                     "    lock: Lock = field(default_factory=Lock)\n"
                     "    player: dict = field(default_factory=new_player)  # quests, XP, flowers, items\n",
                     "lock field in memory.py")
    return s


def patch_main(s):
    if "current_player" in s:
        raise Skip
    s = replace_once(s, "from agent.workflow import reply\n",
                     "from agent.workflow import reply\nfrom tools.game import current_player, snapshot\n",
                     "workflow import in main.py")
    s = replace_once(
        s, 'return {"configured": configured, "messages": list(conversation.messages)}',
        'return {"configured": configured, "messages": list(conversation.messages),\n'
        '                "game": snapshot(conversation.player)}', "session return in main.py")
    s = replace_once(
        s,
        "    try:\n"
        "        result = reply(body.message, list(conversation.messages))\n"
        "        conversation.remember(body.message, result[\"answer\"])\n"
        "        return result\n"
        "    finally:\n"
        "        conversation.lock.release()",
        "    marker = current_player.set(conversation.player)  # lets game tools find this player\n"
        "    try:\n"
        "        result = reply(body.message, list(conversation.messages))\n"
        "        conversation.remember(body.message, result[\"answer\"])\n"
        "        result[\"game\"] = snapshot(conversation.player)\n"
        "        return result\n"
        "    finally:\n"
        "        current_player.reset(marker)\n"
        "        conversation.lock.release()", "chat endpoint in main.py")
    return s


def patch_prompt(s):
    if "find_quest: start a quest" in s:
        raise Skip
    start = s.find("When registered and available:")
    end = s.find("# CONVERSATION MEMORY")
    if start == -1 or end == -1:
        raise Missing("GAME EXPERIENCE section in prompt.py")
    s = s[:start] + PROMPT_BLOCK + s[end:]
    return s.replace("The intended gaming features include quests,", "The gaming features include quests,")


def patch_index(s):
    if "card-journey" in s:
        raise Skip
    start = s.find('        <div class="progress-card">\n          <span>🎮</span>')
    if start == -1:
        raise Missing("Your Journey card in index.html")
    end = s.find("      </aside>", start)
    if end == -1:
        raise Missing("end of the progress panel in index.html")
    return s[:start] + CARDS + s[end:]


def patch_chat(s):
    if "renderGame" in s:
        raise Skip
    marker = "// ==========================================\n// SEND MESSAGE\n"
    s = replace_once(s, marker, GAME_JS + marker, "SEND MESSAGE section in chat.js")
    s = replace_once(
        s, "    displayToolStatus(result.tools);\n",
        "    displayToolStatus(result.tools);\n\n    renderGame(result.game);\n",
        "displayToolStatus call in chat.js")
    s = replace_once(s, '"Tools requested: " + names.join(", ")', '"Game tools used: " + names.join(", ")',
                     "tool status text in chat.js")
    s = replace_once(
        s, '    await request("/api/reset", {});\n',
        '    await request("/api/reset", {});\n\n    lastGame = null;\n\n'
        '    renderGame((await request("/api/session")).game);\n', "reset handler in chat.js")
    s = replace_once(s, "    configured = Boolean(session.configured);\n",
                     "    configured = Boolean(session.configured);\n\n    renderGame(session.game);\n",
                     "session handling in chat.js")
    # Sidebar shortcuts: quests, flower garden, inventory.
    s = replace_once(
        s,
        'prompt:\n      "What educational quests can I try? Tell me if the quest tools are not available yet.",',
        'prompt: "Give me a quest!",', "quest shortcut in chat.js")
    s = replace_once(
        s,
        'prompt:\n      "Teach me an interesting fact about flowers from the library.",',
        'prompt:\n      "Show my flower collection and tell me how to earn more blooms.",',
        "flower garden shortcut in chat.js")
    s = replace_once(
        s,
        '    prompt: "",\n    notice:\n      "Inventory will become available when the reward system is connected."',
        '    prompt: "What is in my inventory?",\n    notice: "Opening your inventory."',
        "inventory shortcut in chat.js")
    s = replace_once(s, "      if (index !== 4) {\n        input.focus();\n      }", "      input.focus();",
                     "focus handling in chat.js")
    return s


def patch_css(s):
    if "GAME PANELS" in s:
        raise Skip
    return s.rstrip("\n") + "\n\n" + CSS_BLOCK


FILES = [
    ("tools/registry.py", patch_registry),
    ("agent/memory.py", patch_memory),
    ("main.py", patch_main),
    ("agent/prompt.py", patch_prompt),
    ("web/index.html", patch_index),
    ("web/chat.js", patch_chat),
    ("web/style.css", patch_css),
]


def main():
    if not (ROOT / "main.py").exists():
        sys.exit(f"main.py not found in {ROOT}. Run this from the project root.")
    if not (ROOT / "tools" / "game.py").exists():
        sys.exit("tools/game.py is missing. Add it first, then run this again.")

    # Read and patch everything first, so a problem changes nothing.
    results = []
    for name, patcher in FILES:
        path = ROOT / name
        if not path.exists():
            results.append((name, "missing", None, None))
            continue
        raw = path.read_bytes().decode("utf-8")
        crlf = "\r\n" in raw
        try:
            new = patcher(raw.replace("\r\n", "\n"))
            results.append((name, "patched", new.replace("\n", "\r\n") if crlf else new, raw))
        except Skip:
            results.append((name, "already", None, None))
        except Missing as error:
            results.append((name, f"cannot find {error}", None, None))

    problems = [r for r in results if r[1] not in ("patched", "already")]
    if problems:
        for name, status, _, _ in results:
            print(f"  {name}: {status}")
        sys.exit("\nNothing was changed. Fix the line(s) above or send them to Claude.")

    for name, status, new, old in results:
        if status == "patched":
            backup = BACKUP / name
            if not backup.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(old.encode("utf-8"))
            (ROOT / name).write_bytes(new.encode("utf-8"))
        print(f"  {name}: {status}")
    print("\nDone. Restart the server and refresh the page with Ctrl+F5.")


main()