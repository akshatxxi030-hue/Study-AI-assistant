from typing import TypedDict,List,Optional,Annotated,Literal
import operator
from CORE.schemas import Plan,EvidenceItem
from langchain_core.documents import Document

from typing import Annotated, List, Literal, Optional, TypedDict


def merge_sections(old: list[tuple[int, str]], new: list[tuple[int, str]]):
    merged = dict(old)
    merged.update(new)
    return list(merged.items())


class State(TypedDict):
    topic: str

    # Router and research memory
    needs_research: Literal[
        "direct_answer",
        "local_database",
        "web_search"
    ]

    rag_complexity: Literal[
        "simple",
        "complex"
    ]

    chat_mode: str

    queries: list[str]
    sub_queries: list[str]
    evidence: list[EvidenceItem]
    reranked_docs: list[Document]

    # Planning memory
    plan: Optional[Plan]

    # Work aggregator
    sections: Annotated[List[tuple[int, str]], merge_sections]

    # Evaluator
    docs: List[Document]
    final_answer: Optional[str]
    user_id: str

    # Refiner
    retrieval_quality: Literal["Good", "Poor"]
    reason: str
    refined_query: str
    user_choice: str
    refinement_attempts: int

    self_rag_quality: Literal["Good", "Poor"]
    failure_type: str
    self_rag_reason: str
    srag_attempts: int

    # Final output
    merged_md: str
    md_with_placeholders: str
    image_specs: List[dict]
    final: str
