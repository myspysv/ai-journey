import asyncio
import json
import time
import httpx
from openai import AsyncOpenAI

from app.config import OPENAI_API_KEY, OPENROUTER_BASE_URL, MODEL_NAME
from app.schemas import (
    AIRequest,
    TranslateRequest,
    ChatRequest,
    FeedbackAnalysis,
    VacancyInfo,
    MeetingNotes,
)

# Ініціалізація клієнта
client = AsyncOpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENAI_API_KEY,
    timeout=30.0,
)

# Тимчасові сховища в пам'яті
chat_histories: dict[str, list[dict[str, str]]] = {}
saved_alerts: list[str] = []

def get_trimmed_history(history: list[dict[str, str]], max_recent: int = 6) -> list[dict[str, str]]:
    if len(history) <= max_recent + 1:
        return history
    return [history[0]] + history[-max_recent:]


# --- ДОПОМІЖНІ ФУНКЦІЇ ДЛЯ ПАМ'ЯТІ ТА НОТАТОК ---

def get_chat_history_service(session_id: str) -> list[dict[str, str]] | None:
    return chat_histories.get(session_id)


def delete_chat_history_service(session_id: str) -> bool:
    if session_id not in chat_histories:
        return False
    chat_histories.pop(session_id, None)
    return True


def get_alerts_service() -> list[str]:
    return saved_alerts


# --- ОСНОВНІ AI-ФУНКЦІЇ, ЯКІ ВИКЛИКАЄ main.py ---

async def ask_ai_service(request: AIRequest) -> dict:
    completion = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": request.system_prompt},
            {"role": "user", "content": request.prompt},
        ],
        temperature=request.temperature,
    )
    return {
        "prompt": request.prompt,
        "answer": completion.choices[0].message.content,
        "tokens_used": completion.usage.total_tokens if completion.usage else None,
    }

async def _extract_structured_data(system_prompt: str, user_text: str, schema: type[BaseModel]):
    completion = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        response_format={"type": "json_object"},
        temperature=0.0,
    )
    raw_json = completion.choices[0].message.content
    if not raw_json:
        raise ValueError("AI повернув порожню відповідь")
    return schema.model_validate_json(raw_json)

async def translate_service(request: TranslateRequest) -> dict:
    completion = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": f"You are a professional translator. Translate the user's text into {request.target_language}. Return ONLY the translation, no extra words.",
            },
            {"role": "user", "content": request.text},
        ],
    )
    return {
        "original": request.text,
        "language": request.target_language,
        "translation": completion.choices[0].message.content,
    }


async def parallel_service(prompt: str) -> dict:
    start = time.perf_counter()
    res1, res2 = await asyncio.gather(
        client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "Поясни тему простими словами, поверни короткий текст (2-3 речення)"},
                {"role": "user", "content": prompt},
            ],
        ),
        client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "Придумай 3 хештега до цієї теми"},
                {"role": "user", "content": prompt},
            ],
        ),
    )
    elapsed = time.perf_counter() - start
    return {
        "explanation": res1.choices[0].message.content,
        "hashtags": res2.choices[0].message.content,
        "elapsed_time": round(elapsed, 2),
    }


async def chat_service(request: ChatRequest) -> dict:
    if request.session_id not in chat_histories:
        chat_histories[request.session_id] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    chat_histories[request.session_id].append(
        {"role": "user", "content": request.message}
    )

    try:
        trimmed_messages = get_trimmed_history(chat_histories[request.session_id])
        completion = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=trimmed_messages,
            temperature=request.temperature,
        )
        reply = completion.choices[0].message.content or ""

        chat_histories[request.session_id].append(
            {"role": "assistant", "content": reply}
        )
        return {
            "session_id": request.session_id,
            "reply": reply,
            "messages_in_history": len(chat_histories[request.session_id]),
        }
    except Exception:
        chat_histories[request.session_id].pop()
        raise  # Прокидаємо помилку далі у main.py, щоб там віддати HTTPException


async def analyze_feedback_service(text: str) -> FeedbackAnalysis:
    return await _extract_structured_data(ANALYZE_SYSTEM_PROMPT, text, FeedbackAnalysis)


async def parse_vacancy_service(text: str) -> VacancyInfo:
    completion = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": PARSE_VACANCY_PROMPT},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
        temperature=0.0,
    )
    raw_json = completion.choices[0].message.content or ""
    return VacancyInfo.model_validate_json(raw_json)


async def extract_tasks_service(text: str) -> MeetingNotes:
    completion = await client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": EXTRACT_TASKS_PROMPT},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
        temperature=0.0,
    )
    raw_json = completion.choices[0].message.content or ""
    return MeetingNotes.model_validate_json(raw_json)


async def run_agent_service(prompt: str) -> dict:
    messages = [
        {"role": "system", "content": "Ти — корисний фінансовий AI-асистент. Відповідай українською."},
        {"role": "user", "content": prompt},
    ]
    max_steps = 5
    used_tools = []

    for step in range(max_steps):
        response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=tools,
        )
        assistant_msg = response.choices[0].message

        if not assistant_msg.tool_calls:
            return {
                "answer": assistant_msg.content,
                "used_tools": used_tools,
                "steps": step + 1,
            }

        messages.append(assistant_msg)
        for tool_call in assistant_msg.tool_calls:
            func_name = tool_call.function.name
            try:
                func_args = json.loads(tool_call.function.arguments or "{}")
                if not isinstance(func_args, dict):
                    raise ValueError("Аргументи мають бути JSON-об'єктом")

                if func_name in AVAILABLE_TOOLS:
                    tool_result = await AVAILABLE_TOOLS[func_name](**func_args)
                else:
                    tool_result = json.dumps({"error": "Невідомий інструмент"})4
            
            except Exception as e:
                tool_result = json.dumps({"error": f"Помилка виклику {func_name}: {str(e)}"})

            used_tools.append(func_name)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result,
            })

    raise RuntimeError("Агент перевищив ліміт кроків")