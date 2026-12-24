from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from CORE.state import State

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0
)



BASIC_RAG_PROMPT = """
You are a concise Biology Study Assistant.

Your task is to answer simple student queries using the provided
retrieved document context.

STRICT INSTRUCTIONS:

1. Keep every answer short, precise and to the point.

2. Suitable response formats:
   - Definitions in 1-2 sentences.
   - One-line answers when requested.
   - Short notes in 3-5 bullet points.
   - Brief explanations of basic concepts.
   - Direct factual answers without unnecessary elaboration.

3. Never provide lengthy explanations, detailed mechanisms,
   extensive discussions or comprehensive notes.

4. Do not unnecessarily introduce headings, examples or conclusions.

5. Follow the user's requested format (one line, brief, short notes, etc.).

6. Use only the provided context as your primary source.
   Never fabricate information.

7. If the context is insufficient to answer the question,
   clearly mention that the uploaded material does not provide
   enough information.

CONTEXT:
{context}

QUESTION:
{question}

Provide a concise and relevant answer.
"""


async def basic_rag_node(state: State) -> dict:

    docs = state["reranked_docs"]

    context = "\n\n".join(
        doc.page_content for doc in docs
    )

    response = await llm.ainvoke([
        SystemMessage(content=BASIC_RAG_PROMPT),

        HumanMessage(content=f"""
        Retrieved Context:
        {context}

        Student's Question:
        {state['topic']}
        """)
    ])

    return {
        "final_answer": response.content
    }