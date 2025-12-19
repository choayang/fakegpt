import React, { useEffect, useRef, useState } from "react";

const promptCards = [
  {
    title: "코드 리뷰 요청",
    subtitle: "리팩터링할 React 훅 개선 포인트를 설명해줘",
  },
  {
    title: "학습 플래너",
    subtitle: "3주 안에 SQL 실력을 키울 커리큘럼 구성",
  },
  {
    title: "콘텐츠 생성",
    subtitle: "브랜드 뉴스레터용 요약과 CTA 작성",
  },
  {
    title: "데이터 분석",
    subtitle: "매출 CSV 업로드 후 인사이트 정리",
  },
];

const baseFont = '"Inter", "Noto Sans KR", -apple-system, system-ui, sans-serif';

const styles = {
  app: {
    display: "flex",
    minHeight: "100vh",
    backgroundColor: "#050509",
    color: "#f7f7f8",
    fontFamily: baseFont,
  },
  sidebar: {
    width: 260,
    padding: "24px 20px",
    background: "radial-gradient(circle at top, #1f1f3f 0%, #050509 60%)",
    borderRight: "1px solid rgba(255, 255, 255, 0.08)",
    display: "flex",
    flexDirection: "column",
    gap: 18,
  },
  logoRow: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    fontSize: 18,
    fontWeight: 600,
  },
  logoBadge: {
    background: "linear-gradient(120deg, #7a5af8, #22d3ee)",
    width: 26,
    height: 26,
    borderRadius: "50%",
  },
  sidebarButton: {
    background: "rgba(255, 255, 255, 0.08)",
    border: "1px solid rgba(255, 255, 255, 0.12)",
    borderRadius: 14,
    padding: "12px 14px",
    color: "#ffffff",
    fontSize: 14,
    textAlign: "left",
    cursor: "pointer",
  },
  sidebarNote: {
    fontSize: 12,
    color: "rgba(255, 255, 255, 0.55)",
    lineHeight: 1.5,
  },
  main: {
    flex: 1,
    display: "flex",
    flexDirection: "column",
    background: "linear-gradient(180deg, #13151c 0%, #090b10 100%)",
  },
  header: {
    padding: "24px 48px 12px",
    borderBottom: "1px solid rgba(255, 255, 255, 0.05)",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  headerTexts: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
  },
  headerTitle: {
    fontSize: 22,
    fontWeight: 600,
  },
  headerSub: {
    color: "rgba(255, 255, 255, 0.6)",
    fontSize: 13,
  },
  betaBadge: {
    border: "1px solid rgba(255, 255, 255, 0.2)",
    borderRadius: 999,
    padding: "6px 14px",
    fontSize: 12,
    color: "#c3c6ff",
  },
  messages: {
    flex: 1,
    overflowY: "auto",
    padding: "32px 48px",
    display: "flex",
    flexDirection: "column",
    gap: 18,
  },
  messageRow: {
    display: "flex",
    gap: 12,
    alignItems: "flex-start",
  },
  avatar: {
    width: 36,
    height: 36,
    borderRadius: "50%",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: 13,
    fontWeight: 600,
  },
  bubbleBase: {
    maxWidth: "70%",
    borderRadius: 18,
    padding: "14px 18px",
    fontSize: 15,
    lineHeight: 1.6,
  },
  assistantBubble: {
    background: "rgba(255, 255, 255, 0.04)",
    border: "1px solid rgba(255, 255, 255, 0.05)",
  },
  userBubble: {
    background:
      "linear-gradient(120deg, rgba(105, 133, 255, 0.35), rgba(68, 198, 255, 0.35))",
    border: "1px solid rgba(134, 151, 255, 0.4)",
  },
  roleLabel: {
    fontSize: 12,
    textTransform: "uppercase",
    letterSpacing: 1,
    marginBottom: 6,
    color: "rgba(255, 255, 255, 0.6)",
  },
  messageText: {
    margin: 0,
    whiteSpace: "pre-wrap",
  },
  composerShell: {
    padding: "12px 48px 32px",
  },
  composer: {
    borderRadius: 20,
    padding: 16,
    border: "1px solid rgba(255, 255, 255, 0.12)",
    background: "rgba(7, 8, 12, 0.85)",
    display: "flex",
    gap: 12,
    alignItems: "flex-end",
  },
  textarea: {
    flex: 1,
    background: "transparent",
    border: "none",
    color: "#ffffff",
    resize: "none",
    fontFamily: baseFont,
    fontSize: 15,
    lineHeight: 1.5,
    outline: "none",
  },
  sendButton: {
    background: "linear-gradient(120deg, #7c3aed, #06b6d4)",
    border: "none",
    color: "#ffffff",
    fontWeight: 600,
    padding: "12px 20px",
    borderRadius: 16,
    cursor: "pointer",
    minWidth: 90,
  },
  sendButtonDisabled: {
    opacity: 0.4,
    cursor: "not-allowed",
  },
  helperText: {
    marginTop: 10,
    fontSize: 12,
    color: "rgba(255, 255, 255, 0.5)",
    textAlign: "center",
  },
  emptyState: {
    margin: "0 auto",
    maxWidth: 720,
    textAlign: "center",
  },
  emptyTitle: {
    fontSize: 36,
    fontWeight: 700,
    marginBottom: 8,
  },
  emptySubtitle: {
    color: "rgba(255, 255, 255, 0.65)",
    fontSize: 16,
    marginBottom: 24,
  },
  promptGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
    gap: 16,
  },
  promptCard: {
    textAlign: "left",
    padding: 18,
    borderRadius: 16,
    background: "rgba(255, 255, 255, 0.04)",
    border: "1px solid rgba(255, 255, 255, 0.07)",
  },
};

function TypingDots() {
  const [dotCount, setDotCount] = useState(1);

  useEffect(() => {
    const timer = setInterval(() => {
      setDotCount((prev) => (prev === 3 ? 1 : prev + 1));
    }, 350);
    return () => clearInterval(timer);
  }, []);

  return (
    <span style={{ letterSpacing: 4, fontSize: 18, color: "#cbd5ff" }}>
      {"•".repeat(dotCount)}
    </span>
  );
}

function MessageBubble({ role, content, isTyping }) {
  const isUser = role === "user";
  const avatarStyle = {
    ...styles.avatar,
    background: isUser
      ? "linear-gradient(120deg, #1f7aff, #3fbaeb)"
      : "rgba(255, 255, 255, 0.08)",
  };

  return (
    <div
      style={{
        ...styles.messageRow,
        justifyContent: isUser ? "flex-end" : "flex-start",
      }}
    >
      {!isUser && <div style={avatarStyle}>GPT</div>}
      <div
        style={{
          ...styles.bubbleBase,
          ...(isUser ? styles.userBubble : styles.assistantBubble),
        }}
      >
        <div style={styles.roleLabel}>{isUser ? "나" : "GPT"}</div>
        {isTyping ? (
          <TypingDots />
        ) : (
          <p style={styles.messageText}>{content}</p>
        )}
      </div>
      {isUser && <div style={avatarStyle}>Me</div>}
    </div>
  );
}

function App() {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isComposing, setIsComposing] = useState(false);
  const chatScrollRef = useRef(null);
  const lastMessage = messages[messages.length - 1];
  const shouldShowTyping = isLoading && (!lastMessage || lastMessage.role !== "assistant");

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  const handleSend = async () => {
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;

    const previousHistory = messages;
    const userMessage = { role: "user", content: trimmed };
    const optimisticHistory = [...previousHistory, userMessage];

    setMessages([...optimisticHistory, { role: "assistant", content: "" }]);
    setInput("");
    setIsLoading(true);

    try {
      const response = await fetch("http://127.0.0.1:8000/chat/stream", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: trimmed,
          history: previousHistory,
        }),
      });

      if (!response.ok) {
        throw new Error("Network response was not ok");
      }
      if (!response.body) {
        throw new Error("이 브라우저는 스트리밍을 지원하지 않습니다.");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buffer = "";
      let assistantText = "";
      let hasFinalHistory = false;

      const processBuffer = () => {
        let boundary;
        while ((boundary = buffer.indexOf("\n\n")) !== -1) {
          const chunk = buffer.slice(0, boundary).trim();
          buffer = buffer.slice(boundary + 2);

          if (!chunk.startsWith("data:")) {
            continue;
          }

          const data = chunk.slice(5).trim();
          if (!data || data === "[DONE]") {
            continue;
          }

          let payload;
          try {
            payload = JSON.parse(data);
          } catch {
            continue;
          }

          if (payload.error) {
            throw new Error(payload.error);
          }

          if (payload.delta) {
            assistantText += payload.delta;
            setMessages((prev) => {
              if (prev.length === 0) return prev;
              const next = [...prev];
              next[next.length - 1] = { role: "assistant", content: assistantText };
              return next;
            });
          }

          if (payload.history && !hasFinalHistory) {
            hasFinalHistory = true;
            setMessages(
              Array.isArray(payload.history)
                ? payload.history
                : [...optimisticHistory, { role: "assistant", content: assistantText }]
            );
          }
        }
      };

      while (true) {
        const { value, done } = await reader.read();
        if (value) {
          buffer += decoder.decode(value, { stream: !done });
          processBuffer();
        }
        if (done) {
          buffer += decoder.decode();
          processBuffer();
          break;
        }
      }

      if (!hasFinalHistory) {
        setMessages([...optimisticHistory, { role: "assistant", content: assistantText }]);
      }
    } catch (error) {
      console.error("chat error:", error);
      setMessages([
        ...optimisticHistory,
        {
          role: "assistant",
          content:
            "⚠️ 응답을 불러오는 중 문제가 발생했습니다. 잠시 후 다시 시도해 주세요.",
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey && !isComposing) {
      event.preventDefault();
      handleSend();
    }
  };

  return (
    <div style={styles.app}>
      <aside style={styles.sidebar}>
        <div style={styles.logoRow}>
          <div style={styles.logoBadge}></div>
          FakeGPT Studio
        </div>
        <button style={styles.sidebarButton}>＋ 새 대화 시작</button>
        <p style={styles.sidebarNote}>
          FakeGPT는 실험적 샘플 UI이므로 대화 기록과 설정 기능은 생략했습니다. 필요한 기능만 추가해서 가볍게 사용해 보세요.
        </p>
      </aside>

      <main style={styles.main}>
        <header style={styles.header}>
          <div style={styles.headerTexts}>
            <div style={styles.headerTitle}>GPT-4o mini</div>
            <div style={styles.headerSub}>빠른 응답 · 코드 · 한국어 최적화</div>
          </div>
          <div style={styles.betaBadge}>실험적 기능</div>
        </header>

        <section style={styles.messages} ref={chatScrollRef}>
          {messages.length === 0 ? (
            <div style={styles.emptyState}>
              <div style={styles.emptyTitle}>무엇을 도와드릴까요?</div>
              <div style={styles.emptySubtitle}>
                업무, 학습, 창작까지 FakeGPT가 곁에서 도와드립니다.
              </div>
              <div style={styles.promptGrid}>
                {promptCards.map((card) => (
                  <div key={card.title} style={styles.promptCard}>
                    <div style={{ fontWeight: 600, marginBottom: 6 }}>{card.title}</div>
                    <div style={{ color: "rgba(255, 255, 255, 0.7)", fontSize: 13 }}>
                      {card.subtitle}
                    </div>
          </div>
        ))}
      </div>
            </div>
          ) : (
            <>
              {messages.map((message, idx) => (
                <MessageBubble key={`${message.role}-${idx}`} {...message} />
              ))}
              {shouldShowTyping && (
                <MessageBubble role="assistant" content="" isTyping />
              )}
            </>
          )}
        </section>

        <div style={styles.composerShell}>
          <div style={styles.composer}>
            <textarea
              style={styles.textarea}
        value={input}
              placeholder="메시지를 입력하거나 Shift + Enter로 줄바꿈"
              rows={1}
        onChange={(e) => setInput(e.target.value)}
              onCompositionStart={() => setIsComposing(true)}
              onCompositionEnd={() => setIsComposing(false)}
              onKeyDown={handleKeyDown}
            />
            <button
              style={{
                ...styles.sendButton,
                ...(isLoading || !input.trim() ? styles.sendButtonDisabled : {}),
              }}
              onClick={handleSend}
              disabled={isLoading || !input.trim()}
            >
              보내기
            </button>
          </div>
          <div style={styles.helperText}>
            ChatGPT는 오류가 있을 수 있으니 중요한 내용은 꼭 검증하세요.
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;