export interface ReportQuestionResult {
  question_id: number
  order_index: number
  is_correct: boolean
  stem: string
}

export interface CheckinReportRead {
  id: number
  plan_day_id: number
  calendar_date: string
  accuracy_rate: number
  streak_days: number
  is_checked_in: boolean
  is_historical: boolean
  question_results: ReportQuestionResult[]
  weak_points: string[]
  tomorrow_preview: string | null
}
