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

g=StateGraph(State)


g.add_node("router", router_node)
g.add_node("research", research_node)
g.add_node("retriever", retriever_node)
g.add_node("evaluator", evaluator_node)
g.add_node("rewrite_query",rewrite_query)
g.add_node("hitl_decision", hitl_decision)
g.add_node("orchestrator", orchestrator_node)
g.add_node("worker", worker_node)
g.add_node("reducer", merge_node)
g.add_node("direct_answer", direct_answer_node)
g.add_node("sub_query",sub_query)
g.add_node("reranker",reranker_node)
g.add_node("self_rag",Self_rag_node)


g.add_edge(START, "router")


g.add_conditional_edges("router", route_next, {
    "research": "research", 
    "orchestrator": "orchestrator",
    "local_database": "sub_query",
    "direct_answer": "direct_answer"
})

# RAG & CRAG Loop
g.add_edge("sub_query","retriever")
g.add_edge("retriever","reranker")
g.add_edge("reranker", "evaluator")
g.add_conditional_edges("evaluator", route_after_eval, {
    "orchestrator":"orchestrator",
    "hitl_decision": "hitl_decision",
    
})

# Human-In-The-Loop routing
g.add_conditional_edges("hitl_decision", route_after_hitl, {
    "query_rewriter": "rewrite_query",
    "retriever": "retriever",
    
})
g.add_edge("rewrite_query","retriever")

# Direct answer path
g.add_edge("direct_answer", END)

g.add_edge("research", "orchestrator")

g.add_conditional_edges("orchestrator", fanout_to_workers, ["worker"])
g.add_edge("worker", "reducer")
g.add_edge("reducer","self_rag")
g.add_conditional_edges("self_rag",route_after_srag, {
    "END":END,
    "research":"research"
})



from langgraph.checkpoint.memory import MemorySaver

memory = MemorySaver()
app = g.compile(checkpointer=memory)
###mermaid_png = app.get_graph().draw_mermaid_png()

###Path("graph.png").write_bytes(mermaid_png)

###print("Graph PNG generated successfully!")
