import importlib
import io
import json
import os
import sqlite3
import uuid
import asyncio
from typing import List, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from openai import OpenAI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import requests


def _resolve_load_dotenv():
    try:
        module = importlib.import_module("dotenv")
        return getattr(module, "load_dotenv", lambda: None)
    except ModuleNotFoundError:  # pragma: no cover
        return lambda: None


load_dotenv = _resolve_load_dotenv()
load_dotenv()

def _load_numpy():
    try:
        return importlib.import_module("numpy")
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError(
            "numpy가 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
        ) from exc


np = _load_numpy()

def _load_pypdf():
    try:
        return importlib.import_module("pypdf")
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise RuntimeError(
            "pypdf가 설치되어 있지 않습니다. `pip install -r requirements.txt`를 실행하세요."
        ) from exc


pypdf = _load_pypdf()

# 환경변수에서 OPENAI_API_KEY 가져오기
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError("OPENAI_API_KEY 환경변수가 설정되지 않았습니다.")

DEFAULT_MODEL_NAME = "gpt-4o-mini"
model_name = os.getenv("OPENAI_MODEL_NAME") or DEFAULT_MODEL_NAME
EMBEDDING_MODEL_NAME = os.getenv("OPENAI_EMBEDDING_MODEL") or "text-embedding-3-small"
DB_PATH = os.getenv("RAG_DB_PATH") or os.path.join(os.path.dirname(__file__), "rag.db")
client = OpenAI(api_key=api_key)


class ChatRequest(BaseModel):
    message: str                      # 유저가 보낸 마지막 메시지
    history: list[dict] = []          # 이전 대화 내용 (옵션)
    use_rag: bool = True              # RAG 사용 여부
    top_k: int = 4                    # 검색할 문서 수


class ChatResponse(BaseModel):
    reply: str                        # AI가 답한 내용
    history: list[dict]               # 업데이트된 전체 대화


class IngestDocument(BaseModel):
    id: Optional[str] = None
    text: str


class IngestRequest(BaseModel):
    documents: List[IngestDocument]


class IngestResponse(BaseModel):
    inserted: int
    ids: List[str]


app = FastAPI(title="Mini ChatGPT", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발 중 임시 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row


def init_db():
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            text TEXT NOT NULL,
            embedding TEXT NOT NULL
        )
        """
    )
    conn.commit()


init_db()


def embed_texts(texts: List[str]) -> List[List[float]]:
    if not texts:
        return []
    response = client.embeddings.create(
        model=EMBEDDING_MODEL_NAME,
        input=texts,
    )
    return [item.embedding for item in response.data]


WEATHER_TOOL = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "도시 현재 날씨를 조회한다 (Open-Meteo, 무료/키 불필요).",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "도시 이름 (예: Seoul)"},
                "country": {
                    "type": "string",
                    "description": "ISO 국가코드, 선택 사항",
                    "nullable": True,
                },
            },
            "required": ["city"],
        },
    },
}


WEATHER_CODE_MAP = {
    0: "맑음",
    1: "대체로 맑음",
    2: "부분적으로 흐림",
    3: "흐림",
    45: "옅은 안개",
    48: "짙은 안개",
    51: "이슬비(약함)",
    53: "이슬비(보통)",
    55: "이슬비(강함)",
    61: "비(약함)",
    63: "비(보통)",
    65: "비(강함)",
    71: "눈(약함)",
    73: "눈(보통)",
    75: "눈(강함)",
    80: "소나기(약함)",
    81: "소나기(보통)",
    82: "소나기(강함)",
    95: "뇌우",
    96: "우박을 동반한 뇌우(약/중)",
    99: "우박을 동반한 뇌우(강함)",
}


async def fetch_weather(city: str, country: Optional[str] = None) -> dict:
    """Open-Meteo를 사용해 현재 날씨를 조회한다. API 키 불필요."""

    def _geocode():
        geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        query = city if not country else f"{city},{country}"
        params = {"name": query, "count": 1, "language": "ko", "format": "json"}
        resp = requests.get(geo_url, params=params, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results") or []
        if not results:
            raise RuntimeError("해당 위치를 찾을 수 없습니다.")
        first = results[0]
        return {
            "lat": first.get("latitude"),
            "lon": first.get("longitude"),
            "name": first.get("name"),
            "country_code": first.get("country_code"),
        }

    def _fetch(lat: float, lon: float):
        weather_url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
            "timezone": "auto",
        }
        resp = requests.get(weather_url, params=params, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        current = data.get("current") or {}
        code = current.get("weather_code")
        return {
            "temp_c": current.get("temperature_2m"),
            "feels_like_c": current.get("apparent_temperature"),
            "humidity": current.get("relative_humidity_2m"),
            "wind_speed_m_s": current.get("wind_speed_10m"),
            "weather_code": code,
            "condition": WEATHER_CODE_MAP.get(code, "알 수 없는 날씨 코드"),
        }

    def _combine():
        geo = _geocode()
        weather = _fetch(geo["lat"], geo["lon"])
        weather["city"] = geo.get("name")
        weather["country_code"] = geo.get("country_code")
        return weather

    return await asyncio.to_thread(_combine)


async def handle_tool_call(tool_call) -> dict:
    """OpenAI tool 호출을 실행해 tool 메세지 형태로 반환."""
    name = getattr(tool_call.function, "name", "")
    try:
        args = json.loads(tool_call.function.arguments or "{}")
    except Exception:
        args = {}

    try:
        if name == "get_weather":
            city = args.get("city")
            country = args.get("country")
            if not city:
                raise ValueError("city가 필요합니다.")
            result = await fetch_weather(city, country)
        else:
            result = {"error": f"알 수 없는 tool 호출: {name}"}
    except Exception as exc:  # pragma: no cover - 런타임 안전
        result = {"error": f"{name} 실패: {exc}"}

    return {
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(result, ensure_ascii=False),
    }


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def upsert_documents(documents: List[IngestDocument]) -> List[str]:
    texts = [doc.text for doc in documents]
    embeddings = embed_texts(texts)
    ids: List[str] = []

    with conn:
        for doc, embedding in zip(documents, embeddings):
            doc_id = doc.id or str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO documents (id, text, embedding)
                VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET text=excluded.text, embedding=excluded.embedding
                """,
                (doc_id, doc.text, json.dumps(embedding)),
            )
            ids.append(doc_id)
    return ids


def search_similar_documents(query: str, top_k: int = 4) -> List[str]:
    if top_k <= 0:
        return []

    query_embedding = embed_texts([query])
    if not query_embedding:
        return []

    q_vec = np.array(query_embedding[0], dtype=float)
    cursor = conn.execute("SELECT id, text, embedding FROM documents")

    scored: list[tuple[float, str]] = []
    for row in cursor.fetchall():
        try:
            emb = np.array(json.loads(row["embedding"]), dtype=float)
        except Exception:
            continue
        score = _cosine_similarity(q_vec, emb)
        scored.append((score, row["text"]))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [text for _, text in scored[:top_k]]


def build_context_block(contexts: List[str]) -> Optional[str]:
    if not contexts:
        return None
    joined = "\n\n---\n\n".join(contexts)
    return (
        "다음은 참고할 수 있는 문서 내용입니다. 질문에 답할 때 우선적으로 참조하세요.\n\n"
        f"{joined}"
    )


def prepare_chat_messages(body: ChatRequest):
    """RAG 컨텍스트를 포함한 모델 입력 메시지와, 저장용 히스토리를 분리해 반환."""
    user_message = {"role": "user", "content": body.message}
    history_only = body.history + [user_message]

    context_block = None
    if body.use_rag:
        contexts = search_similar_documents(body.message, body.top_k)
        context_block = build_context_block(contexts)

    if context_block:
        model_messages = [{"role": "system", "content": context_block}] + history_only
    else:
        model_messages = history_only

    return model_messages, history_only


def extract_text_from_pdf(data: bytes) -> str:
    reader = pypdf.PdfReader(io.BytesIO(data))
    texts: list[str] = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n\n".join(texts).strip()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
async def ingest(body: IngestRequest):
    if not body.documents:
        raise HTTPException(status_code=400, detail="documents가 비어 있습니다.")
    try:
        ids = upsert_documents(body.documents)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"임베딩/저장 실패: {exc}") from exc
    return IngestResponse(inserted=len(ids), ids=ids)


@app.post("/ingest/file", response_model=IngestResponse)
async def ingest_file(
    file: UploadFile = File(...),
    doc_id: Optional[str] = Form(default=None),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="업로드된 파일이 비어 있습니다.")

    text: str
    name = (file.filename or "").lower()
    try:
        if name.endswith(".pdf") or file.content_type == "application/pdf":
            text = extract_text_from_pdf(data)
        else:
            text = data.decode("utf-8", errors="ignore")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"파일을 읽는 중 오류: {exc}") from exc

    if not text.strip():
        raise HTTPException(status_code=400, detail="텍스트를 추출할 수 없습니다.")

    document = IngestDocument(id=doc_id, text=text)
    try:
        ids = upsert_documents([document])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"임베딩/저장 실패: {exc}") from exc

    return IngestResponse(inserted=len(ids), ids=ids)


@app.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest):
    if not api_key:
        # 이론상 위에서 이미 체크했지만, 혹시 몰라 한 번 더
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY 설정 필요")

    # RAG 컨텍스트를 포함한 모델 입력 메시지 준비
    model_messages, history_only = prepare_chat_messages(body)
    tools = [WEATHER_TOOL]

    try:
        completion = client.chat.completions.create(
            model=model_name,
            messages=model_messages,
            tools=tools,
            tool_choice="auto",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"OpenAI 호출 실패: {exc}",
        ) from exc

    message = completion.choices[0].message if completion.choices else None
    tool_calls = message.tool_calls if message else None

    # tool 호출이 필요한 경우 실행 후 한 번 더 완성 호출
    if tool_calls:
        tool_messages: list[dict] = []
        for tc in tool_calls:
            tool_messages.append(await handle_tool_call(tc))

        try:
            completion = client.chat.completions.create(
                model=model_name,
                messages=model_messages + [message] + tool_messages,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"OpenAI 재호출 실패: {exc}",
            ) from exc
        message = completion.choices[0].message if completion.choices else message

    reply = message.content if message else ""
    if not reply:
        raise HTTPException(status_code=502, detail="OpenAI 응답이 비었습니다.")

    # 히스토리에 어시스턴트 답변 추가
    history_only.append({"role": "assistant", "content": reply})

    return ChatResponse(reply=reply, history=history_only)


def _format_sse(data: dict) -> str:
    """FastAPI streaming helper to emit SSE packets."""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/chat/stream")
async def chat_stream(body: ChatRequest):
    if not api_key:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY 설정 필요")

    model_messages, history_only = prepare_chat_messages(body)
    tools = [WEATHER_TOOL]

    # 사전 호출로 tool 필요 여부 확인
    try:
        initial = client.chat.completions.create(
            model=model_name,
            messages=model_messages,
            tools=tools,
            tool_choice="auto",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI 호출 실패: {exc}") from exc

    first_message = initial.choices[0].message if initial.choices else None
    tool_calls = first_message.tool_calls if first_message else None

    tool_messages: list[dict] = []
    if tool_calls:
        for tc in tool_calls:
            tool_messages.append(await handle_tool_call(tc))
        final_messages = model_messages + [first_message] + tool_messages
    else:
        final_messages = model_messages

    def event_stream():
        aggregated = ""
        try:
            stream = client.chat.completions.create(
                model=model_name,
                messages=final_messages,
                stream=True,
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content or ""
                if not delta:
                    continue

                aggregated += delta
                yield _format_sse({"delta": delta})
        except Exception as exc:
            yield _format_sse({"error": f"OpenAI 호출 실패: {exc}"})
            return

        if not aggregated:
            yield _format_sse({"error": "OpenAI 응답이 비었습니다."})
            return

        updated_history = history_only + [{"role": "assistant", "content": aggregated}]
        yield _format_sse({"final": aggregated, "history": updated_history})
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )