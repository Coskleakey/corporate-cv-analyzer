import { useState, useRef, useCallback } from "react";

// ─── Constants ────────────────────────────────────────────────────────────────
import { analyzeCV, ApiError } from './services/api';

const SCORE_LABELS = {
  cv_score:            { label: "Overall Score",    suffix: "",  decimals: 0 },
  keyword_match_score: { label: "Keyword Match",    suffix: "%", decimals: 0 },
  impact_score:        { label: "Impact Score",     suffix: "",  decimals: 0 },
  action_verb_score:   { label: "Action Verbs",     suffix: "",  decimals: 0 },
  structure_score:     { label: "CV Structure",     suffix: "",  decimals: 0 },
};

// ─── Helpers ──────────────────────────────────────────────────────────────────
function scoreColor(n) {
  if (n >= 75) return "#16a34a";
  if (n >= 50) return "#d97706";
  return "#dc2626";
}

function scoreGrade(n) {
  if (n >= 80) return "Strong";
  if (n >= 65) return "Good";
  if (n >= 50) return "Fair";
  return "Needs Work";
}

// ─── Sub-components ───────────────────────────────────────────────────────────

function ScoreRing({ value, size = 120, stroke = 9 }) {
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const fill = ((value ?? 0) / 100) * circ;
  const color = scoreColor(value ?? 0);

  return (
    <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none"
        stroke="#e5e7eb" strokeWidth={stroke} />
      <circle cx={size / 2} cy={size / 2} r={r} fill="none"
        stroke={color} strokeWidth={stroke}
        strokeDasharray={`${fill} ${circ}`}
        strokeLinecap="round"
        style={{ transition: "stroke-dasharray 1s cubic-bezier(.4,0,.2,1)" }} />
    </svg>
  );
}

function MiniBar({ value, color }) {
  return (
    <div style={{ height: 4, background: "#f3f4f6", borderRadius: 2, overflow: "hidden" }}>
      <div style={{
        height: "100%", width: `${value ?? 0}%`,
        background: color,
        borderRadius: 2,
        transition: "width 1.2s cubic-bezier(.4,0,.2,1)",
      }} />
    </div>
  );
}

function StatCard({ field, value }) {
  const { label, suffix } = SCORE_LABELS[field];
  const color = scoreColor(value ?? 0);
  return (
    <div style={{
      border: "1px solid #e5e7eb", borderRadius: 8,
      padding: "18px 20px", background: "#fff",
      display: "flex", flexDirection: "column", gap: 10,
    }}>
      <span style={{ fontSize: 11, fontWeight: 600, letterSpacing: "0.08em",
        textTransform: "uppercase", color: "#6b7280" }}>
        {label}
      </span>
      <span style={{ fontSize: 32, fontWeight: 700, color, fontVariantNumeric: "tabular-nums" }}>
        {value ?? 0}{suffix}
      </span>
      <MiniBar value={value} color={color} />
      <span style={{ fontSize: 12, color: "#9ca3af" }}>{scoreGrade(value ?? 0)}</span>
    </div>
  );
}

function WeaknessCard({ text, index }) {
  return (
    <div style={{
      display: "flex", gap: 14, alignItems: "flex-start",
      padding: "16px 18px", borderRadius: 8,
      border: "1px solid #fecaca", background: "#fff7f7",
    }}>
      <div style={{
        minWidth: 26, height: 26, borderRadius: "50%",
        background: "#fee2e2", color: "#dc2626",
        display: "flex", alignItems: "center", justifyContent: "center",
        fontSize: 12, fontWeight: 700,
      }}>
        {index + 1}
      </div>
      <p style={{ margin: 0, fontSize: 14, color: "#374151", lineHeight: 1.6 }}>{text}</p>
    </div>
  );
}

function RewriteCard({ item }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <div style={{
      border: "1px solid #e5e7eb", borderRadius: 8,
      overflow: "hidden", background: "#fff",
    }}>
      {/* Original */}
      <div style={{ padding: "14px 18px", borderBottom: "1px solid #f3f4f6", background: "#fafafa" }}>
        <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.1em",
          textTransform: "uppercase", color: "#9ca3af", marginBottom: 6 }}>
          Original
        </div>
        <p style={{ margin: 0, fontSize: 13, color: "#6b7280", lineHeight: 1.6,
          textDecoration: "line-through", textDecorationColor: "#d1d5db" }}>
          {item.original}
        </p>
      </div>
      {/* Improved */}
      <div style={{ padding: "14px 18px", borderBottom: expanded ? "1px solid #f3f4f6" : "none" }}>
        <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.1em",
          textTransform: "uppercase", color: "#16a34a", marginBottom: 6 }}>
          Improved
        </div>
        <p style={{ margin: 0, fontSize: 13, color: "#111827", lineHeight: 1.6, fontWeight: 500 }}>
          {item.improved}
        </p>
      </div>
      {/* Reason toggle */}
      <button
        onClick={() => setExpanded(e => !e)}
        style={{
          width: "100%", padding: "10px 18px", background: "none",
          border: "none", borderTop: "1px solid #f3f4f6",
          textAlign: "left", cursor: "pointer",
          fontSize: 12, color: "#6366f1", fontWeight: 500,
          display: "flex", alignItems: "center", gap: 6,
        }}
      >
        <span style={{
          display: "inline-block",
          transform: expanded ? "rotate(90deg)" : "rotate(0deg)",
          transition: "transform 0.2s",
        }}>›</span>
        {expanded ? "Hide reason" : "Why this works"}
      </button>
      {expanded && (
        <div style={{ padding: "12px 18px", background: "#f0f9ff",
          borderTop: "1px solid #bae6fd" }}>
          <p style={{ margin: 0, fontSize: 13, color: "#0369a1", lineHeight: 1.6 }}>
            {item.reason}
          </p>
        </div>
      )}
    </div>
  );
}

function KeywordPill({ word, matched }) {
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 5,
      padding: "4px 10px", borderRadius: 100,
      fontSize: 12, fontWeight: 500,
      background: matched ? "#f0fdf4" : "#fef2f2",
      color: matched ? "#16a34a" : "#dc2626",
      border: `1px solid ${matched ? "#bbf7d0" : "#fecaca"}`,
    }}>
      <span style={{ fontSize: 9 }}>{matched ? "●" : "○"}</span>
      {word}
    </span>
  );
}

function Spinner() {
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 16, padding: "48px 0" }}>
      <div style={{
        width: 40, height: 40, borderRadius: "50%",
        border: "3px solid #e5e7eb",
        borderTopColor: "#111827",
        animation: "spin 0.75s linear infinite",
      }} />
      <p style={{ margin: 0, fontSize: 14, color: "#6b7280" }}>Analysing your CV…</p>
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

function UploadZone({ file, onChange, onClear }) {
  const inputRef = useRef();
  const [drag, setDrag] = useState(false);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    setDrag(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped?.type === "application/pdf") onChange(dropped);
  }, [onChange]);

  return (
    <div
      onClick={() => !file && inputRef.current.click()}
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={handleDrop}
      style={{
        border: `2px dashed ${drag ? "#6366f1" : file ? "#16a34a" : "#d1d5db"}`,
        borderRadius: 10,
        padding: "28px 20px",
        textAlign: "center",
        cursor: file ? "default" : "pointer",
        background: drag ? "#f5f3ff" : file ? "#f0fdf4" : "#fafafa",
        transition: "all 0.2s",
        position: "relative",
      }}
    >
      <input ref={inputRef} type="file" accept=".pdf"
        style={{ display: "none" }}
        onChange={e => onChange(e.target.files[0])} />

      {file ? (
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 12 }}>
          <span style={{ fontSize: 22 }}>📄</span>
          <div style={{ textAlign: "left" }}>
            <p style={{ margin: 0, fontSize: 14, fontWeight: 600, color: "#111827" }}>{file.name}</p>
            <p style={{ margin: 0, fontSize: 12, color: "#6b7280" }}>
              {(file.size / 1024).toFixed(1)} KB
            </p>
          </div>
          <button
            onClick={(e) => { e.stopPropagation(); onClear(); }}
            style={{
              marginLeft: "auto", background: "none", border: "1px solid #d1d5db",
              borderRadius: 6, padding: "4px 10px", cursor: "pointer",
              fontSize: 12, color: "#6b7280",
            }}
          >Remove</button>
        </div>
      ) : (
        <div>
          <p style={{ margin: "0 0 4px", fontSize: 14, fontWeight: 600, color: "#374151" }}>
            Drop your CV here or <span style={{ color: "#6366f1" }}>browse</span>
          </p>
          <p style={{ margin: 0, fontSize: 12, color: "#9ca3af" }}>PDF only · max 10 MB</p>
        </div>
      )}
    </div>
  );
}

// ─── Main App ────────────────────────────────────────────────────────────────
export default function CVAnalyzer() {
  const [file, setFile] = useState(null);
  const [jd, setJd] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState(null);

  const canSubmit = file && jd.trim().length > 20 && !loading;

  async function handleAnalyze() {
    if (!canSubmit) return;
    setLoading(true);
    setError("");
    setResults(null);

    try {
      const data = await analyzeCV(file, jd);
      setResults(data);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Check the backend is running.");
    } finally {
      setLoading(false);
    }
  }

  // ── Score fields for stat cards (excluding overall)
  const subScores = ["keyword_match_score", "impact_score", "action_verb_score", "structure_score"];

  return (
    <div style={{
      minHeight: "100vh",
      background: "#f9fafb",
      fontFamily: "'DM Sans', 'Helvetica Neue', Arial, sans-serif",
    }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=DM+Mono:wght@400;500&display=swap');
        * { box-sizing: border-box; }
        ::placeholder { color: #9ca3af; }
        textarea:focus, button:focus-visible { outline: 2px solid #6366f1; outline-offset: 2px; }
        textarea { resize: vertical; }
      `}</style>

      {/* ── Header ── */}
      <header style={{
        background: "#fff",
        borderBottom: "1px solid #e5e7eb",
        padding: "0 32px",
        display: "flex", alignItems: "center", gap: 12,
        height: 56,
      }}>
        <div style={{
          width: 28, height: 28, borderRadius: 6,
          background: "#111827",
          display: "flex", alignItems: "center", justifyContent: "center",
        }}>
          <span style={{ color: "#fff", fontSize: 14, fontWeight: 700 }}>CV</span>
        </div>
        <span style={{ fontSize: 15, fontWeight: 600, color: "#111827" }}>
          CV Analyzer
        </span>
        <span style={{
          marginLeft: 4, fontSize: 11, fontWeight: 600, letterSpacing: "0.08em",
          color: "#6b7280", textTransform: "uppercase",
          borderLeft: "1px solid #e5e7eb", paddingLeft: 12,
        }}>
          Banking & Consulting · Kenya
        </span>
      </header>

      {/* ── Body ── */}
      <main style={{ maxWidth: 960, margin: "0 auto", padding: "40px 24px 80px" }}>

        {/* ── Input panel ── */}
        {!results && (
          <div style={{
            background: "#fff", border: "1px solid #e5e7eb",
            borderRadius: 12, padding: "32px 36px",
            boxShadow: "0 1px 3px rgba(0,0,0,.06)",
          }}>
            <h1 style={{ margin: "0 0 4px", fontSize: 22, fontWeight: 700, color: "#111827" }}>
              Analyse Your CV
            </h1>
            <p style={{ margin: "0 0 32px", fontSize: 14, color: "#6b7280" }}>
              Upload your CV and paste the job description. We'll score alignment,
              flag gaps, and suggest improvements.
            </p>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
              {/* Left: upload */}
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <label style={{ fontSize: 13, fontWeight: 600, color: "#374151" }}>
                  CV / Résumé
                </label>
                <UploadZone file={file} onChange={setFile} onClear={() => setFile(null)} />
              </div>

              {/* Right: JD */}
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <label style={{ fontSize: 13, fontWeight: 600, color: "#374151" }}>
                  Job Description
                </label>
                <textarea
                  value={jd}
                  onChange={e => setJd(e.target.value)}
                  placeholder="Paste the full job description here…"
                  rows={7}
                  style={{
                    width: "100%", padding: "12px 14px",
                    border: "1px solid #d1d5db", borderRadius: 8,
                    fontSize: 13, color: "#111827", lineHeight: 1.6,
                    background: jd ? "#fff" : "#fafafa",
                    transition: "border-color 0.15s",
                    fontFamily: "inherit",
                  }}
                  onFocus={e => e.target.style.borderColor = "#6366f1"}
                  onBlur={e => e.target.style.borderColor = "#d1d5db"}
                />
                <span style={{ fontSize: 11, color: "#9ca3af", textAlign: "right" }}>
                  {jd.trim().length} characters
                </span>
              </div>
            </div>

            {/* Error */}
            {error && (
              <div style={{
                marginTop: 20, padding: "12px 16px", borderRadius: 8,
                background: "#fef2f2", border: "1px solid #fecaca",
                fontSize: 13, color: "#dc2626",
              }}>
                {error}
              </div>
            )}

            {/* Submit */}
            <div style={{ marginTop: 28, display: "flex", justifyContent: "flex-end" }}>
              <button
                onClick={handleAnalyze}
                disabled={!canSubmit}
                style={{
                  padding: "12px 32px",
                  background: canSubmit ? "#111827" : "#d1d5db",
                  color: canSubmit ? "#fff" : "#9ca3af",
                  border: "none", borderRadius: 8,
                  fontSize: 14, fontWeight: 600, cursor: canSubmit ? "pointer" : "not-allowed",
                  transition: "background 0.2s",
                  letterSpacing: "0.01em",
                }}
              >
                {loading ? "Analysing…" : "Analyse CV →"}
              </button>
            </div>
          </div>
        )}

        {/* ── Spinner ── */}
        {loading && <Spinner />}

        {/* ── Results ── */}
        {results && !loading && (
          <div style={{ display: "flex", flexDirection: "column", gap: 28 }}>

            {/* Top bar: score + reset */}
            <div style={{
              display: "flex", alignItems: "center", justifyContent: "space-between",
              flexWrap: "wrap", gap: 16,
            }}>
              <div>
                <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700, color: "#111827" }}>
                  Analysis Complete
                </h2>
                <p style={{ margin: "2px 0 0", fontSize: 13, color: "#6b7280" }}>
                  {file?.name} · {new Date().toLocaleDateString("en-KE", {
                    day: "numeric", month: "short", year: "numeric"
                  })}
                </p>
              </div>
              <button
                onClick={() => { setResults(null); setFile(null); setJd(""); setError(""); }}
                style={{
                  padding: "9px 20px", background: "#fff",
                  border: "1px solid #d1d5db", borderRadius: 8,
                  fontSize: 13, fontWeight: 500, cursor: "pointer", color: "#374151",
                }}
              >
                ← Analyse Another
              </button>
            </div>

            {/* ── Hero: Overall Score ── */}
            <div style={{
              background: "#111827", borderRadius: 12,
              padding: "32px 40px",
              display: "flex", alignItems: "center", gap: 40,
              flexWrap: "wrap",
            }}>
              <div style={{ position: "relative", display: "inline-flex",
                alignItems: "center", justifyContent: "center" }}>
                <ScoreRing value={results.cv_score} size={130} stroke={10} />
                <div style={{
                  position: "absolute", textAlign: "center",
                  transform: "rotate(0deg)",
                }}>
                  <div style={{
                    fontSize: 36, fontWeight: 700, color: "#fff",
                    fontVariantNumeric: "tabular-nums", lineHeight: 1,
                  }}>
                    {results.cv_score}
                  </div>
                  <div style={{ fontSize: 11, color: "#9ca3af", marginTop: 2 }}>/100</div>
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11, fontWeight: 600, letterSpacing: "0.1em",
                  textTransform: "uppercase", color: "#6b7280", marginBottom: 8 }}>
                  Overall CV Score
                </div>
                <div style={{ fontSize: 28, fontWeight: 700, color: "#fff", marginBottom: 6 }}>
                  {scoreGrade(results.cv_score)}
                </div>
                <div style={{ fontSize: 14, color: "#9ca3af", maxWidth: 340, lineHeight: 1.6 }}>
                  {results.cv_score >= 75
                    ? "Strong alignment with the role. Focus on the refinements below."
                    : results.cv_score >= 50
                    ? "Moderate fit. Key gaps identified — address them to stand out."
                    : "Significant gaps found. Prioritise the improvements below."}
                </div>
              </div>
            </div>

            {/* ── Sub-score cards ── */}
            <div style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
              gap: 14,
            }}>
              {subScores.map(field => (
                <StatCard key={field} field={field} value={results[field]} />
              ))}
            </div>

            {/* ── Two-column: keywords + verbs ── */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>

              {/* Keywords */}
              <div style={{
                background: "#fff", border: "1px solid #e5e7eb",
                borderRadius: 10, padding: "22px 24px",
              }}>
                <h3 style={{ margin: "0 0 4px", fontSize: 14, fontWeight: 700, color: "#111827" }}>
                  Keyword Alignment
                </h3>
                <p style={{ margin: "0 0 16px", fontSize: 12, color: "#6b7280" }}>
                  {results.matched_keywords?.length ?? 0} matched ·{" "}
                  {results.missing_keywords?.length ?? 0} missing from JD
                </p>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {results.matched_keywords?.slice(0, 12).map(w => (
                    <KeywordPill key={w} word={w} matched />
                  ))}
                  {results.missing_keywords?.slice(0, 10).map(w => (
                    <KeywordPill key={w} word={w} matched={false} />
                  ))}
                </div>
              </div>

              {/* Action verbs + impact hits */}
              <div style={{
                background: "#fff", border: "1px solid #e5e7eb",
                borderRadius: 10, padding: "22px 24px",
              }}>
                <h3 style={{ margin: "0 0 4px", fontSize: 14, fontWeight: 700, color: "#111827" }}>
                  Evidence of Impact
                </h3>
                <p style={{ margin: "0 0 16px", fontSize: 12, color: "#6b7280" }}>
                  {results.found_action_verbs?.length ?? 0} strong verbs ·{" "}
                  {results.quantified_hits?.length ?? 0} quantified achievements
                </p>
                {results.found_action_verbs?.length > 0 && (
                  <div style={{ marginBottom: 12 }}>
                    <div style={{ fontSize: 11, fontWeight: 600, color: "#9ca3af",
                      textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>
                      Action verbs found
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                      {results.found_action_verbs.map(v => (
                        <span key={v} style={{
                          padding: "3px 9px", borderRadius: 100,
                          fontSize: 12, fontWeight: 500,
                          background: "#f5f3ff", color: "#6366f1",
                          border: "1px solid #e0e7ff",
                          fontFamily: "'DM Mono', monospace",
                        }}>{v}</span>
                      ))}
                    </div>
                  </div>
                )}
                {results.quantified_hits?.length > 0 && (
                  <div>
                    <div style={{ fontSize: 11, fontWeight: 600, color: "#9ca3af",
                      textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>
                      Quantified hits
                    </div>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                      {results.quantified_hits.slice(0, 8).map((h, i) => (
                        <span key={i} style={{
                          padding: "3px 9px", borderRadius: 100,
                          fontSize: 12, fontWeight: 500,
                          background: "#f0fdf4", color: "#16a34a",
                          border: "1px solid #bbf7d0",
                          fontFamily: "'DM Mono', monospace",
                        }}>{h}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* ── LLM Analysis ── */}
            {results.analysis && (
              <>
                {/* ── 1. KEYWORD GAP ── */}
                {results.analysis.keyword_gap?.length > 0 && (
                  <section>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 14 }}>
                      <h3 style={{ margin: 0, fontSize: 15, fontWeight: 700, color: "#111827" }}>
                        Keyword Gap
                      </h3>
                      <span style={{ fontSize: 12, color: "#6b7280" }}>
                        5 corporate terms missing from your CV
                      </span>
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                      {results.analysis.keyword_gap.map((item, i) => (
                        <div key={i} style={{
                          display: "flex", gap: 14, padding: "14px 18px",
                          border: "1px solid #e0e7ff", borderRadius: 8,
                          background: "#f5f3ff",
                        }}>
                          <div style={{
                            minWidth: 28, height: 28, borderRadius: 6,
                            background: "#6366f1", color: "#fff",
                            display: "flex", alignItems: "center", justifyContent: "center",
                            fontSize: 11, fontWeight: 700, flexShrink: 0,
                          }}>{i + 1}</div>
                          <div>
                            <div style={{
                              fontSize: 13, fontWeight: 700, color: "#4338ca",
                              fontFamily: "'DM Mono', monospace", marginBottom: 4,
                            }}>
                              {item.keyword}
                            </div>
                            <div style={{ fontSize: 13, color: "#374151", lineHeight: 1.6 }}>
                              {item.why_it_matters}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </section>
                )}

                {/* ── 2. KENYAN AUDIT ── */}
                {results.analysis.kenyan_audit && (
                  <section>
                    <h3 style={{ margin: "0 0 14px", fontSize: 15, fontWeight: 700, color: "#111827" }}>
                      The Kenyan CV Audit
                    </h3>
                    <div style={{
                      padding: "20px 24px", borderRadius: 8,
                      background: "#fff", border: "1px solid #e5e7eb",
                      borderLeft: "4px solid #6366f1",
                    }}>
                      <div style={{
                        display: "flex", gap: 8, alignItems: "center", marginBottom: 10,
                      }}>
                        <span style={{
                          fontSize: 11, fontWeight: 700, letterSpacing: "0.08em",
                          textTransform: "uppercase", color: "#6366f1",
                        }}>
                          Academic vs Result-Oriented Assessment
                        </span>
                      </div>
                      <p style={{ margin: 0, fontSize: 13, color: "#374151", lineHeight: 1.8 }}>
                        {results.analysis.kenyan_audit}
                      </p>
                    </div>
                  </section>
                )}

                {/* ── 3. WEAKNESSES ── */}
                {results.analysis.weaknesses?.length > 0 && (
                  <section>
                    <h3 style={{ margin: "0 0 14px", fontSize: 15, fontWeight: 700, color: "#111827" }}>
                      Key Weaknesses
                    </h3>
                    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                      {results.analysis.weaknesses.map((w, i) => (
                        <WeaknessCard key={i} text={w} index={i} />
                      ))}
                    </div>
                  </section>
                )}

                {/* ── 4. THE REWRITE (Action + Problem + Result) ── */}
                {results.analysis.rewrite?.original && (
                  <section>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 14 }}>
                      <h3 style={{ margin: 0, fontSize: 15, fontWeight: 700, color: "#111827" }}>
                        The Rewrite
                      </h3>
                      <span style={{ fontSize: 12, color: "#6b7280" }}>
                        Action + Problem + Result formula applied to your weakest bullet
                      </span>
                    </div>
                    <div style={{ border: "1px solid #e5e7eb", borderRadius: 8, overflow: "hidden" }}>
                      {/* Original */}
                      <div style={{ padding: "16px 20px", background: "#fafafa", borderBottom: "1px solid #f3f4f6" }}>
                        <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.1em",
                          textTransform: "uppercase", color: "#9ca3af", marginBottom: 6 }}>
                          Original (weakest bullet)
                        </div>
                        <p style={{ margin: 0, fontSize: 13, color: "#6b7280", lineHeight: 1.6,
                          textDecoration: "line-through", textDecorationColor: "#d1d5db" }}>
                          {results.analysis.rewrite.original}
                        </p>
                      </div>
                      {/* Improved */}
                      <div style={{ padding: "16px 20px", background: "#f0fdf4", borderBottom: "1px solid #bbf7d0" }}>
                        <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.1em",
                          textTransform: "uppercase", color: "#16a34a", marginBottom: 6 }}>
                          Rewritten
                        </div>
                        <p style={{ margin: 0, fontSize: 13, color: "#111827", lineHeight: 1.6, fontWeight: 600 }}>
                          {results.analysis.rewrite.improved}
                        </p>
                      </div>
                      {/* Breakdown */}
                      {results.analysis.rewrite.breakdown && (
                        <div style={{ padding: "16px 20px", background: "#fff" }}>
                          <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: "0.1em",
                            textTransform: "uppercase", color: "#9ca3af", marginBottom: 12 }}>
                            Formula Breakdown
                          </div>
                          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 12 }}>
                            {[
                              { label: "Action", key: "action", color: "#6366f1", bg: "#f5f3ff" },
                              { label: "Problem", key: "problem", color: "#d97706", bg: "#fffbeb" },
                              { label: "Result", key: "result", color: "#16a34a", bg: "#f0fdf4" },
                            ].map(({ label, key, color, bg }) => (
                              <div key={key} style={{ background: bg, borderRadius: 6, padding: "10px 12px" }}>
                                <div style={{ fontSize: 10, fontWeight: 700, color, letterSpacing: "0.08em",
                                  textTransform: "uppercase", marginBottom: 4 }}>
                                  {label}
                                </div>
                                <div style={{ fontSize: 12, color: "#374151", lineHeight: 1.5 }}>
                                  {results.analysis.rewrite.breakdown[key]}
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </section>
                )}

                {/* ── 5. BULLET REWRITES ── */}
                {results.analysis.bullet_rewrites?.length > 0 && (
                  <section>
                    <h3 style={{ margin: "0 0 6px", fontSize: 15, fontWeight: 700, color: "#111827" }}>
                      More Bullet Rewrites
                    </h3>
                    <p style={{ margin: "0 0 14px", fontSize: 13, color: "#6b7280" }}>
                      Click "Why this works" to understand each improvement.
                    </p>
                    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                      {results.analysis.bullet_rewrites.map((item, i) => (
                        <RewriteCard key={i} item={item} />
                      ))}
                    </div>
                  </section>
                )}

                {/* ── 6. TONE + STRATEGIC SUMMARY ── */}
                {(results.analysis.tone_feedback || results.analysis.strategic_summary) && (
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
                    {results.analysis.tone_feedback && (
                      <div style={{
                        background: "#fff", border: "1px solid #e5e7eb",
                        borderRadius: 10, padding: "22px 24px",
                      }}>
                        <h3 style={{ margin: "0 0 10px", fontSize: 14, fontWeight: 700, color: "#111827" }}>
                          Tone & Professionalism
                        </h3>
                        <p style={{ margin: 0, fontSize: 13, color: "#374151", lineHeight: 1.7 }}>
                          {results.analysis.tone_feedback}
                        </p>
                      </div>
                    )}
                    {results.analysis.strategic_summary && (
                      <div style={{
                        background: "#fffbeb", border: "1px solid #fde68a",
                        borderRadius: 10, padding: "22px 24px",
                      }}>
                        <h3 style={{ margin: "0 0 10px", fontSize: 14, fontWeight: 700, color: "#92400e" }}>
                          Strategic Priority
                        </h3>
                        <p style={{ margin: 0, fontSize: 13, color: "#78350f", lineHeight: 1.7 }}>
                          {results.analysis.strategic_summary}
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* ── 7. NAIROBI INSIDER TIP ── */}
                {results.analysis.next_step && (
                  <div style={{
                    padding: "20px 24px", borderRadius: 8,
                    background: "#111827",
                    display: "flex", gap: 16, alignItems: "flex-start",
                  }}>
                    <div style={{
                      fontSize: 22, lineHeight: 1, flexShrink: 0, marginTop: 2,
                    }}>🇰🇪</div>
                    <div>
                      <div style={{
                        fontSize: 11, fontWeight: 700, letterSpacing: "0.1em",
                        textTransform: "uppercase", color: "#6366f1", marginBottom: 6,
                      }}>
                        Nairobi Insider Tip
                      </div>
                      <p style={{ margin: 0, fontSize: 13, color: "#e5e7eb", lineHeight: 1.8 }}>
                        {results.analysis.next_step}
                      </p>
                    </div>
                  </div>
                )}
              </>
            )}

            {/* ── CV Sections ── */}
            {results.found_sections?.length > 0 && (
              <div style={{
                background: "#fff", border: "1px solid #e5e7eb",
                borderRadius: 10, padding: "18px 24px",
                display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap",
              }}>
                <span style={{ fontSize: 13, fontWeight: 600, color: "#374151" }}>
                  Sections detected:
                </span>
                {results.found_sections.map(s => (
                  <span key={s} style={{
                    fontSize: 12, padding: "3px 10px", borderRadius: 6,
                    background: "#f3f4f6", color: "#374151", fontWeight: 500,
                  }}>✓ {s}</span>
                ))}
              </div>
            )}

            {/* Footer CTA */}
            <div style={{
              textAlign: "center", paddingTop: 12,
              borderTop: "1px solid #e5e7eb",
            }}>
              <button
                onClick={() => { setResults(null); setFile(null); setJd(""); setError(""); }}
                style={{
                  padding: "12px 32px",
                  background: "#111827", color: "#fff",
                  border: "none", borderRadius: 8,
                  fontSize: 14, fontWeight: 600, cursor: "pointer",
                }}
              >
                Analyse Another CV
              </button>
            </div>

          </div>
        )}
      </main>
    </div>
  );
}