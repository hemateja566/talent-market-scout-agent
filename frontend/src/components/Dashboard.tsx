import { useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { BarChart3, Users, Clock, CheckCircle2 } from "lucide-react"

export default function Dashboard() {
  const [stats] = useState([
    { label: "Total searches", value: "0", icon: <BarChart3 size={24} />, color: "bg-joveo-100 text-joveo-600" },
    { label: "Jobs analysed", value: "0", icon: <Users size={24} />, color: "bg-blue-100 text-blue-600" },
    { label: "Avg. salary", value: "—", icon: <Clock size={24} />, color: "bg-green-100 text-green-600" },
    { label: "Top skill", value: "—", icon: <CheckCircle2 size={24} />, color: "bg-purple-100 text-purple-600" },
  ])

  return (
    <div className="px-4 py-8 sm:px-6 lg:px-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Dashboard</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {stats.map((s) => (
          <div key={s.label} className="bg-white p-5 rounded-xl shadow border border-gray-200 flex items-center gap-4">
            <div className={`w-10 h-10 rounded-lg ${s.color} flex items-center justify-center`}>
              {s.icon}
            </div>
            <div>
              <p className="text-xs text-gray-500 uppercase font-semibold">{s.label}</p>
              <p className="text-2xl font-bold text-gray-900">{s.value}</p>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-white p-6 rounded-xl shadow border border-gray-200">
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">Recent reports</h2>
        <p className="text-gray-500 text-sm">
          No reports yet. <Link to="/search" className="text-joveo-600 hover:underline font-medium">Run your first market search</Link>.
        </p>
      </div>
    </div>
  )
}
