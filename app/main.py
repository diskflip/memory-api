import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from google import genai
from google.genai import types
from supabase import create_client

load_dotenv()

gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

app = FastAPI(
    title="Long-Term Memory API",
    description="",
    version=""
)


class MemorizeRequest(BaseModel):
    content: str
    metadata: dict | None = None


class MemorizeResponse(BaseModel):
    success: bool
    message: str
    id: int | None = None


class RecallRequest(BaseModel):
    query: str
    limit: int = 5


class MemoryResult(BaseModel):
    id: int
    content: str
    similarity: float
    metadata: dict | None = None


class RecallResponse(BaseModel):
    query: str
    memories: list[MemoryResult]

class ProcessRequest(BaseModel):
    text: str

class ExtractedMemory(BaseModel):
    memory: str
    importance: float

class ProcessResponse(BaseModel):
    success: bool
    extracted: list[ExtractedMemory]
    stored_count: int


def create_embedding(text: str) -> list[float]:
    text = text.replace("\n", " ").strip()
    
    result = gemini_client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=1536)
    )
    
    return result.embeddings[0].values

def extract_memories(text: str) -> list[dict]:

        prompt = f"""Analyze the following text and extract any important personal information worth remembering. This could include:
- Personal facts (name, age, location, job)
- Preferences (favorites, likes, dislikes)
- Relationships (family, friends, pets)
- Important dates (birthday, anniversary)
- Health info (allergies, conditions)
- Hobbies and interests

For each piece of information, rate its importance from 0.0 to 1.0 where:
- 1.0 = critical (allergies, medical conditions, family)
- 0.7+ = high (job, birthday, close relationships)
- 0.4-0.7 = medium (preferences, hobbies)
- 0.0-0.4 = low (casual mentions, minor details)

Text:
\"\"\"
{text}
\"\"\"
"""
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema={
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "memory": {"type": "string"},
                            "importance": {"type": "number", "minimum": 0, "maximum": 1}
                        },
                        "required": ["memory", "importance"]
                    }
                },
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            )
        )
        import json
        return json.loads(response.text)


@app.get("/")
def root():
    return {
        "service": "Long-Term Memory API",
        "version": "",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/memorize", response_model=MemorizeResponse)
def memorize(request: MemorizeRequest):
    try:
        embedding = create_embedding(request.content)
        
        result = supabase.table("memories").insert({
            "content": request.content,
            "embedding": embedding,
            "metadata": request.metadata or {}
        }).execute()
        
        return MemorizeResponse(
            success=True,
            message="Memory stored successfully",
            id=result.data[0]["id"] if result.data else None
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/recall", response_model=RecallResponse)
def recall(request: RecallRequest):
    try:
        query_embedding = create_embedding(request.query)
        
        result = supabase.rpc(
            "match_memories",
            {
                "query_embedding": query_embedding,
                "match_count": request.limit
            }
        ).execute()
        
        memories = [
            MemoryResult(
                id=r["id"],
                content=r["content"],
                similarity=round(r["similarity"], 4),
                metadata=r.get("metadata")
            )
            for r in (result.data or [])
        ]
        
        return RecallResponse(query=request.query, memories=memories)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.post("/process", response_model=ProcessResponse)
def process(request: ProcessRequest):
    try:
        extracted = extract_memories(request.text)

        stored_count = 0
        for item in extracted:
            memory_text = item.get("memory", "")
            importance = item.get("importance", 0.5)

            if memory_text and importance >= 0.4:
                embedding = create_embedding(memory_text)

                supabase.table("memories").insert({
                    "content": memory_text,
                    "embedding": embedding,
                    "metadata": {"importance": importance, "source": "extracted"}
                }).execute()

                stored_count += 1
        
        return ProcessResponse(
            success=True,
            extracted=[ExtractedMemory(**item) for item in extracted if item.get("memory")],
            stored_count=stored_count
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.delete("/memories")
def delete_all_memories():
    """Clear all memories from database."""
    try:
        supabase.table("memories").delete().neq("id", 0).execute()
        return {"success": True, "message": "All memories cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

