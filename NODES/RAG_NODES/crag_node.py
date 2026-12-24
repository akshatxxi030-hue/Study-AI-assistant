
from dotenv import load_dotenv
from CORE.state import State
from CORE.schemas import EvidenceItem,RetrievalEvaluation,RefinementDecision
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.types import interrupt 
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq
load_dotenv()


EVALUATOR_SYSTEM = """
You are a retrieval evaluator for a Corrective RAG system.

Given:
1. The user's question.
2. The retrieved documents.

Determine whether the retrieved documents are sufficient to answer the question.

Return:

- retrieval_quality:
    "good"
    "poor"

- reason:
    Explain briefly why.

Rules:
- good -> documents fully answer the question.
- poor -> documents are mostly irrelevant or insufficient.
"""

llm=ChatGroq(model="openai/gpt-oss-20b",max_tokens=3000,temperature=0)




async def evaluator_node(state:State) -> dict:
    evaluator_llm=llm.with_structured_output(RetrievalEvaluation,method="json_schema")

    
    retrieved_content = "\n\n".join(doc.page_content for doc in state["reranked_docs"])
    
    out=await evaluator_llm.ainvoke(
        [SystemMessage(content=EVALUATOR_SYSTEM),
            HumanMessage(content=f"Question:{state['topic']} Retrieved_chunk:{retrieved_content}"
                          ),
            ]
    )

    return {"retrieval_quality" :out.retrieval_quality,
            "reason":out.reason}

    


def route_after_eval(state:State) -> str:
    if state["retrieval_quality"]=="Poor":
        return "hitl_decision"
    else:
        return "orchestrator"
    


async def hitl_decision(state: State) -> dict:
    attempts = state.get("refinement_attempts", 0)
    MAX_ATTEMPTS = 2

    if attempts >= MAX_ATTEMPTS:
        return {"user_choice": "web_search"}

    choice = interrupt({"message": (
        "The retrieved documents are insufficient to answer your question. "
        "Would you like to retry with a refined query or search the web?"
    ),
    "options": ["refine", "web_search"]})

    update = {"user_choice": choice}
    if choice == "refine":
        update["refinement_attempts"] = attempts + 1
    return update


def route_after_hitl(state: State):

    choice = state["user_choice"]

    if choice == "refine":
        return "query_rewriter"

    elif choice == "web_search":
        return "research"

    return "research"