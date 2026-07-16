import os
import json
from typing import Any, Dict, List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .agent import execute_agent_workflow
from .database import Interaction, get_db, init_db

app = FastAPI(title="AI-First CRM HCP Module", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


class InteractionPayload(BaseModel):
    hcp_name: str
    interaction_type: str | None = "Meeting"
    interaction_date: str | None = ""
    interaction_time: str | None = ""
    attendees: str | None = ""
    topics_discussed: str | None = ""
    materials_shared: List[str] | None = []
    samples_distributed: List[str] | None = []
    sentiment: str | None = "Neutral"
    outcomes: str | None = ""
    follow_up_actions: str | None = ""
    follow_up_date: str | None = ""
    summary: str | None = ""


class ChatRequest(BaseModel):
    message: str
    current_form: Dict[str, Any]


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/interactions", response_model=List[Dict[str, Any]])
def list_interactions(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    interactions = db.query(Interaction).order_by(Interaction.created_at.desc()).all()
    
    result = []
    for item in interactions:
        try:
            m_shared = json.loads(item.materials_shared) if item.materials_shared else []
        except Exception:
            m_shared = []
            
        try:
            s_dist = json.loads(item.samples_distributed) if item.samples_distributed else []
        except Exception:
            s_dist = []
            
        result.append({
            "id": item.id,
            "hcp_name": item.hcp_name,
            "interaction_type": item.interaction_type,
            "interaction_date": item.interaction_date,
            "interaction_time": item.interaction_time,
            "attendees": item.attendees,
            "topics_discussed": item.topics_discussed,
            "materials_shared": m_shared,
            "samples_distributed": s_dist,
            "sentiment": item.sentiment,
            "outcomes": item.outcomes,
            "follow_up_actions": item.follow_up_actions,
            "follow_up_date": item.follow_up_date,
            "summary": item.summary,
            "created_at": item.created_at.isoformat(),
        })
    return result


@app.post("/api/interactions", response_model=Dict[str, Any])
def create_interaction(payload: InteractionPayload, db: Session = Depends(get_db)) -> Dict[str, Any]:
    interaction = Interaction(
        hcp_name=payload.hcp_name,
        interaction_type=payload.interaction_type,
        interaction_date=payload.interaction_date,
        interaction_time=payload.interaction_time,
        attendees=payload.attendees,
        topics_discussed=payload.topics_discussed,
        materials_shared=json.dumps(payload.materials_shared),
        samples_distributed=json.dumps(payload.samples_distributed),
        sentiment=payload.sentiment,
        outcomes=payload.outcomes,
        follow_up_actions=payload.follow_up_actions,
        follow_up_date=payload.follow_up_date,
        summary=payload.summary,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return {
        "status": "success",
        "interaction": {
            "id": interaction.id,
            "hcp_name": interaction.hcp_name,
        }
    }


@app.post("/api/agent/chat", response_model=Dict[str, Any])
def chat(request: ChatRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    try:
        result = execute_agent_workflow(request.message, request.current_form, db)
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


# Serve React build static files from backend root to avoid "Not Found" error
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend", "dist")

if os.path.exists(DIST_DIR):
    assets_dir = os.path.join(DIST_DIR, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
        
    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(DIST_DIR, "index.html"))
        
    # Catch all route to index.html for React SPA
    @app.get("/{rest_of_path:path}")
    def serve_wildcard(rest_of_path: str):
        # Allow API routes to fail naturally instead of redirecting
        if rest_of_path.startswith("api/") or rest_of_path == "health":
            raise HTTPException(status_code=404, detail="Not Found")
        return FileResponse(os.path.join(DIST_DIR, "index.html"))
else:
    @app.get("/")
    def index():
        return {"status": "Backend running. Please compile the frontend via 'npm run build' to see the CRM workspace."}
