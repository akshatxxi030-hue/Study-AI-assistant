from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from CORE.state import State
from langchain_core.messages import SystemMessage, HumanMessage
from CORE.schemas import QueryPlan

load_dotenv()

llm=ChatOpenAI(model="gpt-6-luna", max_tokens=3000)


REWRITE_SYSTEM = """The previous search queries did not retrieve useful documents.
Using the evaluator's feedback, write 2-3 NEW search queries that approach the
question differently: use alternative terminology, synonyms, or more specific
or more general phrasing. Do not repeat the previous queries."""

async def rewrite_query(state: State) -> dict:
    query_llm = llm.with_structured_output(QueryPlan)
    out = await query_llm.ainvoke([
        SystemMessage(content=REWRITE_SYSTEM),
        HumanMessage(content=(
            f"Question: {state['topic']}\n"
            f"Previous queries: {state.get('sub_queries')}\n"
            f"Why retrieval failed: {state.get('reason')}"
        )),
    ])
    return {"sub_queries": out.sub_queries}