from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any
from datetime import datetime, timezone
import os
import json
from dotenv import load_dotenv

from core.rag_service import RAGService
from agents.debater import DebateAgent

# Load environment variables
load_dotenv()

# Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "llama3:8b")

# Initialize FastAPI app
app = FastAPI(title="AI Climate Policy Debate Simulator")

# Initialize RAG service
rag_service = RAGService(policies_dir="data/policies")

# Initialize agents
agents = {
    "USA": DebateAgent("USA", rag_service, OLLAMA_BASE_URL, LLM_MODEL_NAME),
    "EU": DebateAgent("EU", rag_service, OLLAMA_BASE_URL, LLM_MODEL_NAME),
    "China": DebateAgent("China", rag_service, OLLAMA_BASE_URL, LLM_MODEL_NAME),
}

# Agent order for debate
AGENT_ORDER = ["USA", "EU", "China"]


# Pydantic models
class DebateRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    rounds: int = Field(..., ge=1, le=5)


class MessageObject(BaseModel):
    round: int
    agent: str
    message: str
    stance: str
    timestamp: str


class DebateResponse(BaseModel):
    messages: List[MessageObject]


# Routes

@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/policies/{country_code}")
async def get_policy(country_code: str) -> Dict[str, Any]:
    """Retrieve a country's policy document."""
    try:
        policy = rag_service.get_policy(country_code)
        return policy
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving policy: {str(e)}")


@app.post("/debate/start", response_model=DebateResponse)
async def start_debate(request: DebateRequest) -> DebateResponse:
    """Start a debate simulation."""
    
    messages: List[Dict[str, Any]] = []
    
    try:
        # Run the debate for the specified number of rounds
        for round_num in range(1, request.rounds + 1):
            for agent_name in AGENT_ORDER:
                agent = agents[agent_name]
                
                # Generate response from agent
                response = agent.generate_response(
                    topic=request.topic,
                    debate_history=messages,
                    round_number=round_num
                )
                
                messages.append(response)
        
        return DebateResponse(messages=messages)
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error during debate simulation: {str(e)}"
        )


@app.get("/")
async def serve_index():
    """Serve the frontend HTML."""
    return FileResponse("static/index.html", media_type="text/html")


# Mount static files
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
