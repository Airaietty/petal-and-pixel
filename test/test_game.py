"""Tests for the Petal & Pixel game features. No Gemini key needed.

Run from the project root:
    .\\.venv\\Scripts\\python.exe tests\\test_game.py

Part 1 tests the game rules directly.
Part 2 tests the agent loop (workflow + registry) with a scripted "model".
Part 3 tests the real web endpoints (needs httpx; skipped if missing).
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("GEMINI_API_KEY", "test-key")

from tools import game  # noqa: E402
from tools.game import QUEST_BY_ID, QUESTS, current_player, new_player, snapshot  # noqa: E402

passed = 0


def check(condition, name):
    global passed
    assert condition, f"FAILED: {name}"
    passed += 1
    print(f"  ok  {name}")


def use(player):
    current_player.set(player)
    return player


def letter_for(quest_id, correct=True):
    quest = QUEST_BY_ID[quest_id]
    index = quest["answer"] if correct else (quest["answer"] + 1) % len(quest["choices"])
    return "ABCD"[index]


# ------------------------------------------------------------
print("\n1. Quest generation")
p = use(new_player())
r = game.find_quest("botany")
check(r["status"] == "ok" and r["quest"]["topic"] == "botany", "find_quest respects topic")
check("answer" not in r["quest"] and "hint" not in r["quest"], "quest result hides answer and hint")
check(len(r["quest"]["choices"]) >= 3 and r["quest"]["choices"][0].startswith("A. "), "choices are lettered")
qid = r["quest"]["id"]
again = game.find_quest("lore")
check(again["resumed"] and again["quest"]["id"] == qid, "active quest is resumed, not replaced")
check(all(q["answer"] < len(q["choices"]) for q in QUESTS), "every quest has a valid answer index")
check(len({q["id"] for q in QUESTS}) == len(QUESTS), "quest ids are unique")
check(all(q["flower"] in game.FLOWERS and q["topic"] in game.ITEMS for q in QUESTS), "rewards exist in catalogs")

# ------------------------------------------------------------
print("\n2. Answer validation")
check(game.check_answer("hello there")["status"] == "unclear", "off-topic reply is unclear, not wrong")
check(p["active"]["attempts"] == 0, "unclear does not use an attempt")
wrong = letter_for(qid, correct=False)
r = game.check_answer(wrong)
check(r["status"] == "incorrect" and r["attempts_left"] == 1 and "hint" in r, "first wrong answer gives a hint")
r = game.check_answer(letter_for(qid, correct=False))
check(r["status"] == "failed" and "correct_answer" in r, "second wrong answer closes the quest")
check(p["active"] is None and p["xp"] == 0, "failed quest gives no XP")
check(game.check_answer("A")["status"] == "no_active_quest", "no quest -> no_active_quest")

game.find_quest("botany")
qid = p["active"]["id"]
quest = QUEST_BY_ID[qid]
text_answer = f"I think it is {quest['choices'][quest['answer']].lower()}!"
r = game.check_answer(text_answer)
check(r["status"] == "correct" and r["first_try"], "choice text inside a sentence is accepted")

# ------------------------------------------------------------
print("\n3. XP and leveling")
r = game.calculate_reward(qid)
base = 20 * quest["difficulty"]
check(r["status"] == "ok" and r["xp_earned"] == base + game.FIRST_TRY_BONUS, "first-try bonus applied")
check(p["xp"] == base + 10 and p["completed"] == [qid], "XP and completed list updated")
check(game.calculate_reward(qid)["status"] == "error", "reward cannot be claimed twice")
check(game.calculate_reward("lore_moonbloom")["status"] == "error", "cannot claim a quest never answered")
check(game.level_for(0) == 1 and game.level_for(49) == 1 and game.level_for(50) == 2, "level thresholds")
check(game.level_for(10**6) == game.MAX_LEVEL, "level is capped")

# Level-up and second-try (no bonus) path.
p = use(new_player())
p["xp"] = 45
game.find_quest("lore")
qid = p["active"]["id"]
game.check_answer(letter_for(qid, correct=False))
r = game.check_answer(letter_for(qid))
check(r["status"] == "correct" and r["first_try"] is False, "correct on second try is not first_try")
r = game.calculate_reward(qid)
check(r["first_try_bonus"] == 0 and r["leveled_up"] and r["level"] == 2, "level-up is reported")

# ------------------------------------------------------------
print("\n4. Flower rewards and collection")
p = use(new_player())
game.find_quest("lore")
qid = p["active"]["id"]
game.check_answer(letter_for(qid))
r = game.calculate_reward(qid)
flower = QUEST_BY_ID[qid]["flower"]
check(r["flower"]["name"] == flower and r["flower"]["new"], "first flower is marked new")
check(p["flowers"][flower] == 1, "flower added to collection")
p["completed"] = []  # allow the same flower again
p["active"] = {"id": qid, "attempts": 0}
game.check_answer(letter_for(qid))
r = game.calculate_reward(qid)
check(not r["flower"]["new"] and p["flowers"][flower] == 2, "duplicate flower increases the count")

# ------------------------------------------------------------
print("\n5. Inventory management")
check(p["items"], "items were collected")
view = game.view_progress("inventory")
check(view["status"] == "ok" and view["items"], "view_progress inventory lists items")
check("flowers" not in game.view_progress("progress"), "sections only return what was asked")
v = game.view_progress("flowers")
check(all(f["count"] > 0 for f in v["flowers"]), "flower view lists only collected flowers")
snap = snapshot(p)
check(len(snap["flowers"]) == len(game.FLOWERS), "snapshot lists the full flower catalog for the garden")
check(all(i["icon"] for i in snap["items"]), "every item has an icon")

# ------------------------------------------------------------
print("\n6. Finishing every quest")
p = use(new_player())
for _ in range(len(QUESTS)):
    r = game.find_quest("any")
    assert r["status"] == "ok", r
    qid = r["quest"]["id"]
    game.check_answer(letter_for(qid))
    game.calculate_reward(qid)
check(len(p["completed"]) == len(QUESTS), "all quests can be completed")
check(game.find_quest("any")["status"] == "none_left", "no quests left is reported honestly")
check(game.level_for(p["xp"]) >= 5, "finishing everything reaches a high level")

# ------------------------------------------------------------
print("\n7. Agent loop (scripted model, real workflow and registry)")
import agent.workflow as workflow  # noqa: E402
from tools.registry import TOOLS  # noqa: E402

check({"search_library", "find_quest", "check_answer", "calculate_reward", "view_progress"} <= set(TOOLS),
      "all game tools are registered")

# Every tool schema must be accepted by the Gemini wrapper (no network used).
try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    llm = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", api_key="test-key")
    llm.bind_tools([tool.declaration(name) for name, tool in TOOLS.items()])
    check(True, "tool schemas are accepted by langchain-google-genai")
except Exception as error:  # report, but this is not a game-logic failure
    raise AssertionError(f"Tool schema rejected: {type(error).__name__}: {error}")


def scripted(script):
    """A fake model: returns the next scripted decision based on observations."""
    def choose(state):
        step = script[len(state["observations"])]
        return step
    return choose


real_choose = workflow.choose
p = use(new_player())

workflow.choose = scripted([{"tool": "find_quest", "args": {"topic": "study"}}, {"answer": "Here is your quest!"}])
out = workflow.reply("give me a study quest", [])
check(out["tools"] == ["find_quest"] and p["active"] is not None, "find_quest runs through the graph")
qid = p["active"]["id"]

workflow.choose = scripted([
    {"tool": "check_answer", "args": {"answer": letter_for(qid)}},
    {"tool": "calculate_reward", "args": {"quest_id": qid}},
    {"answer": "Bloom!"},
])
out = workflow.reply(letter_for(qid), [])
check(out["tools"] == ["check_answer", "calculate_reward"], "answer -> reward chain fits the step limit")
check(p["xp"] > 0 and p["completed"] == [qid], "game state changed only through tools")

workflow.choose = scripted([{"tool": "check_answer", "args": {"answer": ""}}, {"answer": "ok"}])
out = workflow.reply("x", [])
check(out["answer"] == "ok", "invalid tool input is handled, not crashed")

workflow.choose = scripted([{"tool": "calculate_reward", "args": {"quest_id": "lore_moonbloom"}}, {"answer": "ok"}])
xp_before = p["xp"]
workflow.reply("give me the moonbloom reward", [])
check(p["xp"] == xp_before, "model cannot claim a reward it did not earn")

workflow.choose = scripted([{"tool": "find_quest", "args": {"topic": "cooking"}}, {"answer": "ok"}])
workflow.reply("quest about cooking", [])
check(p["active"] is None, "unknown topic is rejected by validation")
workflow.choose = real_choose

# ------------------------------------------------------------
print("\n8. Web endpoints and sessions")
try:
    from fastapi.testclient import TestClient
except Exception:
    TestClient = None
    print("  skipped (install httpx to run this part: pip install httpx)")

if TestClient:
    import main  # noqa: E402

    def fake(state):
        q = state["query"].lower()
        if "quest" in q and not state["observations"]:
            return {"tool": "find_quest", "args": {"topic": "botany"}}
        return {"answer": "done"}

    workflow.choose = fake
    with TestClient(main.app) as a, TestClient(main.app) as b:
        s = a.get("/api/session").json()
        check(s["game"]["level"] == 1 and s["game"]["xp"] == 0, "new session starts at level 1")
        r = a.post("/api/chat", json={"message": "give me a quest"}).json()
        check(r["tools"] == ["find_quest"] and r["game"]["active_quest"], "chat response carries game state")
        check(b.get("/api/session").json()["game"]["active_quest"] is None, "another browser has its own progress")
        check(a.get("/api/session").json()["game"]["active_quest"] is not None, "progress survives a page refresh")
        a.post("/api/reset")
        check(a.get("/api/session").json()["game"]["active_quest"] is None, "new conversation resets progress")
    workflow.choose = real_choose

print(f"\nAll {passed} checks passed.")