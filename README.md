# Resume Chatbot — Local Setup Guide

An AI-powered chatbot that answers questions about your professional background conversationally, running 100% locally with Ollama.

---

## Quick Start (5 steps)

### Step 1: Install Ollama

Download and install from https://ollama.com

Then pull the Mistral model (~4 GB):
```bash
ollama pull mistral
```

Verify it works:
```bash
ollama run mistral "Hello, what can you do?"
```

### Step 2: Edit Your Resume

Open `data/resume.md` and replace the sample content with your own information.

**Tips for best results:**
- Be specific: "Designed pipelines using S3, Glue, and Athena" > "Experienced with AWS"
- Include dates for all roles
- Add a "What I'm Looking For" section so the bot can answer recruiter questions
- Don't put private info (address, phone) — this file is your public context

### Step 3: Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 4: Start the Backend

From the project root:
```bash
ollama serve           # Terminal 1 — keep running
```

```bash
cd backend
uvicorn main:app --reload --port 8000    # Terminal 2
```

Verify the backend is healthy:
```bash
curl http://localhost:8000/health
```

You should see a JSON response with `"status": "ok"`.

### Step 5: Open the Frontend

Open `frontend/index.html` in your browser.

For the best experience, serve it locally:
```bash
cd frontend
python -m http.server 3000
```

Then visit: http://localhost:3000

---

## Configuration

Edit `config.yaml` to change:

| Setting | Default | Options |
|---|---|---|
| Ollama model | `mistral` | `llama3`, `phi3`, `gemma2`, etc. |
| Backend port | `8000` | Any available port |
| Resume path | `./data/resume.md` | Any markdown file |

To switch models after pulling:
```bash
ollama pull llama3
```
Then update `config.yaml` and set the env var:
```bash
OLLAMA_MODEL=llama3 uvicorn main:app --reload --port 8000
```

---

## Tuning the System Prompt

The system prompt lives in `backend/prompt.py`. Edit it to change:
- The AI's tone (formal vs casual)
- Guardrails (what topics to avoid)
- How it handles off-topic questions
- Whether it speaks in first or third person

---

## Hardware Notes

| Setup | First Token | Speed |
|---|---|---|
| CPU only (8 GB RAM) | 3–8s | 5–15 tok/s |
| Any GPU (6+ GB VRAM) | <1s | 30–60+ tok/s |

---

## Phase 2: Public Hosting

When you're ready to make this public:
1. Swap Ollama for the Claude API (change one function in `main.py`)
2. Deploy backend to a Cloudflare Worker
3. Host frontend on GitHub Pages

See the architecture document for full Phase 2 details.

---

## Project Structure

```
resume-chatbot/
├── backend/
│   ├── main.py          # FastAPI server + streaming endpoint
│   ├── prompt.py        # System prompt builder
│   └── requirements.txt
├── frontend/
│   └── index.html       # Chat UI (self-contained)
├── data/
│   └── resume.md        # ← YOUR RESUME GOES HERE
├── config.yaml
└── README.md
```
