import os
import json
import httpx
import asyncio
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List
from prompt import build_system_prompt

app = FastAPI(title="Resume Chatbot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load resume at startup
RESUME_PATH = Path(__file__).parent.parent / "data" / "resume.md"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral")

resume_content: str = ""

@app.on_event("startup")
async def load_resume():
    global resume_content
    if not RESUME_PATH.exists():
        raise RuntimeError(f"resume.md not found at {RESUME_PATH}. Please create it first.")
    resume_content = RESUME_PATH.read_text(encoding="utf-8")
    print(f"✅ Loaded resume ({len(resume_content)} chars) from {RESUME_PATH}")
    print(f"✅ Using Ollama at {OLLAMA_URL} with model '{OLLAMA_MODEL}'")


class Message(BaseModel):
    role: str  # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[Message] = []


@app.get("/health")
async def health():
    """Check if Ollama is reachable."""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(f"{OLLAMA_URL}/api/tags")
            r.raise_for_status()
            models = [m["name"] for m in r.json().get("models", [])]
            return {
                "status": "ok",
                "ollama": "reachable",
                "available_models": models,
                "configured_model": OLLAMA_MODEL,
                "resume_loaded": bool(resume_content),
            }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Ollama not reachable: {e}")


@app.post("/chat")
async def chat(req: ChatRequest):
    """Stream a response from Ollama given a message and history."""
    if not resume_content:
        raise HTTPException(status_code=500, detail="Resume not loaded.")

    system_prompt = build_system_prompt(resume_content)

    messages = [{"role": "system", "content": system_prompt}]
    for msg in req.history:
        messages.append({"role": msg.role, "content": msg.content})
    messages.append({"role": "user", "content": req.message})

    async def stream_response():
        try:
            async with httpx.AsyncClient(timeout=120) as client:
                async with client.stream(
                    "POST",
                    f"{OLLAMA_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": messages,
                        "stream": True,
                    },
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            data = json.loads(line)
                            token = data.get("message", {}).get("content", "")
                            if token:
                                yield f"data: {json.dumps({'token': token})}\n\n"
                            if data.get("done"):
                                yield "data: [DONE]\n\n"
                                break
                        except json.JSONDecodeError:
                            continue
        except httpx.ConnectError:
            yield f"data: {json.dumps({'error': 'Cannot connect to Ollama. Is it running? Run: ollama serve'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(stream_response(), media_type="text/event-stream")
