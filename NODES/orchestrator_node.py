import os
from typing import List
from CORE.state import State
from CORE.schemas import EvidenceItem,EvidencePack,RouterDecision,Plan
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

load_dotenv()

llm=ChatOpenAI(model="gpt-6-luna", max_tokens=3000,reasoning_effort="none")




ORCHESTRATOR_SYSTEM = """You are the Master Curriculum Architect for an Advanced Biology Study AI.

Your job is to read a complex biological topic and the verified Evidence provided to you, and break it down into a highly structured, step-by-step Study Guide.

You will output a strict Plan containing EXACTLY TWO distinct Tasks. Do not create more than two.

RULES FOR PLANNING:
1. Logical Flow & No Overlap: Structure tasks in logical order (e.g., Task 1: Definition & Core Purpose, Task 2: Recognition & Signal Transduction, Task 3: Sensor Categories A, Task 4: Sensor Categories B & Limitations). Assign each concept and example to exactly one task so later tasks do not repeat earlier definitions.
2. Evidence-Based: Only create tasks that can be answered directly from the provided Evidence. Do not create a task for a sub-topic with no supporting evidence.
3. Specificity: Give each Task a specific goal (e.g., "Explain how the Cas9 protein binds to DNA" instead of "Explain CRISPR").
4. Balanced Word Counts: Keep every task between 120 and 180 target_words (never above 200) and 2 to 4 bullets. If a core mechanism needs ~350–400 words, split it across two parallel tasks of ~175 words each so no single worker bottlenecks the run.
5. Tone: Keep the overall plan academic, precise, and accessible for a university student.
Your Plan will be handed to parallel worker agents that run simultaneously. Balanced, non-overlapping tasks keep the report fast and free of repetition.
"""


async def orchestrator_node(state:State) -> dict:
    planner=llm.with_structured_output(Plan)
    evidence=state.get("evidence",[])

    plan=await planner.ainvoke(
        [
            SystemMessage(content=ORCHESTRATOR_SYSTEM),
            HumanMessage(content=
                         f"Topic:{state['topic']}\n"
                         f"Evidence:\n{[e.model_dump() for e in evidence][:16]}"
                        )
        ]
    )

    return {"plan":plan}
