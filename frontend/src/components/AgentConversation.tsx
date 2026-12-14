import { useState, useEffect } from "react"
import { useParams, useNavigate } from "react-router-dom"
import { startSearch, resumeSearch, getStatus } from "../services/api"

export default function AgentConversation() {
  const { runId } = useParams()
  const navigate = useNavigate()
  const [questions, setQuestions] = useState<string[]>([])
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [status, setStatus] = useState<string>("")
  const [awaiting, setAwaiting] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState("")
  const [message, setMessage] = useState("")

  // If no runId yet, start a fresh search with placeholder data from query
  useEffect(() => {
    if (!runId) return
    loadStatus()
  }, [runId])

  const loadStatus = async () => {
    try {
      const s = await getStatus(runId as string)
      setStatus(s.status)
      setAwaiting(Boolean(s.awaiting_user_input))
      if (s.questions) setQuestions(s.questions)
      if (s.brief) {
        navigate(`/report/${runId}`)
      }
    } catch (err) {
      setError("Failed to load status")
    }
  }

  const startFresh = async () => {
    setLoading(true)
    try {
      const res = await startSearch({
        role: "",
        location: "",
        currency: "INR",
        target_count: 50,
      })
      if (res.run_id) {
        navigate(`/conversation/${res.run_id}`)
        setQuestions(res.questions || [])
        setAwaiting(res.awaiting_user_input || false)
        setMessage(res.message)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start")
    } finally {
      setLoading(false)
    }
  }

  const submitAnswers = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = await resumeSearch(runId as string, answers)
      setStatus(res.status)
      setAwaiting(Boolean(res.awaiting_user_input))
      setMessage(res.message)
      if (!res.awaiting_user_input) {
        navigate(`/report/${runId}`)
      } else {
        if (res.questions) setQuestions(res.questions)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resume")
    } finally {
      setLoading(false)
    }
  }

  if (!runId) {
    return (
      <div className="max-w-xl mx-auto px-4 py-12 text-center">
        <h1 className="text-2xl font-bold text-gray-900 mb-2">Agent Conversation</h1>
        <p className="text-gray-600 mb-6">Start a new search to begin the agent conversation.</p>
        <button
          onClick={startFresh}
          disabled={loading}
          className="px-4 py-2 bg-joveo-600 text-white rounded-md hover:bg-joveo-700 disabled:opacity-50"
        >
          {loading ? "Starting..." : "Start New Search"}
        </button>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
      <div className="flex items-center gap-2 mb-6">
        <h1 className="text-2xl font-bold text-gray-900">AI Agent Conversation</h1>
        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
          awaiting ? "bg-amber-100 text-amber-700" : "bg-green-100 text-green-700"
        }`}>
          {awaiting ? "Waiting for your answers" : "Agent complete"}
        </span>
      </div>

      <div className="bg-white p-6 rounded-xl shadow border border-gray-200">
        {error && (
          <div className="mb-4 rounded-md bg-red-50 p-3 border border-red-200 text-red-800 text-sm">{error}</div>
        )}

        {awaiting && questions.length > 0 ? (
          <>
            <div className="mb-4">
              <p className="text-sm font-medium text-gray-700 mb-2">The agent needs a little more information:</p>
              <form onSubmit={submitAnswers} className="space-y-4">
                {questions.map((q, i) => (
                  <div key={i} className="space-y-2">
                    <label className="text-sm text-gray-600">{q}</label>
                    <input
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-joveo-500 focus:border-transparent outline-none"
                      name={`q${i}`}
                      defaultValue={answers[`q${i}`] || ""}
                      onChange={(ev) =>
                        setAnswers({ ...answers, [`q${i}`]: ev.target.value })
                      }
                      required
                    />
                  </div>
                ))}
                <button
                  type="submit"
                  disabled={loading}
                  className="w-auto px-4 py-2 bg-joveo-600 text-white rounded-md hover:bg-joveo-700 disabled:opacity-50"
                >
                  {loading ? "Sending..." : "Send Answers"}
                </button>
              </form>
            </div>
            <p className="text-xs text-gray-500 mt-3">
              Answer all questions, then click Send Answers. The agent will resume on the same run.
            </p>
          </>
        ) : (
          <>
            <div className="mb-4 p-3 rounded bg-green-50 border border-green-200 text-green-800 text-sm">
              {message || "The agent has all the information it needs and is building your market brief."}
            </div>
            <div className="flex gap-3">
              <button
                onClick={() => navigate(`/report/${runId}`)}
                className="px-4 py-2 bg-joveo-600 text-white rounded-md hover:bg-joveo-700"
              >
                View Market Brief
              </button>
              <button
                onClick={() => navigate("/search")}
                className="px-4 py-2 bg-white text-gray-700 border border-gray-300 rounded-md hover:bg-gray-50"
              >
                New Search
              </button>
            </div>
          </>
        )}
      </div>

      {status && (
        <div className="mt-4 text-xs text-gray-500">Run status: {status}</div>
      )}
    </div>
  )
}
