from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from agents.schemas import BrandRequirements
from agents.requirement_agent import extract_requirements
from agents.search_creator import search_creators
from agents.local_ranker import rank_creators


class CreatorState(TypedDict, total=False):

    user_prompt: str
    requirements: dict
    candidates: list
    recommendations: list
    error: str


def understand_requirements(state: CreatorState):

    requirements = extract_requirements(
        state["user_prompt"]
    )

    return {
        "requirements": requirements.model_dump(),
        "error": (
            "" if requirements.niches
            else "Please specify your target creator niche."
        )
    }


def retrieve_creators(state: CreatorState):

    requirements = BrandRequirements.model_validate(
        state["requirements"]
    )

    candidates = search_creators(
        requirements,
        limit=10000
    )

    candidates = [
        creator for creator in candidates
        if creator["has_contact_candidate"]
    ]

    return {"candidates": candidates}


def rank_candidates(state: CreatorState):

    requirements = BrandRequirements.model_validate(
        state["requirements"]
    )

    recommendations = rank_creators(
        state["user_prompt"],
        state["candidates"],
        top_k=requirements.creator_count or 5
    )

    return {
        "recommendations": recommendations
    }


def check_requirements(state: CreatorState):

    if state.get("error"):
        return "stop"

    return "search"


builder = StateGraph(CreatorState)

builder.add_node(
    "understand_requirements",
    understand_requirements
)

builder.add_node(
    "retrieve_creators",
    retrieve_creators
)

builder.add_node(
    "rank_candidates",
    rank_candidates
)

builder.add_edge(
    START,
    "understand_requirements"
)

builder.add_conditional_edges(
    "understand_requirements",
    check_requirements,
    {
        "stop": END,
        "search": "retrieve_creators"
    }
)

builder.add_edge(
    "retrieve_creators",
    "rank_candidates"
)

builder.add_edge(
    "rank_candidates",
    END
)

creator_graph = builder.compile()