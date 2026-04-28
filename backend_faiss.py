from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from data import get_response, init_faiss
import os

app = FastAPI()

# -------------------------
# Initialize FAISS on startup
# -------------------------
@app.on_event("startup")
def startup_event():
    init_faiss()

# -------------------------
# CORS
# -------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ restrict in production
    allow_methods=["*"],
    allow_headers=["*"]
)

# -------------------------
# Serve static files
# -------------------------
if not os.path.exists("static"):
    os.makedirs("static")

app.mount("/static", StaticFiles(directory="static"), name="static")

# -------------------------
# Request model
# -------------------------
class QueryRequest(BaseModel):
    question: str
    top_k: Optional[int] = 3

# -------------------------
# Chat API
# -------------------------
@app.post("/ask")
def ask(request: QueryRequest):
    try:
        answer = get_response(request.question, k=request.top_k or 3)
        return {"answer": answer}
    except Exception as e:
        return {"answer": f"Error: {str(e)}"}

# -------------------------
# HTML frontend
# -------------------------
@app.get("/", response_class=HTMLResponse)
def serve_chatbot():
    return HTMLResponse(content="""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>ICOE College Chatbot</title>

<style>
body {
  font-family: Arial;
}

#chatbot-container {
  position: fixed;
  bottom: 20px;
  right: 20px;
}

#chatbot-bubble {
  width: 60px;
  height: 60px;
  background: #0078d4;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
  cursor: pointer;
}

#chatbot-window {
  width: 350px;
  height: 500px;
  background: #f1f1f1;
  border-radius: 10px;
  display: none;
  flex-direction: column;
}

#chatbot-window.active {
  display: flex;
}

#chatbot-messages {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
}

.message {
  margin: 5px 0;
  padding: 8px;
  border-radius: 8px;
  max-width: 80%;
}

.user {
  background: #0078d4;
  color: white;
  margin-left: auto;
}

.bot {
  background: #ddd;
}

#chatbot-input-area {
  display: flex;
}

#chatbot-input {
  flex: 1;
  padding: 8px;
}

#chatbot-send {
  padding: 8px;
  background: #0078d4;
  color: white;
  border: none;
}
</style>
</head>

<body>

<div id="chatbot-container">
  <div id="chatbot-bubble">💬</div>

  <div id="chatbot-window">
    <div id="chatbot-messages"></div>

    <div id="chatbot-input-area">
      <input id="chatbot-input" placeholder="Ask something..." />
      <button id="chatbot-send">Send</button>
    </div>
  </div>
</div>

<script>
const bubble = document.getElementById("chatbot-bubble");
const windowEl = document.getElementById("chatbot-window");
const messages = document.getElementById("chatbot-messages");
const input = document.getElementById("chatbot-input");

bubble.onclick = () => {
  windowEl.classList.toggle("active");
};

function addMessage(text, cls) {
  const div = document.createElement("div");
  div.className = "message " + cls;
  div.innerText = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
}

async function sendMessage() {
  const text = input.value.trim();
  if (!text) return;

  addMessage(text, "user");
  input.value = "";

  const loading = document.createElement("div");
  loading.className = "message bot";
  loading.innerText = "Typing...";
  messages.appendChild(loading);

  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({question: text})
    });

    const data = await res.json();
    messages.removeChild(loading);
    addMessage(data.answer, "bot");

  } catch {
    messages.removeChild(loading);
    addMessage("Server error", "bot");
  }
}

document.getElementById("chatbot-send").onclick = sendMessage;
input.addEventListener("keypress", e => {
  if (e.key === "Enter") sendMessage();
});
</script>

</body>
</html>
""")