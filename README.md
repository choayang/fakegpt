## FakeGPT Simple

실험용 GPT UI/백엔드 예제 프로젝트입니다. OpenAI API 키만 준비하면 빠르게 실행해볼 수 있습니다.

### 1. 의존성 설치

```bash
cd fakegpt_simple
python -m venv .venv && source .venv/bin/activate  # 선택 사항
pip install -r requirements.txt
npm install
```

### 2. OpenAI 환경변수 설정

이 프로젝트는 `.env` 파일을 자동으로 읽어 옵니다. 프로젝트 루트(`fakegpt_simple/`)에 아래 형태로 파일을 만들어 주세요.

```bash
cat <<'EOF' > .env
OPENAI_API_KEY=sk-여기에_발급받은_API_키를_붙여넣으세요
# 선택 사항: 기본값(gpt-4o-mini)을 변경하고 싶을 때만 설정
OPENAI_MODEL_NAME=gpt-4o-mini
EOF
```

`.env` 파일을 쓰지 않고 직접 환경변수를 수동으로 내보내도 됩니다.

```bash
export OPENAI_API_KEY=sk-...
export OPENAI_MODEL_NAME=gpt-4o-mini
```

### 3. 서버 실행

```bash
uvicorn app:app --reload
```

### 4. 프론트엔드 실행

```bash
npm run dev
```

브라우저에서 `http://localhost:5173` (혹은 Vite가 안내하는 주소)로 접속하고, 백엔드는 `http://127.0.0.1:8000`에서 동작합니다.

### 5. 텍스트 RAG 데이터 넣기

`uvicorn`이 켜진 상태에서 간단히 텍스트를 삽입합니다.

```bash
curl -X POST http://127.0.0.1:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "documents": [
      { "id": "guide", "text": "여기에 참고시킬 텍스트를 넣으세요." },
      { "text": "id를 생략하면 자동으로 생성됩니다." }
    ]
  }'
```

이후 프런트에서 질문하면 RAG 컨텍스트가 자동으로 붙습니다. `top_k`(기본 4)를 조정하거나 RAG를 끄고 싶으면 요청 바디에 `use_rag: false`를 넣어 호출하면 됩니다.

### 6. 파일(PDF/텍스트)로 RAG 데이터 넣기

파일 업로드로 바로 넣을 수 있습니다. PDF는 자동으로 텍스트를 추출해 저장합니다.

```bash
cd /Users/yangchoa/retry/fakegpt_simple
source .venv/bin/activate

curl -X POST http://127.0.0.1:8000/ingest/file \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/doc.pdf" \
  -F "doc_id=mydoc1"
```

- `doc_id`는 선택이며, 없으면 자동 생성됩니다.
- PDF가 아니면 업로드 파일을 UTF-8로 해석해 저장합니다.

### 참고

- `.env` 파일과 실제 OpenAI 키는 절대 버전 관리에 올리지 마세요.
- `OPENAI_MODEL_NAME`를 지정하지 않으면 자동으로 `gpt-4o-mini`가 사용됩니다.

# fakegpt
