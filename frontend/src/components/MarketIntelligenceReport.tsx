import { useEffect, useState } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { getReport, getStatus } from "../services/api"
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell,
} from "recharts"
import { AlertTriangle, Clock, BarChart3, Users, CheckCircle2 } from "lucide-react"

const COLORS = ["#0ea5e9", "#0284c7", "#38bdf8", "#7dd3fc", "#bae6fd"]

export default function MarketIntelligenceReport() {
  const { runId } = useParams()
  const navigate = useNavigate()
  const [brief, setBrief] = useState<any>(null)
  const [markdown, setMarkdown] = useState("")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    if (!runId) return
    load()
  }, [runId])

  const load = async () => {
    try {
      const data = await getReport(runId as string)
      setBrief(data.brief)
      setMarkdown(data.markdown || "")
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load report")
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 text-center">
        <div className="animate-spin mx-auto h-12 w-12 border-4 border-joveo-200 border-t-joveo-600 rounded-full"></div>
        <p className="mt-4 text-gray-600">Building your market brief…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 text-center">
        <AlertTriangle className="mx-auto h-12 w-12 text-red-500" />
        <h2 className="mt-2 text-xl font-bold text-gray-900">Unable to load report</h2>
        <p className="text-gray-600">{error}</p>
      </div>
    )
  }

  if (!brief) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12 text-center">
        <p className="text-gray-600">Report not ready yet. <button onClick={() => navigate("/search")} className="underline">Start a new search</button></p>
      </div>
    )
  }

  const comp = brief.recommendations || {}
  const skills = (brief.market_analysis?.skills || []) as any[]
  const employers = (brief.market_analysis?.demand?.top_employers || []) as any[]
  const demand = brief.market_analysis?.demand || {}

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Market Intelligence Report</h1>
          <p className="text-gray-600">{brief.role} in {brief.location}</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => navigate("/search")}
            className="px-4 py-2 bg-white text-gray-700 border border-gray-300 rounded-md hover:bg-gray-50 text-sm"
          >
            New Search
          </button>
          <button
            onClick={() => navigator.clipboard.writeText(markdown).then(() => alert("Markdown copied"))}
            className="px-4 py-2 bg-joveo-600 text-white rounded-md hover:bg-joveo-700 text-sm"
          >
            Copy Markdown
          </button>
        </div>
      </div>

      {/* Header card: summary + confidence + outlook */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="col-span-1 lg:col-span-2 bg-white p-5 rounded-xl shadow border border-gray-200">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-2">Summary</h2>
          <p className="text-gray-800 leading-relaxed">{brief.summary}</p>
        </div>
        <div className="bg-white p-5 rounded-xl shadow border border-gray-200">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-semibold text-gray-700">Overall confidence</span>
            <span className={`px-2 py-1 rounded text-xs font-bold ${
              brief.confidence === "High"
                ? "bg-green-100 text-green-700"
                : brief.confidence === "Medium"
                ? "bg-amber-100 text-amber-700"
                : "bg-red-100 text-red-700"
            }`}>
              {brief.confidence}
            </span>
          </div>
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded bg-joveo-100 flex items-center justify-center text-joveo-600">
              <CheckCircle2 size={20} />
            </div>
            <div>
              <p className="text-sm font-semibold text-gray-900">{brief.hiring_outlook}</p>
              <p className="text-xs text-gray-500">{brief.outlook_reason}</p>
            </div>
          </div>
          <div className="text-xs text-gray-500">
            Generated {new Date(brief.generated_at).toLocaleString()}
          </div>
        </div>
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Salary distribution bar */}
        <div className="bg-white p-5 rounded-xl shadow border border-gray-200">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">Compensation</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[
                { name: "Q1 (25th)", value: brief.market_analysis?.compensation?.q1 ?? 0 },
                { name: "Median (50th)", value: brief.market_analysis?.compensation?.median ?? 0 },
                { name: "Q3 (75th)", value: brief.market_analysis?.compensation?.q3 ?? 0 },
              ]}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 text-xs text-gray-500 space-y-1">
            <div>Disclosure: {(brief.market_analysis?.compensation?.disclosure_share * 100 || 0).toFixed(0)}% of postings disclose pay</div>
            <div>Currency: {brief.market_analysis?.compensation?.currency}</div>
          </div>
        </div>

        {/* Skills pie */}
        <div className="bg-white p-5 rounded-xl shadow border border-gray-200">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">Top Skills</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Tooltip />
                <Pie
                  dataKey="count"
                  data={skills.slice(0, 6)}
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  fill="#888"
                  label
                >
                  {skills.slice(0, 6).map((entry, i) => (
                    <Cell key={`cell-${i}`} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 text-xs text-gray-500">
            {skills.slice(0, 6).map((s) => (
              <div key={s.name} className="flex justify-between">
                <span className="truncate pr-2">{s.name}</span>
                <span>{(s.share * 100).toFixed(0)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Insights */}
      <div className="mb-6">
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Insights</h2>
        <div className="space-y-3">
          {(brief.insights || []).map((ins: any, i: number) => (
            <div key={i} className="p-4 rounded-lg border border-gray-200 bg-white flex gap-3">
              <div className={`p-1.5 rounded text-xs font-bold ${
                ins.confidence === "High" ? "bg-green-100 text-green-700" :
                ins.confidence === "Medium" ? "bg-amber-100 text-amber-700" :
                "bg-red-100 text-red-700"
              }`}>
                {ins.confidence}
              </div>
              <div className="flex-1">
                <p className="text-gray-800">{ins.text}</p>
                <p className="text-xs text-gray-500 mt-1">{ins.posting_count} posting(s) behind this insight</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Recommendations */}
      <div className="mb-6">
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Recommendations</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="p-4 rounded-lg border border-gray-200 bg-white">
            <p className="text-xs text-gray-500 uppercase mb-1">Suggested job title</p>
            <p className="text-gray-900 font-medium">{comp.suggested_title}</p>
          </div>
          <div className="p-4 rounded-lg border border-gray-200 bg-white">
            <p className="text-xs text-gray-500 uppercase mb-1">Salary band</p>
            <p className="text-gray-900 font-medium">{comp.salary_band}</p>
          </div>
          <div className="md:col-span-2 p-4 rounded-lg border border-gray-200 bg-white">
            <p className="text-xs text-gray-500 uppercase mb-1">Skills to lead the job description with</p>
            <div className="flex flex-wrap gap-2">
              {(comp.skills_to_lead_with || []).map((s: string, i: number) => (
                <span key={i} className="px-2.5 py-1 rounded bg-joveo-50 text-joveo-700 text-xs border border-joveo-100">{s}</span>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Employers + Run notes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-5 rounded-xl shadow border border-gray-200">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Top hiring employers</h2>
          <div className="space-y-2">
            {(employers || []).map((e, i) => (
              <div key={i} className="flex justify-between items-center text-sm">
                <span className="text-gray-700">{i + 1}. {e.company}</span>
                <span className="text-joveo-600 font-medium">{e.count} posting(s)</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl shadow border border-gray-200">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-3">Run notes</h2>
          <div className="text-sm text-gray-700 space-y-2">
            <p><span className="font-semibold">Postings analysed:</span> {brief.run_notes?.postings_analysed ?? 0}</p>
            <p><span className="font-semibold">Search retries:</span> {brief.run_notes?.search_broadening_retries ?? 0}</p>
            {brief.run_notes?.questions_asked?.length && (
              <>
                <p className="font-semibold">Questions asked:</p>
                <ul className="list-disc pl-4 text-gray-600 mt-1">
                  {(brief.run_notes.questions_asked as string[]).map((q: string, i: number) => (
                    <li key={i}>{q}</li>
                  ))}
                </ul>
              </>
            )}
            {brief.run_notes?.note && (
              <p className="mt-2 text-xs text-gray-500 italic">{brief.run_notes.note}</p>
            )}
          </div>
        </div>
      </div>

      <div className="mt-8 p-4 rounded-lg border border-gray-200 bg-gray-50 text-xs text-gray-500">
        <p className="mb-1">About this report</p>
        <p>Every figure traces back to real job postings collected by the agent. Salaries are normalized to annual in the selected currency and computed with NumPy (median/Q1/Q3); skills are normalized and counted once per posting. The hiring outlook is a rule-based market estimate, not a proven prediction of candidate availability or time-to-hire.</p>
      </div>
    </div>
  )
}
