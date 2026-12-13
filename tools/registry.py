"""Tool registry for Petal & Pixel."""

from dataclasses import dataclass
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict, Field

from tools.game import calculate_reward, check_answer, find_quest, view_progress
from tools.retrieval import search


# ==========================================
# ORIGINAL TOOL STRUCTURE
# ==========================================

@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    run: Callable

    def declaration(self, name):
        return {
            "name": name,
            "description": self.description,
            "parameters": self.inputs.model_json_schema(),
        }


# ==========================================
# RETRIEVAL INPUT VALIDATION
# ==========================================

class SearchInput(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    query: str = Field(
        min_length=1,
        max_length=500,
        description=(
            "A focused search query about educational "
            "topics, books, plants, study techniques, "
            "SDG 4, or Petal and Pixel game lore."
        )
    )


# ==========================================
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


# ==========================================
# REGISTER AVAILABLE TOOLS
# ==========================================

TOOLS: dict[str, Tool] = {

    "search_library": Tool(

        description=(
            "Search the Petal and Pixel knowledge base "
            "for educational information, book details, "
            "flowers, plants, learning strategies, "
            "SDG 4, and original fictional game lore. "
            "Returns relevant passages with source "
            "information. Use before answering questions "
            "about these topics. An empty result means "
            "no relevant library entry was found."
        ),

        inputs=SearchInput,

        run=search

    ),

    "find_quest": Tool(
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

}
