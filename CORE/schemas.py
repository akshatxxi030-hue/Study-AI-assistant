from __future__ import annotations
from typing import TypedDict, List, Optional, Literal, Annotated
from pydantic import BaseModel, Field

class Task(BaseModel):
    id:int
    title:str
    goal:str = Field(...,description="One sentence describing what the what the reader should understand")
    bullets:List[str] = Field(min_length=3,max_length=5)
    target_words:int =Field(..., description="Target words (120-200)")
    needs_references:bool=False


class Plan(BaseModel):
    research_title:str
    student:str
    tone:str
    constraints:List[str]=Field(default_factory=list)
    tasks:list[Task]=Field(min_length=2, max_length=4)


class EvidenceItem(BaseModel):
    title:str
    url:str
    published_at:Optional[str]
    source:Optional[str]
    content:str = Field(..., description="The actual extracted biological facts, text, or chunk.")
    page_number: Optional[int] = None 
    needs_web_fallback: bool
    image_url:List[str]= Field(default_factory=list)

class RouterDecision(BaseModel):

    needs_research: Literal[
        "direct_answer",
        "local_database",
        "web_search"
    ]

    rag_complexity: Literal[
        "simple",
        "complex"
    ]
    chat_mode: Literal["general", "document"] = "general"

    queries: list[str] = Field(default_factory=list)





class EvidencePack(BaseModel):
    evidence:list[EvidenceItem]=Field(default_factory=list)


class RetrievalEvaluation(BaseModel):
    retrieval_quality: Literal["Good","Poor"]
    reason: str

class RefinementDecision(BaseModel):
    refined_query: str
    reason: str

class ChatRequest(BaseModel):
    message:str
    session_id:Optional[str]=None

class ResumeRequest(BaseModel):
    session_id: str
    choice: str  



class ImageSpec(BaseModel):
    placeholder: str = Field(..., description="e.g. [[IMAGE_1]]")
    filename: str = Field(..., description="Save under images/, e.g. qkv_flow.png")
    alt: str
    caption: str
    prompt: str = Field(..., description="Prompt to send to the image model.")
    size: Literal["1024x1024", "1024x1536", "1536x1024"] = "1024x1024"
    quality: Literal["low", "medium", "high"] = "medium"



class GlobalImagePlan(BaseModel):
    
    
    md_with_placeholders: str
    images: List[ImageSpec] = Field(default_factory=list)


class QueryPlan(BaseModel):
    sub_queries: List[str]


class SelfRAGEvaluation(BaseModel):
    quality: Literal["Good", "Poor"]

    failure_type: Literal[
        "irrelevant",
        "incomplete",
        "unsupported",
        "insufficient_evidence"
    ]

    reason: str
    


