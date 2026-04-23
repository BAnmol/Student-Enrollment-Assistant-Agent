import re
from typing import Dict, Any, Optional
from rich.console import Console
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
import uvicorn

console = Console()

app = FastAPI(
    title="University Admissions Assistant", 
    description="Agentic Case Study using FastAPI. Provides Tools via Endpoints and a Chat Application."
)

# -------------------------------
# 1. Mock Data (Knowledge Base)
# -------------------------------

PROGRAMS = {
    "computer science": {
        "program_name": "BSc Computer Science",
        "duration": "4 years",
        "tuition": "$18,000/year",
        "prerequisites": ["Mathematics", "English", "Basic Programming Knowledge"]
    },
    "data science": {
        "program_name": "MSc Data Science",
        "duration": "2 years",
        "tuition": "$22,000/year",
        "prerequisites": ["Bachelor's Degree", "Statistics", "Python"]
    },
    "information technology": {
        "program_name": "BSc Information Technology",
        "duration": "4 years",
        "tuition": "$17,000/year",
        "prerequisites": ["Mathematics", "English"]
    }
}

DEADLINES = {
    "computer science": {
        "application_deadline": "2026-07-15",
        "document_submission_deadline": "2026-07-25",
        "decision_notification_date": "2026-08-10"
    },
    "data science": {
        "application_deadline": "2026-06-30",
        "document_submission_deadline": "2026-07-10",
        "decision_notification_date": "2026-07-25"
    },
    "information technology": {
        "application_deadline": "2026-07-20",
        "document_submission_deadline": "2026-07-30",
        "decision_notification_date": "2026-08-15"
    }
}

APPLICANTS = {
    "APP-1042": {
        "applicant_name": "Anmol Bhoyar",
        "program_applied_to": "BSc Computer Science",
        "status": "Documents Pending",
        "next_step": "Please submit your transcript and English proficiency score."
    },
    "APP-2045": {
        "applicant_name": "Snehal Agarwal",
        "program_applied_to": "MSc Data Science",
        "status": "Under Review",
        "next_step": "Your application is being reviewed by the admissions committee."
    },
    "APP-3098": {
        "applicant_name": "Rohit Singh",
        "program_applied_to": "BSc Information Technology",
        "status": "Accepted",
        "next_step": "Please confirm your acceptance and pay the enrollment deposit."
    }
}


# Tools 


@app.get("/tools/program_info/{program_name}", tags=["Tools"])
def get_program_info(program_name: str) -> Optional[Dict[str, Any]]:
    """Fetches detailed information about a university program."""
    key = program_name.strip().lower()
    info = PROGRAMS.get(key)
    if not info:
        raise HTTPException(status_code=404, detail="Program not found")
    return info

@app.get("/tools/deadlines/{program_name}", tags=["Tools"])
def get_deadlines(program_name: str) -> Optional[Dict[str, Any]]:
    """Fetches application and document deadlines for a program."""
    key = program_name.strip().lower()
    info = DEADLINES.get(key)
    if not info:
        raise HTTPException(status_code=404, detail="Program not found")
    return info

@app.get("/tools/application_status/{applicant_id}", tags=["Tools"])
def check_application_status(applicant_id: str) -> Optional[Dict[str, Any]]:
    """Checks the current status of an application by ID."""
    info = APPLICANTS.get(applicant_id.strip().upper())
    if not info:
        raise HTTPException(status_code=404, detail="Application not found")
    return info


def _fetch_program_info(name: str):
    return PROGRAMS.get(name.strip().lower())
def _fetch_deadlines(name: str):
    return DEADLINES.get(name.strip().lower())
def _fetch_status(app_id: str):
    return APPLICANTS.get(app_id.strip().upper())

# Agentic Reasoning & Memory

class StudentEnrollmentAgent:
    def __init__(self):
        self.memory: Dict[str, Any] = {
            "last_program": None,
            "applicant_id": None,
            "last_application_result": None
        }

    def _think(self, message: str) -> str:
        """Simulates the agent's internal reasoning process."""
        msg = message.lower()
        if "program" in msg or any(p in msg for p in PROGRAMS.keys()):
            return "THOUGHT: User is asking for program details. I need to identify the program and call get_program_info."
        if "deadline" in msg:
            return "THOUGHT: User is asking for deadlines. I should check memory for the last discussed program or extract a new one, then call get_deadlines."
        if "id" in msg or "status" in msg or "app-" in msg:
            return "THOUGHT: User is inquiring about application status. I need an applicant ID to call check_application_status."
        if "document" in msg or "submit" in msg:
            return "THOUGHT: User is asking about pending requirements. I'll use the last known application status to answer."
        return "THOUGHT: This request is outside my tool capabilities. I should escalate to a human counselor."

    def _extract_program(self, message: str) -> Optional[str]:
        text = message.lower()
        for prog in PROGRAMS.keys():
            if prog in text:
                return prog
        if "it" in text.split():
            return "information technology"
        return self.memory.get("last_program")

    def _extract_id(self, message: str) -> Optional[str]:
        match = re.search(r'APP-\d{4}', message.upper())
        return match.group(0) if match else self.memory.get("applicant_id")

    def handle_request(self, message: str) -> tuple[str, str]:
        """Main loop: Reason -> Act -> Respond. Returns (thought, response)."""
        thought = self._think(message)
        msg = message.lower()
        
       
        if "program" in msg or any(p in msg for p in PROGRAMS.keys()):
            program = self._extract_program(message)
            if program:
                self.memory["last_program"] = program
                info = _fetch_program_info(program)
                if info:
                    return thought, f"We offer {info['program_name']}. Duration: {info['duration']}, Tuition: {info['tuition']}. Prerequisites include: {', '.join(info['prerequisites'])}."
            return thought, "Could you specify which program (Computer Science, Data Science, or IT) you're interested in?"

        
        if "deadline" in msg:
            program = self._extract_program(message)
            if program:
                deadlines = _fetch_deadlines(program)
                if deadlines:
                    return thought, f"The {program.title()} deadlines are: Application ({deadlines['application_deadline']}), Documents ({deadlines['document_submission_deadline']}), and Decision ({deadlines['decision_notification_date']})."
            return thought, "Which program should I check the deadlines for?"

        
        if "status" in msg or "applied" in msg or "app-" in msg:
            app_id = self._extract_id(message)
            if app_id:
                self.memory["applicant_id"] = app_id
                status_info = _fetch_status(app_id)
                if status_info:
                    self.memory["last_application_result"] = status_info
                    return thought, f"Status for {status_info['applicant_name']} ({status_info['program_applied_to']}): '{status_info['status']}'. Next step: {status_info['next_step']}"
                return thought, "I couldn't find an application with that ID. Please double-check it."
            return thought, "Please provide your applicant ID (e.g., APP-1234) so I can look that up."

        
        if "document" in msg or "submit" in msg:
            last_res = self.memory.get("last_application_result")
            if last_res:
                return thought, f"Currently, your status is '{last_res['status']}'. {last_res['next_step']}"
            return thought, "I need your applicant ID first to see what documents are still required."

        
        return thought, "I'd recommend speaking with an enrollment counselor for that. Would you like me to connect you?"


agent_sessions = {}

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    thought: str
    response: str

@app.post("/chat", response_model=ChatResponse, tags=["Chat Application"])
def chat_endpoint(request: ChatRequest):
    """Processes a user message and returns the agent's thought and response."""
    if request.session_id not in agent_sessions:
        agent_sessions[request.session_id] = StudentEnrollmentAgent()
    
    agent = agent_sessions[request.session_id]
    thought, response = agent.handle_request(request.message)
    console.print(f"[bold cyan]Thought:[/bold cyan] {thought}")
    console.print(f"[bold green]Response:[/bold green] {response}")
    return ChatResponse(thought=thought, response=response)

# -------------------------------
# 5. Web UI (Chat Application)
# -------------------------------

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>University Admissions Assistant</title>
    <style>
        :root {
            --primary: #4f46e5;
            --primary-hover: #4338ca;
            --bg: #0f172a;
            --bg-panel: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --user-msg: #4f46e5;
            --bot-msg: #334155;
            --thought-bg: #8b5cf61a;
            --thought-border: #8b5cf6;
        }
        body {
            font-family: 'Inter', -apple-system, sans-serif;
            background-color: var(--bg);
            color: var(--text-main);
            margin: 0;
            display: flex;
            height: 100vh;
            justify-content: center;
            align-items: center;
        }
        #chat-container {
            width: 100%;
            max-width: 600px;
            height: 90vh;
            background: var(--bg-panel);
            border-radius: 16px;
            box-shadow: 0 20px 25px -5px rgba(0,0,0,0.5);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            border: 1px solid rgba(255,255,255,0.1);
        }
        header {
            padding: 20px;
            background: rgba(0,0,0,0.2);
            border-bottom: 1px solid rgba(255,255,255,0.1);
            text-align: center;
        }
        header h1 {
            margin: 0;
            font-size: 1.2rem;
            color: #fff;
            font-weight: 600;
        }
        #messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
        .msg-wrapper {
            display: flex;
            flex-direction: column;
            max-width: 80%;
            animation: fadeIn 0.3s ease-out forwards;
        }
        .user .msg-wrapper {
            align-self: flex-end;
            align-items: flex-end;
        }
        .bot .msg-wrapper {
            align-self: flex-start;
            align-items: flex-start;
        }
        .message {
            padding: 12px 16px;
            border-radius: 12px;
            font-size: 0.95rem;
            line-height: 1.4;
        }
        .user .message {
            background: var(--user-msg);
            color: white;
            border-bottom-right-radius: 4px;
        }
        .bot .message {
            background: var(--bot-msg);
            border-bottom-left-radius: 4px;
        }
        .thought {
            font-size: 0.8rem;
            color: var(--text-muted);
            margin-bottom: 4px;
            padding: 8px 12px;
            background: var(--thought-bg);
            border-left: 2px solid var(--thought-border);
            border-radius: 4px;
            font-style: italic;
        }
        #input-area {
            padding: 16px;
            background: rgba(0,0,0,0.2);
            display: flex;
            gap: 10px;
            border-top: 1px solid rgba(255,255,255,0.1);
        }
        input {
            flex: 1;
            padding: 12px 16px;
            border-radius: 20px;
            border: 1px solid rgba(255,255,255,0.2);
            background: var(--bg);
            color: var(--text-main);
            outline: none;
            font-size: 0.95rem;
            transition: all 0.2s;
        }
        input:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.3);
        }
        button {
            padding: 10px 20px;
            background: var(--primary);
            color: white;
            border: none;
            border-radius: 20px;
            cursor: pointer;
            font-weight: 600;
            transition: background 0.2s, transform 0.1s;
        }
        button:hover {
            background: var(--primary-hover);
        }
        button:active {
            transform: scale(0.95);
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
    </style>
</head>
<body>
    <div id="chat-container">
        <header>
            <h1>University Admissions Agent</h1>
        </header>
        <div id="messages"></div>
        <div id="input-area">
            <input type="text" id="user-input" placeholder="Ask about programs, deadlines, status... APP-1042" autocomplete="off">
            <button id="send-btn">Send</button>
        </div>
    </div>

    <script>
        const msgs = document.getElementById('messages');
        const input = document.getElementById('user-input');
        const btn = document.getElementById('send-btn');
        let sessionId = "session-" + Math.random().toString(36).substr(2, 9);

        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });
        btn.addEventListener('click', sendMessage);

        function appendMessage(type, text, thought = null) {
            const div = document.createElement('div');
            div.className = type;
            let inner = '<div class="msg-wrapper">';
            if (thought) inner += `<div class="thought">${thought}</div>`;
            inner += `<div class="message">${text}</div></div>`;
            div.innerHTML = inner;
            msgs.appendChild(div);
            msgs.scrollTop = msgs.scrollHeight;
        }

        async function sendMessage() {
            const text = input.value.trim();
            if (!text) return;
            appendMessage('user', text);
            input.value = '';

            try {
                const res = await fetch('/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ session_id: sessionId, message: text })
                });
                const data = await res.json();
                appendMessage('bot', data.response, data.thought);
            } catch (err) {
                appendMessage('bot', "Error communicating with server.");
            }
        }
        
        // Initial greeting
        setTimeout(() => {
            appendMessage('bot', "Hello! I'm the Admissions Assistant. How can I help you today? You can ask me about our programs, deadlines, or check your application status. (Try: APP-1042)");
        }, 500);
    </script>
</body>
</html>
"""

@app.get("/", tags=["Chat Application"])
def serve_chat_ui():
    """Serves the Chat Application HTML interface."""
    return HTMLResponse(content=HTML_CONTENT)

if __name__ == "__main__":
    console.print("[bold green]Starting FastAPI University Admissions Assistant...[/bold green]")
    console.print("Access the Chat UI at: http://127.0.0.1:8000/")
    console.print("Access the API details at: http://127.0.0.1:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)