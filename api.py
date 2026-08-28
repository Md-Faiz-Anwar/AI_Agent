from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent import run_agent, system_message


app = FastAPI()


# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory="frontend"),
    name="static"
)


class ChatRequest(BaseModel):
    message: str


# Conversation history
messages = [
    {
        "role": "system",
        "content": system_message
    }
]


@app.get("/")
def home():

    return FileResponse("frontend/index.html")


@app.post("/chat")
def chat(request: ChatRequest):

    answer = run_agent(
        request.message,
        messages
    )

    return {
        "response": answer
    }