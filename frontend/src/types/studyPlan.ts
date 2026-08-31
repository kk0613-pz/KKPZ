export type StudyPlanStatus = 'draft' | 'active' | 'completed' | 'abandoned'

export interface StudyPlanActive {
  id: number
  status: StudyPlanStatus
  job_title: string
  started_at: string | null
}

export interface PlanDayPreview {
  day_index: number
  calendar_date: string
  knowledge_scope: string[]
}

export interface StudyPlanDraftRead {
  id: number
  status: 'draft'
  total_days: number
  daily_practice_count: number
  daily_exam_count: number
  plan_days: PlanDayPreview[]
}

export interface StudyPlanDraftCreateRequest {
  learning_goal_id: number
}

export interface StudyPlanDraftUpdateRequest {
  total_days: number
  daily_practice_count: number
  daily_exam_count: number
}

export interface StudyPlanConfirmRequest {
  study_plan_id: number
}

export interface StudyPlanConfirmResponse {
  id: number
  status: 'active'
  total_days: number
  daily_practice_count: number
  daily_exam_count: number
  started_at: string
}

export interface StudyPlanAbandonPreview {
  plan_id: number
  will_close_dates: string[]
  will_keep_report_dates: string[]
}

export interface StudyPlanAbandonRequest {
  confirmed: boolean
}

export interface StudyPlanAbandonResponse {
  plan_id: number
  status: 'abandoned'
  closed_days_count: number
}
