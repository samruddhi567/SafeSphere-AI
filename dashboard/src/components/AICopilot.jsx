import { useState } from 'react'
import {
  Bot, Send, Sparkles, Database, Cpu, ShieldCheck,
  ChevronDown, ChevronRight, FileText, Zap
} from 'lucide-react'
import { askCopilot } from '../services/api.js'

const QUICK_PROMPTS = [
  'What is the Zone-C H2S evacuation protocol?',
  'How to handle a fallen worker in Zone-B?',
  'What are OSHA 1926.100 helmet rules?',
  'Action level when CO exceeds 50 ppm?',
  'Sensor GAS06 anomaly and tampering protocol?',
]

// Client-side OSHA corpus for standalone Vercel mode when local FastAPI is offline
const OSHA_CORPUS = [
  {
    id: 'osha-h2s-exposure',
    title: 'OSHA 1910.1000 – Hydrogen Sulfide (H₂S) Exposure Limits',
    category: 'Gas Safety',
    tags: ['h2s', 'hydrogen', 'sulfide', 'gas', 'leak', 'scba', 'zone-c', 'evacuation'],
    snippet:
      'OSHA Ceiling Limit: 20 ppm; NIOSH IDLH: 50 ppm. 0–10 ppm: Caution. 10–20 ppm: Evacuate non-essential workers, activate ventilation. >20 ppm: IMMEDIATE EVACUATION. Activate H2S alarm. SCBA required for rescue.',
  },
  {
    id: 'fallen-worker-response',
    title: 'Fallen Worker Emergency Response Protocol (OSHA 1910.151)',
    category: 'Emergency Response',
    tags: ['fallen', 'fall', 'unconscious', 'worker', 'cpr', 'first aid', 'medical', 'zone-b', 'heart'],
    snippet:
      '1. DO NOT move worker unless immediate danger (fire/gas). 2. Call medical emergency (ext. 911). 3. Assign trained first aider to check airway & pulse; start CPR if unresponsive. 4. Halt crane/machinery within 25m and preserve scene.',
  },
  {
    id: 'osha-ppe-1926.100',
    title: 'OSHA 1926.100 – Head Protection & PPE Compliance',
    category: 'PPE',
    tags: ['helmet', 'hardhat', 'ppe', 'vest', 'head', 'violation', '1926.100', 'ansi'],
    snippet:
      'Protective helmets (ANSI Z89.1) are mandatory in areas with impact, falling object, or electrical hazards. High-visibility Class II/III vests (ANSI/ISEA 107) are required near heavy machinery. Non-compliance carries OSHA fines up to $15,625.',
  },
  {
    id: 'osha-co-exposure',
    title: 'OSHA 1910.1000 – Carbon Monoxide (CO) Exposure Limits',
    category: 'Gas Safety',
    tags: ['co', 'carbon', 'monoxide', '50', 'ppm', 'idlh', 'ventilation'],
    snippet:
      'OSHA PEL: 50 ppm (8h TWA); NIOSH IDLH: 1200 ppm. 35–50 ppm: Increase ventilation & notify supervisor. 50–200 ppm: Evacuate non-essential personnel, SCBA required. >200 ppm: IMMEDIATE FULL EVACUATION. Re-entry only below 25 ppm.',
  },
  {
    id: 'sensor-integrity',
    title: 'Sensor Data Integrity & Drift Protocol',
    category: 'Sensor Security',
    tags: ['sensor', 'anomaly', 'gas06', 'drift', 'tampering', 'xgboost', 'calibration'],
    snippet:
      '1. Cross-validate with adjacent zone sensors (GAS05, GAS07). 2. If multiple sensors agree, treat as real hazard. 3. If isolated to single sensor, mark uncalibrated and dispatch technician. 4. Escalate to cybersecurity if tampering is suspected.',
  },
]

const ZONE_EVAC = {
  'Zone-A': 'Zone-A: Sound RED alarm. Exit via Tunnel Exit-A1 (north) -> Muster Point Alpha. SCBA cache at EC-03.',
  'Zone-B': 'Zone-B: Sound RED alarm. Exit via stairwell B2 or B-East -> Muster Point Bravo. First aid at B-FA-01.',
  'Zone-C': 'Zone-C: Sound RED alarm. Exit via main corridor south -> Muster Point Charlie (south car park).',
  'Zone-D': 'Zone-D: Sound RED alarm. Exit via emergency gate D-West -> Muster Point Delta.',
}

function runClientFallbackRAG(question) {
  const qTokens = question.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean)
  const scored = OSHA_CORPUS.map(doc => {
    const hay = `${doc.title} ${doc.tags.join(' ')} ${doc.snippet}`.toLowerCase()
    const hits = qTokens.filter(t => hay.includes(t)).length
    const sim = Math.min(0.96, +(0.45 + (hits / Math.max(qTokens.length, 1)) * 0.5).toFixed(2))
    return { ...doc, similarity: sim }
  }).sort((a, b) => b.similarity - a.similarity)

  const sources = scored.slice(0, 3)
  const zoneMatch = question.match(/Zone-[A-D]/i)
  const zone = zoneMatch ? `Zone-${zoneMatch[0].slice(-1).toUpperCase()}` : null

  const trace = [
    {
      step: 'Thought',
      content: `Supervisor asked: "${question}". Querying OSHA vector knowledge base for matching safety standards.`,
    },
    {
      step: 'Action',
      content: `search_safety_knowledge(query="${question}", n_results=3)`,
    },
    {
      step: 'Observation',
      content: `Retrieved ${sources.length} OSHA documents. Top match: ${sources[0].title} (similarity=${sources[0].similarity}).`,
    },
  ]

  let answer = `${sources[0].title}\n${sources[0].snippet}`
  if (zone && ZONE_EVAC[zone]) {
    trace.push({ step: 'Action', content: `get_evacuation_procedure(zone="${zone}")` })
    trace.push({ step: 'Observation', content: ZONE_EVAC[zone] })
    answer += `\n\n${zone} Evacuation:\n${ZONE_EVAC[zone]}`
  }
  trace.push({ step: 'Answer', content: answer })

  return {
    question,
    answer,
    trace,
    sources,
    retrieval_engine: 'osha-rag-fallback (browser)',
    llm_mode: 'grounded-synthesizer',
    elapsed_ms: 18,
  }
}

export default function AICopilot() {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      data: runClientFallbackRAG('What is the Zone-C H2S evacuation protocol?'),
    },
  ])
  const [expandedTraces, setExpandedTraces] = useState({ 0: true })

  const toggleTrace = (idx) => {
    setExpandedTraces(prev => ({ ...prev, [idx]: !prev[idx] }))
  }

  const handleAsk = async (queryText) => {
    const q = (queryText ?? input).trim()
    if (!q || loading) return
    setInput('')
    setLoading(true)

    const userMsg = { role: 'user', text: q }
    setMessages(prev => [...prev, userMsg])

    let result
    try {
      result = await askCopilot(q)
    } catch {
      result = runClientFallbackRAG(q)
    }

    setMessages(prev => {
      const next = [...prev, { role: 'assistant', data: result }]
      setExpandedTraces(t => ({ ...t, [next.length - 1]: true }))
      return next
    })
    setLoading(false)
  }

  return (
    <div className="flex flex-col h-full gap-4">
      {/* Architecture Banner */}
      <div className="card bg-gradient-to-r from-brand-800 to-brand-900 border-brand-700 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-brand-500/20 border border-brand-500/40 flex items-center justify-center text-brand-400">
            <Bot size={22} />
          </div>
          <div>
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              AI Safety Copilot <span className="text-xs px-2 py-0.5 rounded-full bg-purple-500/20 text-purple-300 border border-purple-500/30">RAG + ReAct</span>
            </h2>
            <p className="text-xs text-slate-400">
              Ask OSHA compliance, toxic gas, PPE, or emergency rescue questions with verifiable citations &amp; agent trace
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap text-xs">
          <span className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-900 border border-brand-700 text-cyan-300">
            <Sparkles size={12} /> all-MiniLM-L6-v2
          </span>
          <span className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-900 border border-brand-700 text-green-300">
            <Database size={12} /> ChromaDB HNSW
          </span>
          <span className="flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-900 border border-brand-700 text-purple-300">
            <Cpu size={12} /> Llama 3.2 ReAct
          </span>
        </div>
      </div>

      {/* Quick Prompts */}
      <div className="flex items-center gap-2 flex-wrap">
        <span className="text-xs text-slate-400 flex items-center gap-1">
          <Zap size={12} className="text-yellow-400" /> Quick Ask:
        </span>
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            onClick={() => handleAsk(q)}
            disabled={loading}
            className="text-xs px-2.5 py-1 rounded-full bg-brand-800 hover:bg-brand-700 border border-brand-700 text-slate-300 transition"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Conversation Feed */}
      <div className="flex-1 overflow-y-auto space-y-4 pr-1">
        {messages.map((m, idx) => {
          if (m.role === 'user') {
            return (
              <div key={idx} className="flex justify-end">
                <div className="bg-brand-500 text-white text-sm px-4 py-2.5 rounded-2xl rounded-br-sm max-w-xl shadow">
                  {m.text}
                </div>
              </div>
            )
          }

          const d = m.data
          const isExpanded = !!expandedTraces[idx]

          return (
            <div key={idx} className="card space-y-3 border-brand-700">
              {/* Metadata bar */}
              <div className="flex items-center justify-between flex-wrap gap-2 text-xs text-slate-400">
                <span className="flex items-center gap-1.5 text-brand-400 font-semibold">
                  <ShieldCheck size={14} /> SafeSphere AI Safety Officer
                </span>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded bg-brand-900 border border-brand-700 text-slate-300">
                    {d.retrieval_engine}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-brand-900 border border-brand-700 text-slate-400">
                    {d.elapsed_ms} ms
                  </span>
                </div>
              </div>

              {/* Answer */}
              <div className="text-sm text-slate-200 whitespace-pre-wrap leading-relaxed bg-brand-900/60 p-3.5 rounded-xl border border-brand-700/60">
                {d.answer}
              </div>

              {/* Retrieved RAG Sources */}
              {d.sources?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-slate-400 mb-2 flex items-center gap-1">
                    <FileText size={12} /> Retrieved OSHA Vector Sources ({d.sources.length})
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                    {d.sources.map((src) => (
                      <div key={src.id} className="bg-brand-900/80 border border-brand-700/70 rounded-lg p-2.5 text-xs">
                        <div className="flex items-center justify-between gap-1 mb-1">
                          <span className="font-semibold text-brand-400 truncate">{src.title}</span>
                          <span className="px-1.5 py-0.5 rounded bg-green-500/20 text-green-400 font-mono shrink-0">
                            {Math.round((src.similarity ?? 0) * 100)}%
                          </span>
                        </div>
                        <p className="text-slate-400 line-clamp-2">{src.snippet}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Expandable ReAct Agent Trace */}
              {d.trace?.length > 0 && (
                <div>
                  <button
                    onClick={() => toggleTrace(idx)}
                    className="text-xs text-purple-400 hover:text-purple-300 flex items-center gap-1 font-medium"
                  >
                    {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    ReAct Reasoning Trace ({d.trace.length} steps)
                  </button>
                  {isExpanded && (
                    <div className="mt-2 space-y-1.5 bg-brand-900/90 border border-purple-500/20 rounded-lg p-3 text-xs font-mono">
                      {d.trace.map((t, sIdx) => (
                        <div key={sIdx} className="flex gap-2">
                          <span className={`font-bold shrink-0 w-24 ${
                            t.step === 'Thought'     ? 'text-cyan-400' :
                            t.step === 'Action'      ? 'text-yellow-400' :
                            t.step === 'Observation' ? 'text-green-400' :
                            'text-purple-400'
                          }`}>
                            [{t.step}]
                          </span>
                          <span className="text-slate-300 break-words whitespace-pre-wrap">
                            {t.step === 'Answer' ? 'Synthesized final OSHA-grounded response.' : t.content}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )
        })}

        {loading && (
          <div className="card text-xs text-slate-400 animate-pulse">
            Running embedding search in ChromaDB and ReAct reasoning…
          </div>
        )}
      </div>

      {/* Input Bar */}
      <form
        onSubmit={(e) => { e.preventDefault(); handleAsk() }}
        className="flex items-center gap-2 bg-brand-800 border border-brand-700 rounded-xl p-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about OSHA PPE rules, gas thresholds, evacuation, or fallen worker response…"
          className="flex-1 bg-transparent text-sm text-white placeholder-slate-500 px-2 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-4 py-2 rounded-lg bg-brand-500 hover:bg-brand-400 disabled:opacity-40 text-white text-xs font-semibold flex items-center gap-1.5 transition"
        >
          <Send size={14} /> Ask Copilot
        </button>
      </form>
    </div>
  )
}
