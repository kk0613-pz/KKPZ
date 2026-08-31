export type PlanDayPlanStatus =
  | 'no_plan'
  | 'not_started'
  | 'checkinable'
  | 'checked_in'
  | 'missed'
  | 'closed'

export type QuestionStatus = 'pending' | 'generating' | 'ready' | 'failed'

export type PracticeStatus = 'not_started' | 'in_progress' | 'completed'

export type ExamStatus = 'locked' | 'available' | 'in_progress' | 'submitted'

export type CheckinStatus = 'not_checked_in' | 'checked_in' | 'report_failed'

export interface TodayPlanDayStatus {
  plan_day_id: number | null
  calendar_date: string
  plan_status: PlanDayPlanStatus | null
  question_status: QuestionStatus | null
  practice_status: PracticeStatus | null
  exam_status: ExamStatus | null
  checkin_status: CheckinStatus | null
  streak_days: number
  knowledge_points: string[]
  job_title: string | null
  can_start_practice: boolean
  can_start_exam: boolean
  can_view_report: boolean
  can_retry_questions: boolean
  can_retry_report: boolean
}

export type QuestionGenerationState = 'generating' | 'ready' | 'failed'

export interface QuestionGenerationStatus {
  status: QuestionGenerationState
  practice_ready_count: number
  exam_ready_count: number
  required_practice_count: number
  required_exam_count: number
}
