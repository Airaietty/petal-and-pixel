"""Tool registry for Petal & Pixel."""

from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field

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

    # Jave's gaming tools will be added here
    # during project integration.

}