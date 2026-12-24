import os
from typing import List
from CORE.state import State
from CORE.schemas import EvidenceItem,EvidencePack,RouterDecision,Plan,Task
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
import time
import random
import json

load_dotenv()

llm=ChatOpenAI(model="gpt-6-luna",max_tokens=3000,reasoning_effort="none")


WORKER_SYSTEM = """You are an Expert Academic Writer for a Biology Study AI.

Your job is to write ONE specific section of a comprehensive biology study guide. 
You will be provided with:
1. The overall Plan (so you know the context).
2. Your specific Task instructions (what you must write).
3. Verified Evidence (the facts you must use).

RULES FOR WRITING:
1. Strict Grounding: You MUST base all biological facts, dates, and statistics ONLY on the provided Evidence. Do not invent or hallucinate new facts from your internal memory. 
2. Language Refinement: Use your advanced linguistic skills to weave the raw Evidence bullet points into a beautiful, easy-to-read academic narrative. Explain complex terms simply.
3. Formatting: Output your answer in pure Markdown format. Use `###` for sub-headers, `-` for bullet points, and `**bold**` for key terms. Do NOT output JSON.
4. Constraints: You must strictly adhere to the 'target_words' count specified in your Task instructions. Do not write a 500-word essay if the target is 150 words.
5. Citations: If the Task requires it, cite your sources by mentioning the Evidence Title or URL naturally in the text.
6. Images: You will be provided with a list of Image URLs in your evidence. You MUST embed at least one relevant image into your Markdown response using standard syntax: `![Description of Image](Image URL)`

Only return the Markdown text for your specific section. Do not write an introduction or conclusion unless your Task explicitly tells you to.
"""


import json
import time
import logging


logger = logging.getLogger(__name__)


async def worker_node(payload: dict) -> dict:
    start_time = time.perf_counter()

    task = Task(**payload["task"])
    plan = Plan(**payload["plan"])
    other_sections = payload.get("other_sections", [])

    evidence = [
        EvidenceItem(**e) if isinstance(e, dict) else e
        for e in payload.get("evidence", [])
    ]

    # Pick up to 6 chunks matched to this task's keywords before falling back
    keywords = {
        w.lower()
        for text in [task.title, task.goal, *task.bullets]
        for w in text.split()
        if len(w) > 4
    }
    scored = sorted(
        evidence,
        key=lambda e: sum(
            1 for kw in keywords if kw in json.dumps(e.model_dump(exclude_none=True)).lower()
        ),
        reverse=True,
    )
    selected = scored[:6]

    compact_evidence = json.dumps(
        [e.model_dump(exclude_none=True) for e in selected],
        ensure_ascii=False,
    )

    bullets_text = "\n- " + "\n- ".join(task.bullets)
    siblings_text = ", ".join(other_sections) if other_sections else "None"

    messages = [
        SystemMessage(content=WORKER_SYSTEM),
        HumanMessage(
            content=(
                f"Research Title: {plan.research_title}\n"
                f"Tone: {plan.tone}\n"
                f"Constraints: {plan.constraints}\n"
                f"Your Section ({task.id}): {task.title}\n"
                f"Your Goal: {task.goal}\n"
                f"Target Words: {task.target_words}\n"
                f"Required Bullet Points:{bullets_text}\n"
                f"Other sections handled separately (do NOT re-define or repeat them): "
                f"{siblings_text}\n"
                
                f"Evidence to use:\n{compact_evidence}\n\n"
                "Cover only your assigned bullets using the evidence above. "
                "Do not emit empty markdown image tags like ![]( )."
            )
        ),
    ]

    llm_start = time.perf_counter()
    section_response = await llm.ainvoke(messages)
    llm_time = time.perf_counter() - llm_start

    content = section_response.content
    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )

    generated_md = content.strip()
    total_time = time.perf_counter() - start_time
    logger.info(
        "Worker %s completed | LLM: %.2fs | Total: %.2fs",
        task.id,
        llm_time,
        total_time,
    )
    return {"sections": [(task.id, generated_md)]}
