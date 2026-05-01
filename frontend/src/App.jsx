import { useState, useRef, useEffect } from "react"

const TOOL_LABELS = {
  get_weather: "Checking weather",
  currency_converter: "Converting currency",
  flight_time_estimator: "Estimating flight time",
  budget_calculator: "Calculating budget",
  best_travel_months: "Finding best months",
  packing_list_generator: "Generating packing list"
}

const TOOL_ICONS = {
  get_weather: "🌤",
  currency_converter: "💱",
  flight_time_estimator: "✈️",
  budget_calculator: "💰",
  best_travel_months: "📅",
  packing_list_generator: "🎒"
}

function ToolBadge({ tool, done }) {
  return (
    <div style={{
      display: "inline-flex", alignItems: "center", gap: 6,
      background: done ? "#E1F5EE" : "#FAEEDA",
      color: done ? "#0F6E56" : "#854F0B",
      border: `1px solid ${done ? "#9FE1CB" : "#FAC775"}`,
      borderRadius: 999, padding: "4px 10px",
      fontSize: 12, fontWeight: 500, margin: "3px 4px 3px 0"
    }}>
      <span style={{ fontSize: 14 }}>{TOOL_ICONS[tool]}</span>
      {TOOL_LABELS[tool] || tool}
      {done ? " ✓" : "..."}
    </div>
  )
}

function Message({ msg }) {
  if (msg.role === "user") {
    return (
      <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 16 }}>
        <div style={{
          background: "#1a1a1a", color: "#fff", borderRadius: "16px 16px 4px 16px",
          padding: "10px 16px", maxWidth: "70%", fontSize: 15, lineHeight: 1.6
        }}>{msg.content}</div>
      </div>
    )
  }

  return (
    <div style={{ marginBottom: 20 }}>
      <div style={{ fontSize: 12, color: "#999", marginBottom: 6, fontWeight: 500 }}>Travel Planner</div>
      {msg.tools && msg.tools.length > 0 && (
        <div style={{ marginBottom: 10 }}>
          {msg.tools.map((t, i) => (
            <ToolBadge key={i} tool={t.name} done={t.done} />
          ))}
        </div>
      )}
      {msg.content && (
        <div style={{
          background: "#f5f5f5", borderRadius: "4px 16px 16px 16px",
          padding: "12px 16px", fontSize: 15, lineHeight: 1.7,
          whiteSpace: "pre-wrap", color: "#1a1a1a"
        }}>{msg.content}</div>
      )}
      {msg.thinking && !msg.content && (
        <div style={{ color: "#999", fontSize: 14, fontStyle: "italic", padding: "8px 0" }}>
          Planning your trip...
        </div>
      )}
    </div>
  )
}

export default function App() {
  const [messages, setMessages] = useState([])
  const [history, setHistory] = useState([])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const examples = [
    "Plan a 7 day trip to Bali, budget 150000 INR",
    "5 days in Tokyo, budget 2000 USD",
    "Weekend in Dubai, 50000 INR budget",
  ]

  async function send(text) {
    const query = text || input.trim()
    if (!query || loading) return
    setInput("")
    setLoading(true)

    const userMsg = { role: "user", content: query }
    const assistantMsg = { role: "assistant", content: "", tools: [], thinking: true }

    setMessages(prev => [...prev, userMsg, assistantMsg])

    const newHistory = [...history, { role: "user", content: query }]

    try {
      const response = await fetch("http://127.0.0.1:8000/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: newHistory })
      })

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let fullText = ""
      let toolsUsed = []

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split("\n")

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue
          try {
            const data = JSON.parse(line.slice(6))

            if (data.type === "tool_start") {
              toolsUsed = [...toolsUsed, { name: data.tool, done: false }]
              setMessages(prev => {
                const updated = [...prev]
                updated[updated.length - 1] = {
                  ...updated[updated.length - 1],
                  tools: toolsUsed
                }
                return updated
              })
            }

            if (data.type === "tool_end") {
              toolsUsed = toolsUsed.map(t =>
                t.name === data.tool ? { ...t, done: true } : t
              )
              setMessages(prev => {
                const updated = [...prev]
                updated[updated.length - 1] = {
                  ...updated[updated.length - 1],
                  tools: toolsUsed
                }
                return updated
              })
            }

            if (data.type === "text") {
              fullText = data.content
              setMessages(prev => {
                const updated = [...prev]
                updated[updated.length - 1] = {
                  ...updated[updated.length - 1],
                  content: fullText,
                  thinking: false,
                  tools: toolsUsed
                }
                return updated
              })
            }

          } catch {}
        }
      }

      setHistory([
        ...newHistory,
        { role: "assistant", content: fullText }
      ])

    } catch (err) {
      setMessages(prev => {
        const updated = [...prev]
        updated[updated.length - 1] = {
          ...updated[updated.length - 1],
          content: "Connection error — is the backend running?",
          thinking: false
        }
        return updated
      })
    }

    setLoading(false)
  }

  return (
    <div style={{
      minHeight: "100vh", background: "#fafafa",
      display: "flex", flexDirection: "column", alignItems: "center",
      fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    }}>
      <div style={{
        width: "100%", maxWidth: 760,
        display: "flex", flexDirection: "column", height: "100vh"
      }}>

        <div style={{
          padding: "20px 24px 16px", borderBottom: "1px solid #eee",
          background: "#fff"
        }}>
          <div style={{ fontSize: 20, fontWeight: 600, color: "#1a1a1a" }}>
            AI Travel Planner
          </div>
          <div style={{ fontSize: 13, color: "#999", marginTop: 2 }}>
            Powered by Claude — tell me where you want to go
          </div>
        </div>

        <div style={{ flex: 1, overflowY: "auto", padding: "24px 24px 0" }}>
          {messages.length === 0 && (
            <div style={{ textAlign: "center", paddingTop: 60 }}>
              <div style={{ fontSize: 40, marginBottom: 12 }}>✈️</div>
              <div style={{ fontSize: 18, fontWeight: 500, color: "#1a1a1a", marginBottom: 8 }}>
                Where do you want to go?
              </div>
              <div style={{ fontSize: 14, color: "#999", marginBottom: 32 }}>
                Tell me your destination and budget — I'll plan everything
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, alignItems: "center" }}>
                {examples.map((e, i) => (
                  <button key={i} onClick={() => send(e)} style={{
                    padding: "10px 20px", borderRadius: 8, border: "1px solid #e5e5e5",
                    background: "#fff", fontSize: 14, color: "#444", cursor: "pointer",
                    transition: "all .15s"
                  }}
                  onMouseEnter={e => e.target.style.borderColor = "#aaa"}
                  onMouseLeave={e => e.target.style.borderColor = "#e5e5e5"}
                  >{e}</button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => <Message key={i} msg={msg} />)}
          <div ref={bottomRef} style={{ height: 24 }} />
        </div>

        <div style={{ padding: "16px 24px 24px", background: "#fff", borderTop: "1px solid #eee" }}>
          <div style={{ display: "flex", gap: 8 }}>
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && send()}
              placeholder="e.g. Plan a 7 day trip to Bali with 150000 INR budget..."
              disabled={loading}
              style={{
                flex: 1, padding: "12px 16px", borderRadius: 10,
                border: "1px solid #e5e5e5", fontSize: 15,
                outline: "none", fontFamily: "inherit",
                background: loading ? "#fafafa" : "#fff"
              }}
            />
            <button onClick={() => send()} disabled={loading || !input.trim()} style={{
              padding: "12px 20px", borderRadius: 10, border: "none",
              background: loading || !input.trim() ? "#e5e5e5" : "#1a1a1a",
              color: loading || !input.trim() ? "#999" : "#fff",
              fontSize: 15, fontWeight: 500, cursor: loading ? "not-allowed" : "pointer"
            }}>
              {loading ? "Planning..." : "Plan"}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}