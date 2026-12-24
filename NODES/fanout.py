import os
from typing import List
from CORE.state import State
from CORE.schemas import EvidenceItem,EvidencePack,RouterDecision,Plan,Task
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.types import Send
from CORE.state import State
from langchain_openai import ChatOpenAI

load_dotenv()

llm=ChatOpenAI(model="gpt-6-luna", max_tokens=3000)





from langgraph.types import Send

from langgraph.types import Send

from langgraph.types import Send

from langgraph.types import Send

def fanout_to_workers(state: State):
    plan = state.get("plan")
    evidence = state.get("evidence", [])

    if not plan or not plan.tasks:
        return []

    serialized_plan = plan.model_dump()
    all_titles = [t.title for t in plan.tasks]
    dumped_evidence = [e.model_dump(exclude={"image_url"}) for e in evidence]

    sends = []
    for task in plan.tasks:
        keywords = {
            w.lower()
            for text in [task.title, task.goal, *task.bullets]
            for w in text.split()
            if len(w) > 4
        }

        ranked = sorted(
            dumped_evidence,
            key=lambda item: sum(
                1 for kw in keywords
                if kw in f"{item['title']} {item['content']}".lower()
            ),
            reverse=True,
        )

        payload = {
            "task": task.model_dump(),
            "plan": serialized_plan,
            "other_sections": [t for t in all_titles if t != task.title],
            "evidence": ranked[:4],
        }
        sends.append(Send("worker", payload))

    return sends
