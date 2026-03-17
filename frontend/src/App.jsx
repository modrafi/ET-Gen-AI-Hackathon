import { useState } from "react"
import axios from "axios"
import {
  BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, Legend, ResponsiveContainer
} from "recharts"

const API = "http://localhost:8000/api"

const COLORS = ["#2563eb", "#16a34a", "#d97706", "#dc2626", "#7c3aed"]

// ── Utility ────────────────────────────────────────────────────────────────
const fmt = (n) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(n)
const pct = (n) => `${n > 0 ? "+" : ""}${n}%`

// ── Sub-components ─────────────────────────────────────────────────────────

function Header() {
  return (
    <div className="flex items-center gap-3 mb-8">
      <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center font-bold text-blue-700 text-sm">ET</div>
      <div>
        <h1 className="text-lg font-semibold text-gray-900">MF Portfolio X-Ray</h1>
        <p className="text-xs text-gray-500">AI Money Mentor · ET AI Hackathon 2026</p>
      </div>
      <span className="ml-auto text-xs bg-green-50 text-green-700 border border-green-200 px-3 py-1 rounded-full">Free · No login needed</span>
    </div>
  )
}

function UploadZone({ onAnalyse, loading }) {
  const [dragging, setDragging] = useState(false)

  const handleFile = async (file) => {
    if (!file) return
    const form = new FormData()
    form.append("file", file)
    onAnalyse(form)
  }

  return (
    <div className="space-y-4">
      <div
        className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-colors
          ${dragging ? "border-blue-400 bg-blue-50" : "border-gray-200 hover:border-gray-300 hover:bg-gray-50"}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files[0]) }}
        onClick={() => document.getElementById("pdf-input").click()}
      >
        <div className="text-4xl mb-3">📄</div>
        <p className="font-medium text-gray-800 mb-1">Upload CAMS or KFintech statement</p>
        <p className="text-sm text-gray-500">Drag & drop your PDF · or click to browse</p>
        <input id="pdf-input" type="file" accept=".pdf" className="hidden"
          onChange={(e) => handleFile(e.target.files[0])} />
      </div>

      <div className="text-center">
        <span className="text-sm text-gray-400">— or —</span>
      </div>

      <button
        onClick={() => onAnalyse(null)}
        disabled={loading}
        className="w-full py-3 px-4 rounded-xl border border-gray-200 text-sm font-medium
          hover:bg-gray-50 transition-colors disabled:opacity-50"
      >
        {loading ? "Analysing..." : "Try with demo portfolio →"}
      </button>

      <p className="text-xs text-center text-gray-400">
        Your PDF is never stored. Processed locally and deleted immediately.
      </p>
    </div>
  )
}

function ScoreCards({ data }) {
  const cards = [
    { label: "Portfolio score", value: `${data.health_score}/100`,
      color: data.health_score >= 70 ? "text-green-600" : "text-amber-600",
      sub: data.health_score >= 70 ? "Good ↑" : "Needs work" },
    { label: "True XIRR", value: `${data.avg_xirr}%`, color: "text-gray-900",
      sub: "annualised" },
    { label: "Total gain", value: fmt(data.total_gain),
      color: data.total_gain >= 0 ? "text-green-600" : "text-red-600",
      sub: `${pct(Math.round(data.total_gain / data.total_invested * 100))} on investment` },
    { label: "Avg expense ratio", value: `${data.avg_expense_ratio}%`,
      color: data.avg_expense_ratio > 1.5 ? "text-red-600" : "text-green-600",
      sub: data.avg_expense_ratio > 1.5 ? "Switch to Direct ↓" : "Healthy" },
  ]

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
      {cards.map((c, i) => (
        <div key={i} className="bg-gray-50 rounded-xl p-4 text-center">
          <p className="text-xs text-gray-500 mb-1">{c.label}</p>
          <p className={`text-2xl font-semibold ${c.color}`}>{c.value}</p>
          <p className="text-xs text-gray-400 mt-1">{c.sub}</p>
        </div>
      ))}
    </div>
  )
}

function FundTable({ funds }) {
  return (
    <div className="bg-white border border-gray-100 rounded-2xl overflow-hidden mb-6">
      <div className="px-5 py-3 border-b border-gray-100">
        <h2 className="text-sm font-semibold text-gray-800">Your funds</h2>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 text-xs text-gray-500">
              <th className="text-left px-5 py-2 font-medium">Fund</th>
              <th className="text-right px-4 py-2 font-medium">Value</th>
              <th className="text-right px-4 py-2 font-medium">XIRR</th>
              <th className="text-right px-4 py-2 font-medium">Exp ratio</th>
              <th className="text-right px-4 py-2 font-medium">vs Benchmark</th>
            </tr>
          </thead>
          <tbody>
            {funds.map((f, i) => (
              <tr key={i} className="border-t border-gray-50 hover:bg-gray-50/50 transition-colors">
                <td className="px-5 py-3 text-gray-800 max-w-xs">
                  <p className="font-medium truncate">{f.scheme_name}</p>
                  <p className="text-xs text-gray-400">{fmt(f.invested)} invested</p>
                </td>
                <td className="px-4 py-3 text-right text-gray-800">{fmt(f.current_value)}</td>
                <td className="px-4 py-3 text-right font-medium text-green-600">{f.xirr}%</td>
                <td className={`px-4 py-3 text-right ${f.expense_ratio > 1.5 ? "text-red-500" : "text-gray-600"}`}>
                  {f.expense_ratio}%
                </td>
                <td className={`px-4 py-3 text-right font-medium ${f.alpha >= 0 ? "text-green-600" : "text-red-500"}`}>
                  {pct(f.alpha)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function Charts({ data }) {
  const allocData = Object.entries(data.allocation).map(([name, value]) => ({ name, value }))

  const xirrData = data.funds.map(f => ({
    name: f.scheme_name.split(" Fund")[0].split(" ").slice(0, 2).join(" "),
    XIRR: f.xirr,
    Benchmark: f.benchmark_return,
  }))

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
      <div className="bg-white border border-gray-100 rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-gray-800 mb-4">Asset allocation</h3>
        <ResponsiveContainer width="100%" height={200}>
          <PieChart>
            <Pie data={allocData} dataKey="value" nameKey="name" cx="50%" cy="50%"
              outerRadius={70} label={({name, value}) => `${name} ${value}%`} labelLine={false}>
              {allocData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Pie>
            <Tooltip formatter={(v) => `${v}%`} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-white border border-gray-100 rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-gray-800 mb-4">XIRR vs benchmark</h3>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={xirrData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
            <XAxis dataKey="name" tick={{ fontSize: 10 }} />
            <YAxis tick={{ fontSize: 10 }} tickFormatter={v => `${v}%`} />
            <Tooltip formatter={v => `${v}%`} />
            <Legend iconSize={10} />
            <Bar dataKey="XIRR" fill="#2563eb" radius={[3, 3, 0, 0]} />
            <Bar dataKey="Benchmark" fill="#d1d5db" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

function AIReport({ narrative }) {
  return (
    <div className="bg-blue-50 border border-blue-100 rounded-2xl p-5 mb-6">
      <div className="flex items-center gap-2 mb-3">
        <div className="w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center text-xs font-semibold text-blue-700">AI</div>
        <span className="text-sm font-semibold text-gray-800">AI Analysis</span>
        <span className="text-xs text-gray-400 ml-auto">Powered by Gemini</span>
      </div>
      <p className="text-sm text-gray-700 leading-relaxed"
        dangerouslySetInnerHTML={{ __html: narrative }} />
    </div>
  )
}

function OverlapCard({ overlap }) {
  if (!overlap.high_overlap_pairs?.length) return null

  return (
    <div className="bg-amber-50 border border-amber-100 rounded-2xl p-5 mb-6">
      <h3 className="text-sm font-semibold text-gray-800 mb-3">
        ⚠️ Overlap detected — {overlap.duplication_score}% portfolio duplication
      </h3>
      {overlap.high_overlap_pairs.slice(0, 3).map((pair, i) => (
        <div key={i} className="mb-2 last:mb-0">
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-700">{pair.fund1} ↔ {pair.fund2}</span>
            <span className="font-semibold text-amber-700">{pair.overlap_pct}% overlap</span>
          </div>
          <p className="text-xs text-gray-500 mt-0.5">
            Common stocks: {pair.common_stocks.slice(0, 3).join(", ")}...
          </p>
        </div>
      ))}
    </div>
  )
}

function ActionItems({ actions }) {
  return (
    <div className="bg-white border border-gray-100 rounded-2xl p-5 mb-6">
      <h3 className="text-sm font-semibold text-gray-800 mb-4">Recommended actions</h3>
      <div className="space-y-3">
        {actions.map((a, i) => (
          <div key={i} className="flex gap-3 pb-3 border-b border-gray-50 last:border-0 last:pb-0">
            <span className="text-base mt-0.5">{a.icon}</span>
            <div>
              <p className="text-sm font-medium text-gray-800">{a.title}</p>
              <p className="text-xs text-gray-500 mt-0.5">{a.detail}</p>
            </div>
            <span className={`ml-auto text-xs px-2 py-0.5 rounded-full h-fit mt-0.5
              ${a.priority === "high" ? "bg-red-50 text-red-600" :
                a.priority === "medium" ? "bg-amber-50 text-amber-600" :
                "bg-blue-50 text-blue-600"}`}>
              {a.priority}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Main App ───────────────────────────────────────────────────────────────

export default function App() {
  const [loading, setLoading] = useState(false)
  const [data, setData] = useState(null)
  const [error, setError] = useState("")
  const [progress, setProgress] = useState("")

  const steps = [
    "Parsing PDF statement...",
    "Calculating XIRR for each fund...",
    "Detecting stock-level overlap...",
    "Comparing against benchmarks...",
    "Generating AI insights...",
  ]

  const analyse = async (formData) => {
    setLoading(true)
    setError("")
    setData(null)

    // Show progress steps
    let idx = 0
    const iv = setInterval(() => {
      if (idx < steps.length) setProgress(steps[idx++])
    }, 600)

    try {
      let res
      if (formData) {
        res = await axios.post(`${API}/analyse`, formData, {
          headers: { "Content-Type": "multipart/form-data" }
        })
      } else {
        res = await axios.post(`${API}/analyse`)
      }
      setData(res.data)
    } catch (e) {
      setError(e.response?.data?.detail || "Something went wrong. Is the backend running?")
    } finally {
      clearInterval(iv)
      setProgress("")
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-3xl mx-auto px-4 py-8">
        <Header />

        {!data && !loading && (
          <UploadZone onAnalyse={analyse} loading={loading} />
        )}

        {loading && (
          <div className="text-center py-16">
            <div className="text-4xl mb-4 animate-pulse">🔬</div>
            <p className="text-gray-600 font-medium mb-2">{progress}</p>
            <div className="w-48 h-1 bg-gray-200 rounded mx-auto overflow-hidden">
              <div className="h-full bg-blue-500 rounded animate-[progress_3s_ease_forwards]" />
            </div>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {data && (
          <div>
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-xl font-semibold text-gray-900">
                  {data.investor_name}'s portfolio
                </h2>
                <p className="text-sm text-gray-500">
                  {fmt(data.total_value)} current value · {data.funds.length} funds
                </p>
              </div>
              <button onClick={() => setData(null)}
                className="text-sm text-gray-500 hover:text-gray-700 px-3 py-1.5 rounded-lg border border-gray-200 hover:bg-gray-50">
                ← New analysis
              </button>
            </div>

            <ScoreCards data={data} />
            <AIReport narrative={data.ai_narrative} />
            <Charts data={data} />
            <OverlapCard overlap={data.overlap} />
            <FundTable funds={data.funds} />
            <ActionItems actions={data.actions} />

            <div className="text-center text-xs text-gray-400 py-4">
              Built for ET AI Hackathon 2026 · PS 9 — AI Money Mentor
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
