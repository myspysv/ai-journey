from fastapi import FastAPI, HTTPException
from pydantic import ValidationError
from openai import AuthenticationError, RateLimitError, APIConnectionError

from app.schemas import (
    AIRequest,
    TranslateRequest,
    ChatRequest,
    RawRequest,
    FeedbackAnalysis,
    VacancyInfo,
    MeetingNotes,
)
from app.ai_service import (
    ask_ai_service,
    translate_service,
    parallel_service,
    chat_service,
    analyze_feedback_service,
    parse_vacancy_service,
    extract_tasks_service,
    run_agent_service,
)

app = FastAPI(title="My First AI Microservice")


@app.get("/")
def read_root():
    return {"status": "ok", "message": "My first AI backend"}


@app.get("/health")
def read_health():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/alerts")
async def get_alerts():
    return {"alerts": saved_alerts}


@app.post("/ask-ai")
async def ask_ai(request: AIRequest):
    try:
        return await ask_ai_service(request)
    except AuthenticationError:
        raise HTTPException(status_code=502, detail="Invalid AI API Key")
    except RateLimitError:
        raise HTTPException(status_code=429, detail="AI rate limit exceeded")
    except APIConnectionError:
        raise HTTPException(status_code=503, detail="AI service unreachable")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Provider Error: {str(e)}")


@app.post("/translate")
async def translate(request: TranslateRequest):
    try:
        return await translate_service(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Provider Error: {str(e)}")


@app.post("/parallel")
async def parallel(request: AIRequest):
    try:
        return await parallel_service(request.prompt)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Provider Error: {str(e)}")


@app.post("/chat")
async def chat_with_memory(request: ChatRequest):
    try:
        return await chat_service(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Error: {str(e)}")


@app.get("/chat/{session_id}")
async def get_chat(session_id: str):
    if session_id not in chat_histories:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"chat_history": chat_histories[session_id]}


@app.delete("/chat/{session_id}")
async def delete_chat(session_id: str):
    if session_id not in chat_histories:
        raise HTTPException(status_code=404, detail="Session not found")
    chat_histories.pop(session_id, None)
    return {"status": "cleared", "session_id": session_id}


@app.post("/analyze", response_model=FeedbackAnalysis)
async def analyze_feedback(request: RawRequest):
    try:
        return await analyze_feedback_service(request.text)
    except ValidationError as ve:
        raise HTTPException(status_code=502, detail=f"AI повернув некоректну структуру даних: {ve}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Помилка серверу: {str(e)}")


@app.post("/parse-vacancy", response_model=VacancyInfo)
async def parse_vacancy(request: RawRequest):
    try:
        return await parse_vacancy_service(request.text)
    except ValidationError as ve:
        raise HTTPException(status_code=502, detail=f"AI повернув некоректну структуру даних: {ve}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Помилка серверу: {str(e)}")


@app.post("/extract-tasks", response_model=MeetingNotes)
async def extract_tasks(request: RawRequest):
    try:
        return await extract_tasks_service(request.text)
    except ValidationError as ve:
        raise HTTPException(status_code=502, detail=f"AI повернув некоректну структуру даних: {ve}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Помилка серверу: {str(e)}")


@app.post("/ask-agent")
async def ask_agent(request: AIRequest):
    try:
        return await run_agent_service(request.prompt)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent Error: {str(e)}")