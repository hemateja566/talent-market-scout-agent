export type Confidence = "High" | "Medium" | "Low"
export type HiringOutlook = "Favourable" | "Competitive" | "Hard to fill"

export interface SkillStat {
  name: string
  count: number
  share: number
}

export interface EmployerStat {
  company: string
  count: number
}

export interface SalaryStats {
  median: number | null
  q1: number | null
  q3: number | null
  currency: string
  disclosure_share: number
  posting_count_with_salary: number
}

export interface DemandAnalysis {
  relevant_posting_count: number
  recent_posting_count: number
  top_employers: EmployerStat[]
}

export interface MarketAnalysis {
  demand: DemandAnalysis
  compensation: SalaryStats
  skills: SkillStat[]
}

export interface ReportInsight {
  text: string
  confidence: Confidence
  posting_count: number
}

export interface Recommendations {
  suggested_title: string
  salary_band: string
  top_skills: string[]
  skills_to_lead_with: string[]
}

export interface RunNotes {
  [key: string]: any
}

export interface MarketBrief {
  role: string
  location: string
  summary: string
  insights: ReportInsight[]
  recommendations: Recommendations
  hiring_outlook: HiringOutlook
  outlook_reason: string
  run_notes: RunNotes
  confidence: Confidence
  generated_at: string
}

export interface SearchRun {
  run_id: string
  status: string
  created_at: string
  updated_at?: string
  request: any
  brief?: MarketBrief
  questions?: string[]
  answers?: Record<string, string>
}

export interface Posting {
  id: string
  title: string
  company: string
  location: string
  salary_min?: number | null
  salary_max?: number | null
  salary_currency?: string
  salary_period?: string
  description?: string
  skills?: string[]
  created?: string
  url?: string
  source?: string
}
