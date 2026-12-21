from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from CORE.state import State
from langchain_core.messages import SystemMessage, HumanMessage
from CORE.schemas import QueryPlan

load_dotenv()

query_planner=""" Break the following complex question into 2-3 sub-questions:

Question: {topic}

Sub-questions:
 """


llm=ChatOpenAI(model="gpt-6-luna", max_tokens=3000)

async def sub_query(state:State) -> dict:
    query_llm= llm.with_structured_output(QueryPlan)

    out = await query_llm.ainvoke([
        SystemMessage(content=query_planner),
        HumanMessage(content=state["topic"])
    ])

    return {"sub_queries":out.sub_queries}
