from langgraph.graph import StateGraph,START,END
from CORE.state import State
from NODES.router_node import router_node,route_next
from NODES.worker_node import worker_node
from NODES.orchestrator_node import orchestrator_node
from NODES.research_node import research_node
from NODES.fanout import fanout_to_workers
from NODES.reducer import merge_node
from NODES.RAG_NODES.retriever_node import retriever_node
from NODES.RAG_NODES.crag_node import evaluator_node, route_after_eval, hitl_decision, route_after_hitl
from NODES.direct_answer_node import direct_answer_node
from NODES.RAG_NODES.sub_query import sub_query
from NODES.RAG_NODES.re_ranker_node import reranker_node
from NODES.RAG_NODES.self_rag_node import Self_rag_node,route_after_srag
from NODES.RAG_NODES.query_rewriter import rewrite_query
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
import os
from pathlib import Path
g = StateGraph(State)

# Register nodes
# Core
from CORE.state import State

# Router — adjust this to the actual router filename
# For example, if the file is router_node.py:
from NODES.router_node import router_node, route_next

# RAG nodes
from NODES.RAG_NODES.retriever_node import retriever_node
from NODES.RAG_NODES.re_ranker_node import reranker_node, route_after_rerank
from NODES.RAG_NODES.basic_rag_node import basic_rag_node
from NODES.RAG_NODES.sub_query import sub_query
from NODES.RAG_NODES.query_rewriter import rewrite_query
from NODES.RAG_NODES.self_rag_node import Self_rag_node


# Register nodes
g.add_node("router", router_node)
g.add_node("research", research_node)
g.add_node("retriever", retriever_node)
g.add_node("evaluator", evaluator_node)
g.add_node("rewrite_query", rewrite_query)
g.add_node("hitl_decision", hitl_decision)
g.add_node("orchestrator", orchestrator_node)
g.add_node("worker", worker_node)
g.add_node("reducer", merge_node)
g.add_node("direct_answer", direct_answer_node)
g.add_node("sub_query", sub_query)
g.add_node("reranker", reranker_node)
g.add_node("self_rag", Self_rag_node)
g.add_node("basic_rag", basic_rag_node)


# Initial routing
g.add_edge(START, "router")

g.add_conditional_edges("router", route_next, {
    "direct_answer": "direct_answer",
    "local_database": "sub_query",
    "research": "research"
})


# Local PDF retrieval pipeline
g.add_edge("sub_query", "retriever")
g.add_edge("retriever", "reranker")


# Decide Basic RAG or Complex RAG
g.add_conditional_edges("reranker", route_after_rerank, {
    "basic_rag": "basic_rag",
    "evaluator": "evaluator"
})

# Basic RAG finishes directly
g.add_edge("basic_rag", END)


# Complex RAG / CRAG pipeline
g.add_conditional_edges("evaluator", route_after_eval, {
    "orchestrator": "orchestrator",
    "hitl_decision": "hitl_decision"
})


# Human-in-the-loop routing
g.add_conditional_edges("hitl_decision", route_after_hitl, {
    "query_rewriter": "rewrite_query",
    "retriever": "retriever"
})

g.add_edge("rewrite_query", "retriever")


# Research pipeline
g.add_edge("research", "orchestrator")


# Orchestrator and workers
g.add_conditional_edges(
    "orchestrator",
    fanout_to_workers,
    ["worker"]
)

g.add_edge("worker", "reducer")
g.add_edge("reducer", "self_rag")


# Self-RAG decision
g.add_conditional_edges("self_rag", route_after_srag, {
    "END": END,
    "research": "research"
})


# Direct answer
g.add_edge("direct_answer", END)


# Compile graph
from langgraph.checkpoint.memory import MemorySaver

memory = MemorySaver()
app = g.compile(checkpointer=memory)