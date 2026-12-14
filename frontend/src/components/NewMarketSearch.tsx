import { useState } from "react"
import { startSearch } from "../services/api"
import { useNavigate } from "react-router-dom"

export default function NewMarketSearch() {
  const [form, setForm] = useState({
    role: "",
    location: "",
    experience: "",
    work_mode: "hybrid",
    currency: "INR",
    target_count: 50,
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    setLoading(true)
    try {
      const res = await startSearch({
        role: form.role,
        location: form.location,
        experience: form.experience || undefined,
        work_mode: form.work_mode || undefined,
        currency: form.currency,
        target_count: form.target_count,
      })
      if (res.awaiting_user_input && res.questions) {
        navigate(`/conversation/${res.run_id}`)
      } else {
        navigate(`/report/${res.run_id}`)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start search")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">New Market Search</h1>
        <p className="text-gray-600 mt-1">
          Enter a hiring requirement. The agent will clarify anything ambiguous,
          fetch real postings, and produce a market brief.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white p-6 rounded-xl shadow border border-gray-200 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Job role</label>
            <input
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none"
              placeholder="e.g. Python Developer"
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Location</label>
            <input
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none"
              placeholder="e.g. Hyderabad"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              required
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Experience</label>
            <input
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none"
              placeholder="e.g. 2-4 years"
              value={form.experience}
              onChange={(e) => setForm({ ...form, experience: e.target.value })}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Work mode</label>
            <select
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none bg-white"
              value={form.work_mode}
              onChange={(e) => setForm({ ...form, work_mode: e.target.value })}
            >
              <option value="">Any</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="on-site">On-site</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Currency</label>
            <select
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none bg-white"
              value={form.currency}
              onChange={(e) => setForm({ ...form, currency: e.target.value })}
            >
              <option value="INR">INR (₹)</option>
              <option value="USD">USD ($)</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Target postings</label>
            <input
              type="number"
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none"
              min="1" max="500" value={form.target_count}
              onChange={(e) => setForm({ ...form, target_count: Number(e.target.value) || 50 })}
            />
          </div>
        </div>

        {error && (
          <div className="rounded-md bg-red-50 p-3 border border-red-200 text-red-800 text-sm">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full flex justify-center py-3 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-joveo-600 hover:bg-joveo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-joveo-500 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? "Starting agent..." : "Start Market Search"}
        </button>
      </form>

      <div className="mt-6 p-4 rounded-lg bg-joveo-50 border border-joveo-100">
        <h3 className="text-sm font-semibold text-joveo-900 mb-2">How it works</h3>
        <ul className="text-sm text-joveo-700 space-y-1 list-disc pl-5">
          <li>The agent checks whether your request is clear.</li>
          <li>If ambiguous, it pauses and asks 1–3 targeted questions.</li>
          <li>It plans the search, fetches real postings via the Adzuna API, and deduplicates them.</li>
          <li>It analyses demand, salary and skills, then produces a brief with confidence tags.</li>
        </ul>
      </div>
    </div>
  )
}
