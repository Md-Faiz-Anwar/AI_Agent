from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from fastapi import Request
from agent import run_agent, run_agent_stream, system_message
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime

from database import Base, engine, get_db
from models import User, Conversation, ChatMessage
from auth import hash_password, verify_password
from agent import run_agent, system_message


# APP INITIALIZATION

app = FastAPI(
    title="AI Agent API",
    description="AI Agent with Chat, Authentication and Profile Settings",
    version="1.0.0"
)

Base.metadata.create_all(bind=engine)


# CORS

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# REQUEST MODELS

class SignupRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class ChatRequest(BaseModel):
    user_id: int
    message: str
    conversation_id: int | None = None


class RenameRequest(BaseModel):
    user_id: int
    title: str


class ProfileUpdateRequest(BaseModel):
    name: str
    email: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------


# SIGNUP

@app.post("/auth/signup")
def signup(
    request: SignupRequest,
    db: Session = Depends(get_db)
):

    name = request.name.strip()
    email = request.email.strip().lower()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Name is required"
        )

    if "@" not in email or "." not in email:
        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    if len(request.password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 8 characters"
        )

    existing_user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user = User(
        name=name,
        email=email,
        hashed_password=hash_password(request.password)
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "Account created successfully",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


# LOGIN

@app.post("/auth/login")
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):

    email = request.email.strip().lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if (
        not user
        or not user.hashed_password
        or not verify_password(
            request.password,
            user.hashed_password
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "message": "Login successful",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


# --------------------------------------------------
# PROFILE SETTINGS
# --------------------------------------------------


# GET USER PROFILE

@app.get("/users/{user_id}")
def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db)
):

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email
    }


# UPDATE NAME AND EMAIL

@app.put("/users/{user_id}/profile")
def update_user_profile(
    user_id: int,
    request: ProfileUpdateRequest,
    db: Session = Depends(get_db)
):

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    name = request.name.strip()
    email = request.email.strip().lower()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Name is required"
        )

    if "@" not in email or "." not in email:
        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    existing_user = (
        db.query(User)
        .filter(
            User.email == email,
            User.id != user_id
        )
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    user.name = name
    user.email = email

    db.commit()
    db.refresh(user)

    return {
        "message": "Profile updated successfully",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email
        }
    }


# CHANGE PASSWORD

@app.put("/users/{user_id}/password")
def change_password(
    user_id: int,
    request: PasswordChangeRequest,
    db: Session = Depends(get_db)
):

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if not verify_password(
        request.current_password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect"
        )

    if len(request.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail="New password must contain at least 8 characters"
        )

    user.hashed_password = hash_password(
        request.new_password
    )

    db.commit()

    return {
        "message": "Password changed successfully"
    }


# --------------------------------------------------
# CONVERSATION MANAGEMENT
# --------------------------------------------------


# GET USER CONVERSATIONS

@app.get("/conversations")
def get_conversations(
    user_id: int,
    db: Session = Depends(get_db)
):

    conversations = (
        db.query(Conversation)
        .filter(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )

    return [
        {
            "id": chat.id,
            "title": chat.title,
            "created_at": chat.created_at,
            "updated_at": chat.updated_at
        }
        for chat in conversations
    ]


# GET MESSAGES OF A CONVERSATION

@app.get("/conversations/{conversation_id}/messages")
def get_messages(
    conversation_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        )
        .first()
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    messages = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.conversation_id == conversation_id
        )
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    return [
        {
            "id": message.id,
            "role": message.role,
            "content": message.content
        }
        for message in messages
    ]


# --------------------------------------------------
# AI CHAT
# --------------------------------------------------


# CREATE / CONTINUE CHAT

@app.post("/chat")
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    user = (
        db.query(User)
        .filter(User.id == request.user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if request.conversation_id is not None:

        conversation = (
            db.query(Conversation)
            .filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == user.id
            )
            .first()
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Chat not found"
            )

    else:

        conversation = Conversation(
            user_id=user.id,
            title=message[:50]
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    previous_messages = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.conversation_id == conversation.id
        )
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    agent_messages = [
        {
            "role": "system",
            "content": system_message
        }
    ]

    for old_message in previous_messages:

        agent_messages.append({
            "role": old_message.role,
            "content": old_message.content
        })

    user_message = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content=message
    )

    db.add(user_message)
    db.commit()

    agent_messages.append({
        "role": "user",
        "content": message
    })

    try:

        answer = run_agent(
            message,
            agent_messages
        )

        if not isinstance(answer, str):
            answer = str(answer)

    except Exception as error:

        print("Agent error:", error)

        raise HTTPException(
            status_code=500,
            detail="AI Agent could not process your message"
        )

    ai_message = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=answer
    )

    conversation.updated_at = datetime.utcnow()

    db.add(ai_message)
    db.commit()

    return {
        "response": answer,
        "conversation_id": conversation.id
    }



# --------------------------------------------------
# STREAMING AI CHAT
# --------------------------------------------------

@app.post("/chat/stream")
def chat_stream(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    user = (
        db.query(User)
        .filter(User.id == request.user_id)
        .first()
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if request.conversation_id is not None:

        conversation = (
            db.query(Conversation)
            .filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == user.id
            )
            .first()
        )

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Chat not found"
            )

    else:

        conversation = Conversation(
            user_id=user.id,
            title=message[:50]
        )

        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    previous_messages = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.conversation_id == conversation.id
        )
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    agent_messages = [
        {
            "role": "system",
            "content": system_message
        }
    ]

    for old_message in previous_messages:

        agent_messages.append({
            "role": old_message.role,
            "content": old_message.content
        })

    user_message = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content=message
    )

    db.add(user_message)
    db.commit()

    agent_messages.append({
        "role": "user",
        "content": message
    })

    current_conversation_id = conversation.id

    def generate_response():

        full_response = ""

        try:

            for chunk in run_agent_stream(
                message,
                agent_messages
            ):

                full_response += chunk

                yield chunk

            if full_response:

                ai_message = ChatMessage(
                    conversation_id=current_conversation_id,
                    role="assistant",
                    content=full_response
                )

                conversation.updated_at = datetime.utcnow()

                db.add(ai_message)
                db.commit()

        except Exception as error:

            print("Streaming agent error:", error)

            db.rollback()

            yield "\n[Error: AI Agent could not complete the response.]"

    return StreamingResponse(
        generate_response(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Conversation-ID": str(current_conversation_id)
        }
    )


# --------------------------------------------------
# RENAME CHAT
# --------------------------------------------------

@app.put("/conversations/{conversation_id}/rename")
def rename_chat(
    conversation_id: int,
    request: RenameRequest,
    db: Session = Depends(get_db)
):

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == request.user_id
        )
        .first()
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    title = request.title.strip()

    if not title:
        raise HTTPException(
            status_code=400,
            detail="Title cannot be empty"
        )

    conversation.title = title
    conversation.updated_at = datetime.utcnow()

    db.commit()

    return {
        "message": "Chat renamed successfully"
    }


# --------------------------------------------------
# DELETE CHAT
# --------------------------------------------------

@app.delete("/conversations/{conversation_id}")
def delete_chat(
    conversation_id: int,
    user_id: int,
    db: Session = Depends(get_db)
):

    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        )
        .first()
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Chat not found"
        )

    db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id
    ).delete()

    db.delete(conversation)
    db.commit()

    return {
        "message": "Chat deleted successfully"
    }


# --------------------------------------------------
# FRONTEND
# --------------------------------------------------

app.mount(
    "/static",
    StaticFiles(directory="frontend"),
    name="static"
)


@app.get("/")
def home():
    return FileResponse("frontend/auth.html")


@app.get("/dashboard")
def dashboard():
    return FileResponse("frontend/index.html")
