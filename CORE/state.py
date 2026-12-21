from typing import TypedDict,List,Optional,Annotated,Literal
import operator
from CORE.schemas import Plan,EvidenceItem
from langchain_core.documents import Document

class State(TypedDict):
    
    topic:str

    # Router and research memory
    needs_research:Literal["direct_answer","web_search","local_database"]
    queries:list[str]
    sub_queries:list[str]
    evidence: Annotated[list[EvidenceItem], operator.add]

    reranked_docs: list[Document]

    # Planning memory

    plan:Optional[Plan]

    # Work aggregator

    sections: Annotated[List[tuple[int, str]], operator.add]

    # Evaluator

    docs:List[Document]

    final_answer: Optional[str]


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

    merged_md:str
    md_with_placeholders: str
    image_specs: List[dict]
    final: str




