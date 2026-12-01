
"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

type Source = {
  start_page: number;
  end_page: number;
  score: number;
  excerpt: string;
  source?: string;
};

type ApiResponse = {
  question: string;
  answer: string;
  question_type: string;
  sources: Source[];
};

export default function Home() {
  const [question, setQuestion] = useState("");
  const [response, setResponse] = useState<ApiResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [apiStatus, setApiStatus] = useState<
    "checking" | "connected" | "offline"
  >("checking");

  // Check backend connectivity
  useEffect(() => {
    const controller = new AbortController();

    fetch(`${API_URL}/`, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error("API unavailable");
        setApiStatus("connected");
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setApiStatus("offline");
        }
      });

    return () => controller.abort();
  }, []);

  // Ask the RAG assistant
  const askQuestion = async (questionText?: string) => {
    const q = (questionText ?? question).trim();

    if (!q || loading) return;

    setLoading(true);
    setError("");

    try {
      const res = await fetch(`${API_URL}/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ question: q }),
      });

      if (!res.ok) {
        throw new Error(`API error: ${res.status}`);
      }

      const data: ApiResponse = await res.json();

      setResponse(data);
      setQuestion("");
      setApiStatus("connected");
    } catch (err) {
      console.error(err);

      setError(
        "Couldn't reach the STM32 RAG API. Make sure FastAPI is running and the backend URL is configured correctly."
      );

      setApiStatus("offline");
    } finally {
      setLoading(false);
    }
  };

  // Copy answer
  const copyAnswer = async () => {
    if (!response?.answer) return;

    try {
      await navigator.clipboard.writeText(response.answer);
      setCopied(true);

      setTimeout(() => setCopied(false), 1500);
    } catch (err) {
      console.error(err);
    }
  };

  // Copy source citation
  const copySource = async (source: Source) => {
    const documentName = source.source || "STM32 Documentation";

    const pageReference =
      source.start_page === source.end_page
        ? `Page ${source.start_page}`
        : `Pages ${source.start_page}-${source.end_page}`;

    const citation = `${documentName}, ${pageReference}\n\n${source.excerpt}`;

    try {
      await navigator.clipboard.writeText(citation);
    } catch (err) {
      console.error("Unable to copy citation:", err);
    }
  };

  const suggestions = [
    "What is the role of the Program Counter in the Cortex-M3?",
    "What is the maximum SPI master-mode clock?",
    "What happens to timer clocks when the APB1 prescaler is greater than 1?",
    "What is the difference between HAL and LL drivers?",
  ];

  return (
    <main className="min-h-screen bg-[#090b0d] text-[#e9edf1]">

      {/* HEADER */}

      <header className="border-b border-white/[0.08] bg-[#0b0d0f]">
        <div className="mx-auto flex max-w-[1500px] items-center justify-between px-5 py-4 lg:px-8">

          <div className="flex items-center gap-4">
            <div className="flex h-11 w-11 items-center justify-center rounded-md border border-[#e8a33d] bg-[#e8a33d]/[0.04] font-mono text-lg font-semibold text-[#e8a33d]">
              μC
            </div>

            <div>
              <h1 className="text-[16px] font-semibold tracking-tight text-white">
                STM32 Assistant
              </h1>

              <p className="mt-0.5 font-mono text-[11px] text-white/35">
                RM0008 · PM0056 · DS5319 · UM1850
              </p>
            </div>
          </div>

          {/* LIVE API STATUS */}

          <div className="flex items-center gap-2 rounded-md border border-white/[0.12] bg-white/[0.015] px-3 py-2">
            <span
              className={`h-2 w-2 rounded-full ${
                apiStatus === "connected"
                  ? "bg-[#4ade80] shadow-[0_0_8px_rgba(74,222,128,0.5)]"
                  : apiStatus === "offline"
                  ? "bg-red-400"
                  : "bg-yellow-400"
              }`}
            />

            <span className="font-mono text-[11px] text-white/55">
              {apiStatus === "connected"
                ? "api connected"
                : apiStatus === "offline"
                ? "api offline"
                : "checking api..."}
            </span>
          </div>

        </div>
      </header>

      {/* MAIN */}

      <div className="mx-auto flex max-w-[1500px] gap-0">

        <section className="min-w-0 flex-1 px-5 py-7 lg:px-8 lg:py-9">

          {/* EMPTY STATE */}

          {!response && !loading ? (
            <div className="flex min-h-[calc(100vh-230px)] flex-col items-center justify-center">

              <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-xl border border-[#e8a33d]/30 bg-[#e8a33d]/[0.04] text-2xl text-[#e8a33d]">
                μC
              </div>

              <h2 className="text-3xl font-semibold tracking-[-0.03em] text-white">
                Ask about STM32
              </h2>

              <p className="mt-3 max-w-xl text-center text-[14px] leading-6 text-white/40">
                Ask about registers, peripherals, clocks, Cortex-M3 concepts,
                HAL/LL drivers, timing, calculations, or troubleshooting.
              </p>

              <div className="mt-9 grid w-full max-w-3xl gap-3 sm:grid-cols-2">
                {suggestions.map((item) => (
                  <button
                    key={item}
                    onClick={() => askQuestion(item)}
                    className="group rounded-lg border border-white/[0.09] bg-white/[0.015] p-4 text-left transition-all duration-200 hover:-translate-y-0.5 hover:border-[#e8a33d]/40 hover:bg-[#e8a33d]/[0.025]"
                  >
                    <div className="mb-2 font-mono text-[10px] uppercase tracking-widest text-[#e8a33d]/60">
                      Ask
                    </div>

                    <div className="text-[13px] leading-5 text-white/55 transition-colors group-hover:text-white/85">
                      {item}
                    </div>
                  </button>
                ))}
              </div>

            </div>
          ) : (
            <div className="mx-auto max-w-[1050px]">

              {/* QUESTION CARD */}

              <div className="mb-5 rounded-xl border border-white/[0.09] bg-[#101317]">
                <div className="border-l-[3px] border-[#e8a33d] px-5 py-4 lg:px-6">

                  <div className="flex items-start justify-between gap-5">
                    <div className="min-w-0">

                      <div className="mb-2 flex items-center gap-2">
                        <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-white/30">
                          Your question
                        </span>

                        {response && (
                          <>
                            <span className="h-1 w-1 rounded-full bg-white/20" />

                            <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-[#e8a33d]/70">
                              {response.question_type}
                            </span>
                          </>
                        )}
                      </div>

                      <p className="text-[15px] font-medium leading-6 text-white/90">
                        {response?.question || question}
                      </p>

                    </div>
                  </div>

                </div>
              </div>

              {/* LOADING */}

              {loading ? (
                <div className="rounded-xl border border-white/[0.09] bg-[#101317] px-6 py-8">

                  <div className="flex items-center gap-4">
                    <div className="flex gap-1.5">
                      <span className="h-2 w-2 animate-pulse rounded-full bg-[#e8a33d]" />
                      <span className="h-2 w-2 animate-pulse rounded-full bg-[#e8a33d] [animation-delay:150ms]" />
                      <span className="h-2 w-2 animate-pulse rounded-full bg-[#e8a33d] [animation-delay:300ms]" />
                    </div>

                    <span className="font-mono text-[12px] text-white/35">
                      Thinking through the documentation…
                    </span>
                  </div>

                </div>
              ) : response ? (

                /* ANSWER CARD */

                <div className="answer-card rounded-xl border border-white/[0.09] bg-[#101317]">

                  <div className="flex items-center justify-between border-b border-white/[0.08] px-6 py-4">

                    <div className="flex items-center gap-2.5">
                      <span className="flex h-7 w-7 items-center justify-center rounded-md bg-[#e8a33d]/10 text-sm text-[#e8a33d]">
                        ✦
                      </span>

                      <span className="text-[13px] font-semibold text-[#e8a33d]">
                        Answer
                      </span>
                    </div>

                    <button
                      onClick={copyAnswer}
                      className="rounded-md border border-white/[0.09] px-3 py-1.5 font-mono text-[10px] text-white/35 transition-colors hover:border-white/20 hover:text-white/70"
                    >
                      {copied ? "Copied" : "Copy"}
                    </button>

                  </div>

                  {/* MARKDOWN ANSWER */}

                  <article className="answer-markdown px-6 py-7 lg:px-8 lg:py-8">

                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        h1: ({ children }) => (
                          <h1 className="answer-h1">{children}</h1>
                        ),

                        h2: ({ children }) => (
                          <h2 className="answer-h2">{children}</h2>
                        ),

                        h3: ({ children }) => (
                          <h3 className="answer-h3">{children}</h3>
                        ),

                        p: ({ children }) => (
                          <p className="answer-p">{children}</p>
                        ),

                        strong: ({ children }) => (
                          <strong className="answer-strong">{children}</strong>
                        ),

                        em: ({ children }) => (
                          <em className="answer-em">{children}</em>
                        ),

                        ul: ({ children }) => (
                          <ul className="answer-ul">{children}</ul>
                        ),

                        ol: ({ children }) => (
                          <ol className="answer-ol">{children}</ol>
                        ),

                        li: ({ children }) => (
                          <li className="answer-li">{children}</li>
                        ),

                        blockquote: ({ children }) => (
                          <blockquote className="answer-blockquote">
                            {children}
                          </blockquote>
                        ),

                        hr: () => <hr className="answer-hr" />,

                        code: ({ className, children }) => {
                          const isBlock = Boolean(className);

                          return isBlock ? (
                            <code className="answer-code-block">
                              {children}
                            </code>
                          ) : (
                            <code className="answer-inline-code">
                              {children}
                            </code>
                          );
                        },

                        pre: ({ children }) => (
                          <pre className="answer-pre">{children}</pre>
                        ),

                        table: ({ children }) => (
                          <div className="answer-table-wrapper">
                            <table className="answer-table">
                              {children}
                            </table>
                          </div>
                        ),

                        thead: ({ children }) => (
                          <thead className="answer-thead">{children}</thead>
                        ),

                        tbody: ({ children }) => (
                          <tbody>{children}</tbody>
                        ),

                        tr: ({ children }) => (
                          <tr className="answer-tr">{children}</tr>
                        ),

                        th: ({ children }) => (
                          <th className="answer-th">{children}</th>
                        ),

                        td: ({ children }) => (
                          <td className="answer-td">{children}</td>
                        ),

                        a: ({ href, children }) => (
                          <a
                            href={href}
                            target="_blank"
                            rel="noreferrer"
                            className="answer-link"
                          >
                            {children}
                          </a>
                        ),
                      }}
                    >
                      {response.answer}
                    </ReactMarkdown>

                  </article>
                </div>
              ) : null}

              {/* ERROR */}

              {error && (
                <div className="mt-4 rounded-lg border border-red-500/20 bg-red-500/[0.04] px-4 py-3 text-[13px] text-red-300">
                  {error}
                </div>
              )}

            </div>
          )}

          {/* INPUT */}

          <div className="mx-auto mt-6 w-full max-w-[1050px]">

            <form
              onSubmit={(e) => {
                e.preventDefault();
                askQuestion();
              }}
              className="flex items-center gap-2 rounded-xl border border-white/[0.12] bg-[#0e1114] p-1.5 transition-colors focus-within:border-[#e8a33d]/40"
            >

              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Type your prompt here..."
                disabled={loading}
                className="min-w-0 flex-1 bg-transparent px-4 py-3 font-mono text-[13px] text-white outline-none placeholder:text-white/25 disabled:cursor-not-allowed disabled:opacity-50"
              />

              <button
                type="submit"
                disabled={!question.trim() || loading}
                className="rounded-lg bg-[#e8a33d] px-5 py-3 font-mono text-[12px] font-semibold text-black transition-all hover:bg-[#f0b153] disabled:cursor-not-allowed disabled:opacity-25"
              >
                {loading ? "Thinking..." : "Ask"}
              </button>

            </form>

            <p className="mt-3 text-center font-mono text-[10px] text-white/20">
              grounded in official STM32 and ARM documentation
            </p>

          </div>

        </section>

        {/* SOURCES SIDEBAR */}

        {response && (
          <aside className="hidden w-[330px] shrink-0 border-l border-white/[0.07] bg-[#0b0d0f] lg:block">

            <div className="sticky top-0 px-5 py-8">

              <div className="mb-5 flex items-center justify-between">

                <div className="flex items-center gap-2.5">
                  <span className="text-[#e8a33d]">▤</span>

                  <h3 className="text-[15px] font-semibold text-white">
                    Sources
                  </h3>
                </div>

                <span className="flex h-6 min-w-6 items-center justify-center rounded-full border border-white/[0.12] px-2 font-mono text-[10px] text-white/40">
                  {response.sources.length}
                </span>

              </div>

              <div className="space-y-3">

                {response.sources.map((source, index) => (
                  <div
                    key={`${source.start_page}-${source.end_page}-${index}`}
                    className="group rounded-xl border border-white/[0.09] bg-[#101317] p-4 transition-all duration-200 hover:border-[#e8a33d]/25"
                  >

                    <div className="mb-3 flex items-center justify-between">

                      <div className="flex items-center gap-2">
                        <span className="text-[#e8a33d]">▤</span>

                        <span className="font-mono text-[11px] font-semibold text-white/75">
                          {source.source || "STM32 Documentation"}
                        </span>
                      </div>

                      <span className="font-mono text-[10px] text-white/30">
                        p.{" "}
                        {source.start_page === source.end_page
                          ? source.start_page
                          : `${source.start_page}–${source.end_page}`}
                      </span>

                    </div>

                    <div className="mb-3 h-px bg-white/[0.07]" />

                    <p className="line-clamp-5 text-[12px] leading-5 text-white/45">
                      {source.excerpt}
                    </p>

                    <button
                      onClick={() => copySource(source)}
                      className="mt-4 w-full rounded-md border border-white/[0.1] px-3 py-2 text-left font-mono text-[10px] text-[#e8a33d] transition-colors hover:border-[#e8a33d]/30 hover:bg-[#e8a33d]/[0.04]"
                    >
                      Copy citation →
                    </button>

                  </div>
                ))}

              </div>

            </div>
          </aside>
        )}

      </div>
    </main>
  );
}
