"""Game logic for Petal & Pixel: quests, XP, levels, flowers, inventory.

The model never changes game state directly. It can only call the tools at the
bottom of this file, and each tool validates everything on the server.
"""

import random
import re
from contextvars import ContextVar

# ==========================================
# SETTINGS
# ==========================================

XP_PER_LEVEL = 50
MAX_LEVEL = 10
MAX_ATTEMPTS = 2        # wrong answers allowed before the quest closes
FIRST_TRY_BONUS = 10

# The player of the request being handled. main.py sets this before calling
# the workflow, so tools can reach the right browser session without the
# model ever seeing or choosing it.
current_player: ContextVar = ContextVar("current_player", default=None)

# ==========================================
# CATALOGS
# ==========================================

FLOWERS = {
    "Sunflower":        {"icon": "🌻", "rarity": "common"},
    "Daisy":            {"icon": "🌼", "rarity": "common"},
    "Tulip":            {"icon": "🌷", "rarity": "common"},
    "Cherry Blossom":   {"icon": "🌸", "rarity": "common"},
    "Lavender":         {"icon": "🌿", "rarity": "uncommon"},
    "Garden Bouquet":   {"icon": "💐", "rarity": "uncommon"},
    "Black Rose":       {"icon": "🌹", "rarity": "rare"},
    "Silver Moonbloom": {"icon": "✨", "rarity": "rare"},
}

# One keepsake item per quest topic.
ITEMS = {
    "botany": {"name": "Garden Seed",    "icon": "🌱"},
    "books":  {"name": "Storybook Page", "icon": "📖"},
    "study":  {"name": "Study Scroll",   "icon": "📚"},
    "sdg4":   {"name": "Learning Star",  "icon": "⭐"},
    "lore":   {"name": "Crimson Token",  "icon": "🪙"},
}

# Each quest has fixed choices. "answer" is the index of the correct choice
# (0 = A, 1 = B, ...). The model is never shown it.
QUESTS = [
    # ---- Botany (Matcha Guild) ----
    {"id": "bot_chlorophyll", "title": "The Green Helper", "guild": "Matcha Guild",
     "topic": "botany", "difficulty": 1, "flower": "Sunflower",
     "question": "Which substance helps plants absorb light energy for photosynthesis?",
     "choices": ["Pollen", "Chlorophyll", "Fruit", "Stigma"], "answer": 1,
     "hint": "It is the green pigment inside leaves.",
     "fact": "Chlorophyll helps plants absorb light energy (OpenStax Biology 2e, Section 8.1)."},
    {"id": "bot_oxygen", "title": "The Breath of Leaves", "guild": "Matcha Guild",
     "topic": "botany", "difficulty": 1, "flower": "Daisy",
     "question": "Which gas is released during oxygen-producing photosynthesis?",
     "choices": ["Methane", "Helium", "Nitrogen", "Oxygen"], "answer": 3,
     "hint": "Animals need this gas to breathe.",
     "fact": "Oxygen is released during oxygen-producing photosynthesis (OpenStax Biology 2e, Section 8.1)."},
    {"id": "bot_angiosperm", "title": "Seeds in Disguise", "guild": "Matcha Guild",
     "topic": "botany", "difficulty": 2, "flower": "Tulip",
     "question": "Angiosperms are flowering plants. Their seeds are enclosed within what?",
     "choices": ["Cones", "Roots", "Fruits", "Spores"], "answer": 2,
     "hint": "Think about an apple or a mango.",
     "fact": "Angiosperms produce seeds enclosed within fruits (OpenStax Biology 2e, Section 26.3)."},
    {"id": "bot_pollination", "title": "The Pollen Express", "guild": "Matcha Guild",
     "topic": "botany", "difficulty": 2, "flower": "Cherry Blossom",
     "question": "Pollination is the transfer of pollen to which part of a flower?",
     "choices": ["Stigma", "Root", "Stem", "Leaf"], "answer": 0,
     "hint": "It is part of the flower's reproductive structure.",
     "fact": "Pollination is the transfer of pollen to the stigma of a flower (OpenStax Biology 2e, Section 32.2)."},
    # ---- Books (Matcha Guild) ----
    {"id": "book_secret_garden", "title": "The Hidden Door", "guild": "Matcha Guild",
     "topic": "books", "difficulty": 1, "flower": "Lavender",
     "question": "Who wrote the novel The Secret Garden?",
     "choices": ["Jane Austen", "Lewis Carroll", "Frances Hodgson Burnett", "Mark Twain"], "answer": 2,
     "hint": "The novel was first published in 1911.",
     "fact": "The Secret Garden was written by Frances Hodgson Burnett (Project Gutenberg, Ebook 113)."},
    {"id": "book_alice_author", "title": "Down the Rabbit Hole", "guild": "Matcha Guild",
     "topic": "books", "difficulty": 1, "flower": "Lavender",
     "question": "Who wrote Alice's Adventures in Wonderland?",
     "choices": ["Lewis Carroll", "Frances Hodgson Burnett", "Charles Dickens", "Louisa May Alcott"], "answer": 0,
     "hint": "The novel came out in 1865.",
     "fact": "Alice's Adventures in Wonderland was written by Lewis Carroll (Project Gutenberg, Ebook 11)."},
    {"id": "book_alice_year", "title": "A Very Old Tea Party", "guild": "Matcha Guild",
     "topic": "books", "difficulty": 2, "flower": "Garden Bouquet",
     "question": "In which year was Alice's Adventures in Wonderland published?",
     "choices": ["1911", "1799", "1920", "1865"], "answer": 3,
     "hint": "It is older than The Secret Garden, which came out in 1911.",
     "fact": "Alice's Adventures in Wonderland is an 1865 novel (Project Gutenberg, Ebook 11)."},
    # ---- Study skills (Crimson Guild) ----
    {"id": "study_retrieval", "title": "The Memory Duel", "guild": "Crimson Guild",
     "topic": "study", "difficulty": 1, "flower": "Daisy",
     "question": "Which study technique means recalling information from memory instead of just rereading notes?",
     "choices": ["Rereading", "Retrieval practice", "Copying notes", "Cramming"], "answer": 1,
     "hint": "Flashcards and self-quizzing are examples.",
     "fact": "Retrieval practice means recalling information from memory (Cornell University Learning Strategies Center)."},
    {"id": "study_spaced", "title": "The Long Campaign", "guild": "Crimson Guild",
     "topic": "study", "difficulty": 2, "flower": "Garden Bouquet",
     "question": "Reviewing material across several sessions instead of all at once is called what?",
     "choices": ["Cramming", "Multitasking", "Rewriting", "Spaced practice"], "answer": 3,
     "hint": "The key idea is spreading study sessions over time.",
     "fact": "Spaced practice spreads review over multiple sessions and can improve long-term retention (Cornell University Learning Strategies Center)."},
    # ---- SDG 4 (Crimson Guild) ----
    {"id": "sdg_goal4", "title": "The Lantern of Learning", "guild": "Crimson Guild",
     "topic": "sdg4", "difficulty": 1, "flower": "Tulip",
     "question": "What does Sustainable Development Goal 4 promote?",
     "choices": ["Clean energy", "Quality education", "Zero hunger", "Climate action"], "answer": 1,
     "hint": "Petal & Pixel is a learning cafe, after all.",
     "fact": "SDG 4 promotes fair access to quality education (United Nations, sdgs.un.org/goals/goal4)."},
    {"id": "sdg_lifelong", "title": "Learning Never Ends", "guild": "Crimson Guild",
     "topic": "sdg4", "difficulty": 2, "flower": "Garden Bouquet",
     "question": "SDG 4 supports opportunities to continue learning throughout what?",
     "choices": ["One school year", "Childhood only", "Exam season", "Life"], "answer": 3,
     "hint": "The phrase is 'lifelong learning'.",
     "fact": "SDG 4 supports opportunities to keep learning throughout life (United Nations, sdgs.un.org/goals/goal4)."},
    # ---- Lore (fictional, not real-world fact) ----
    {"id": "lore_archive_where", "title": "Beneath the Cafe", "guild": "Crimson Guild",
     "topic": "lore", "difficulty": 2, "flower": "Cherry Blossom",
     "question": "In Petal & Pixel lore, where is the Crimson Archive hidden?",
     "choices": ["Inside a clock tower", "Beneath the Petal & Pixel Cafe", "On a mountain top", "Inside the Moonbloom Garden"], "answer": 1,
     "hint": "It is hidden below the home base of all adventurers.",
     "fact": "In the fictional lore, the Crimson Archive is a library hidden beneath the Petal & Pixel Cafe."},
    {"id": "lore_archive_mark", "title": "The Red Lantern", "guild": "Crimson Guild",
     "topic": "lore", "difficulty": 2, "flower": "Lavender",
     "question": "In Petal & Pixel lore, what marks the entrance of the Crimson Archive?",
     "choices": ["A golden gate", "A silver bell", "A red lantern and a black rose emblem", "A green door"], "answer": 2,
     "hint": "Think red light and a dark flower.",
     "fact": "In the fictional lore, the entrance is marked by a red lantern and a black rose emblem."},
    {"id": "lore_moonbloom", "title": "The Silver Petals", "guild": "Matcha Guild",
     "topic": "lore", "difficulty": 3, "flower": "Silver Moonbloom",
     "question": "In Petal & Pixel lore, which description matches the Silver Moonbloom?",
     "choices": ["Five golden petals and a green center", "Seven silver petals and a crimson center",
                 "Nine pink petals and a silver center", "Twelve white petals and a black center"], "answer": 1,
     "hint": "Silver on the outside, crimson in the middle.",
     "fact": "In the fictional lore, the Silver Moonbloom has seven silver petals and a crimson center."},
    {"id": "lore_guilds", "title": "Two Guilds, One World", "guild": "Crimson Guild",
     "topic": "lore", "difficulty": 3, "flower": "Black Rose",
     "question": "In Petal & Pixel lore, which statement about the guilds is correct?",
     "choices": ["The Matcha Guild represents courage and strategy; the Crimson Guild represents creativity",
                 "Both guilds represent courage, strategy, and determination",
                 "The Crimson Guild represents courage, strategy, and determination; the Matcha Guild represents creativity, curiosity, and growth",
                 "The Matcha Guild is more important than the Crimson Guild"], "answer": 2,
     "hint": "The two guilds are complementary, and both matter equally.",
     "fact": "In the fictional lore, the Crimson Guild stands for courage, strategy, and determination, and the Matcha Guild stands for creativity, curiosity, and growth."},
]

QUEST_BY_ID = {quest["id"]: quest for quest in QUESTS}
TOPICS = ["any", "botany", "books", "study", "sdg4", "lore"]
LETTERS = "ABCD"

# ==========================================
# PLAYER STATE
# ==========================================


def new_player():
    """A fresh player. One lives inside each browser conversation."""
    return {
        "xp": 0,
        "completed": [],     # ids of finished quests
        "active": None,      # {"id", "attempts"} while a quest is being answered
        "pending": None,     # {"id", "first_try"} correct, reward not yet claimed
        "flowers": {},       # flower name -> count
        "items": {},         # item name -> count
    }


def level_for(xp):
    return min(MAX_LEVEL, xp // XP_PER_LEVEL + 1)


def snapshot(player):
    """Small, JSON-safe summary used by the web page and by view_progress."""
    xp = player["xp"]
    level = level_for(xp)
    active = QUEST_BY_ID.get(player["active"]["id"]) if player["active"] else None
    return {
        "level": level,
        "xp": xp,
        "xp_into_level": 0 if level == MAX_LEVEL else xp % XP_PER_LEVEL,
        "xp_for_next": XP_PER_LEVEL,
        "max_level": level == MAX_LEVEL,
        "quests_completed": len(player["completed"]),
        "quests_total": len(QUESTS),
        "active_quest": {"title": active["title"], "guild": active["guild"]} if active else None,
        "flowers": [
            {"name": name, "icon": info["icon"], "rarity": info["rarity"],
             "count": player["flowers"].get(name, 0)}
            for name, info in FLOWERS.items()
        ],
        "items": [
            {"name": name, "icon": next(i["icon"] for i in ITEMS.values() if i["name"] == name),
             "count": count}
            for name, count in player["items"].items()
        ],
    }


def _player():
    player = current_player.get()
    if player is None:
        raise RuntimeError("No active player.")
    return player


def _norm(text):
    return " ".join(re.findall(r"\w+", str(text).casefold()))


# ==========================================
# TOOL FUNCTIONS (called through the registry)
# ==========================================


def find_quest(topic: str) -> dict:
    """Give the player a quest. Resumes the active quest if there is one."""
    player = _player()

    if player["pending"]:
        return {"status": "reward_waiting",
                "detail": "The last quest was answered correctly but its reward is not claimed yet.",
                "quest_id": player["pending"]["id"]}

    if player["active"]:
        quest = QUEST_BY_ID[player["active"]["id"]]
        resumed = True
    else:
        done = set(player["completed"])
        pool = [q for q in QUESTS if q["id"] not in done and topic in ("any", q["topic"])]
        if not pool:
            return {"status": "none_left",
                    "detail": "No new quests left for this topic. Try another topic."}
        easiest = min(q["difficulty"] for q in pool)
        quest = random.choice([q for q in pool if q["difficulty"] == easiest])
        player["active"] = {"id": quest["id"], "attempts": 0}
        resumed = False

    return {
        "status": "ok",
        "resumed": resumed,
        "quest": {
            "id": quest["id"],
            "title": quest["title"],
            "guild": quest["guild"],
            "topic": quest["topic"],
            "difficulty": quest["difficulty"],
            "question": quest["question"],
            "choices": [f"{LETTERS[i]}. {text}" for i, text in enumerate(quest["choices"])],
            "reward_preview": {"xp": 20 * quest["difficulty"], "flower": quest["flower"]},
        },
    }


def _pick_choice(quest, answer):
    """Return the chosen index, or None if the answer is not clearly one choice."""
    text = _norm(answer)
    # A bare letter such as "b", "B)", or "option c".
    bare = re.fullmatch(r"(?:option |choice |answer )?([a-d])", text)
    if bare:
        index = LETTERS.index(bare.group(1).upper())
        return index if index < len(quest["choices"]) else None
    # Otherwise the answer must mention exactly one choice.
    hits = [i for i, choice in enumerate(quest["choices"])
            if f" {_norm(choice)} " in f" {text} "]
    return hits[0] if len(hits) == 1 else None


def check_answer(answer: str) -> dict:
    """Validate the answer to the active quest. Does not give rewards."""
    player = _player()
    if player["pending"]:
        return {"status": "reward_waiting", "quest_id": player["pending"]["id"],
                "detail": "This quest is already answered correctly. Claim the reward."}
    if not player["active"]:
        return {"status": "no_active_quest",
                "detail": "There is no active quest. Offer to start one."}

    quest = QUEST_BY_ID[player["active"]["id"]]
    choice = _pick_choice(quest, answer)
    if choice is None:
        return {"status": "unclear",
                "detail": "The answer did not match exactly one choice. Ask the player to answer with A, B, C, or D."}

    if choice == quest["answer"]:
        first_try = player["active"]["attempts"] == 0
        player["pending"] = {"id": quest["id"], "first_try": first_try}
        player["active"] = None
        return {"status": "correct", "quest_id": quest["id"], "first_try": first_try,
                "explanation": quest["fact"],
                "next_step": "Call calculate_reward with this quest_id to claim the reward."}

    player["active"]["attempts"] += 1
    attempts = player["active"]["attempts"]
    if attempts >= MAX_ATTEMPTS:
        player["active"] = None
        return {"status": "failed", "quest_id": quest["id"],
                "correct_answer": f"{LETTERS[quest['answer']]}. {quest['choices'][quest['answer']]}",
                "explanation": quest["fact"],
                "detail": "No reward this time. Be kind and offer a new quest."}
    return {"status": "incorrect", "attempts_left": MAX_ATTEMPTS - attempts, "hint": quest["hint"]}


def calculate_reward(quest_id: str) -> dict:
    """Claim the reward for a quest that was answered correctly. Works once."""
    player = _player()
    pending = player["pending"]
    if not pending or pending["id"] != quest_id:
        return {"status": "error", "detail": "There is no unclaimed reward for that quest."}

    quest = QUEST_BY_ID[quest_id]
    base = 20 * quest["difficulty"]
    bonus = FIRST_TRY_BONUS if pending["first_try"] else 0
    old_level = level_for(player["xp"])
    player["xp"] += base + bonus
    new_level = level_for(player["xp"])

    flower = quest["flower"]
    is_new_flower = player["flowers"].get(flower, 0) == 0
    player["flowers"][flower] = player["flowers"].get(flower, 0) + 1

    item = ITEMS[quest["topic"]]["name"]
    player["items"][item] = player["items"].get(item, 0) + 1

    player["completed"].append(quest_id)
    player["pending"] = None

    return {
        "status": "ok",
        "xp_earned": base + bonus,
        "first_try_bonus": bonus,
        "total_xp": player["xp"],
        "level": new_level,
        "leveled_up": new_level > old_level,
        "flower": {"name": flower, "rarity": FLOWERS[flower]["rarity"], "new": is_new_flower},
        "item": item,
        "quests_completed": len(player["completed"]),
    }


def view_progress(section: str) -> dict:
    """Read-only view of the player's progress, flowers, and inventory."""
    data = snapshot(_player())
    parts = {
        "progress": ("level", "xp", "xp_into_level", "xp_for_next", "max_level",
                     "quests_completed", "quests_total", "active_quest"),
        "flowers": ("flowers",),
        "inventory": ("items",),
    }
    if section == "all":
        result = data
    else:
        result = {key: data[key] for key in parts[section]}
    if section in ("flowers", "all"):
        result["flowers"] = [f for f in data["flowers"] if f["count"] > 0]
        result["flower_types_total"] = len(FLOWERS)
    return {"status": "ok", **result}