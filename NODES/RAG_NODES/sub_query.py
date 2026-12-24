from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from CORE.state import State
from langchain_core.messages import SystemMessage, HumanMessage
from CORE.schemas import QueryPlan
from langchain_groq import ChatGroq
load_dotenv()

query_planner=""" Break the following complex question into 2-3 sub-questions:

Question: {topic}

Sub-questions:
 """


llm=ChatGroq(model="openai/gpt-oss-20b",temperature=0)

async def sub_query(state:State) -> dict:
    query_llm= llm.with_structured_output(QueryPlan,method="json_schema")

    out = await query_llm.ainvoke([
        SystemMessage(content=query_planner),
        HumanMessage(content=state["topic"])
    ])

    return {"sub_queries":out.sub_queries}
