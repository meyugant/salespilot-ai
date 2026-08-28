import { useState, useRef, useEffect } from "react";
import { Send, Sparkles, Wrench } from "lucide-react";
import Layout from "../components/layout/Layout.jsx";
import Card from "../components/ui/Card.jsx";
import Button from "../components/ui/Button.jsx";
import { assistantApi } from "../services/api.js";

const SUGGESTIONS = [
  "Show me high-value leads from Mumbai.",
  "Which industry has the highest potential deal value?",
  "Find suppliers for the highest-priority lead.",
  "Summarize today's important leads.",
];

const WELCOME_MESSAGE = {
  role: "assistant",
  content:
    "Hi, I'm the SalesPilot AI assistant. Ask me about leads, suppliers, or sales guidelines, and I'll use the right tool to look up real data before answering.",
  tools: [],
};

export default function Assistant() {
  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function sendMessage(text) {
    const content = text ?? input;
    if (!content.trim() || sending) return;

    setMessages((prev) => [...prev, { role: "user", content }]);
    setInput("");
    setSending(true);

    try {
      const res = await assistantApi.chat(content);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.answer, tools: res.tools_used || [] },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: err?.response?.data?.detail || "Sorry, something went wrong reaching the assistant. Please try again.",
          tools: [],
          isError: true,
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  return (
    <Layout title="AI Assistant">
      <Card className="flex flex-col h-[calc(100vh-9rem)] p-0">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[80%] rounded-xl px-4 py-2.5 text-sm ${
                  msg.role === "user"
                    ? "bg-brand-600 text-white"
                    : msg.isError
                    ? "bg-red-50 text-red-700 border border-red-200"
                    : "bg-slate-100 text-slate-800"
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>
                {msg.tools && msg.tools.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-slate-200/60 flex items-center gap-1.5 text-xs text-slate-500">
                    <Wrench className="w-3 h-3" />
                    AI used: {msg.tools.join(", ")}
                  </div>
                )}
              </div>
            </div>
          ))}
          {sending && (
            <div className="flex justify-start">
              <div className="bg-slate-100 text-slate-500 rounded-xl px-4 py-2.5 text-sm flex items-center gap-2">
                <Sparkles className="w-4 h-4 animate-pulse" />
                Thinking...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {messages.length <= 1 && (
          <div className="px-5 pb-3 flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => sendMessage(s)}
                className="text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-full px-3 py-1.5 hover:bg-slate-100"
              >
                {s}
              </button>
            ))}
          </div>
        )}

        <form
          onSubmit={(e) => { e.preventDefault(); sendMessage(); }}
          className="border-t border-slate-200 p-3 flex items-center gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about leads, suppliers, or sales guidelines..."
            className="flex-1 border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
            disabled={sending}
          />
          <Button type="submit" disabled={sending || !input.trim()}>
            <Send className="w-4 h-4" />
          </Button>
        </form>
      </Card>
    </Layout>
  );
}
