export type ExamQuestionType = 'single_choice' | 'multiple_choice' | 'true_false'

export type ExamStatus = 'in_progress' | 'submitted'

export type ExamReportStatus = 'generating' | 'ready' | 'failed'

export type ExamCheckinStatus = 'not_checked_in' | 'checked_in'

export interface ExamQuestionOption {
  key: string
  text: string
}

export interface ExamQuestionRead {
  id: number
  order_index: number
  question_type: ExamQuestionType
  stem: string
  options: ExamQuestionOption[]
  user_answer: string[] | null
}

export interface ExamRead {
  id: number
  plan_day_id: number
  status: ExamStatus
  total_questions: number
  questions: ExamQuestionRead[]
}

export interface ExamCreateRequest {
  plan_day_id: number
}

export interface ExamAnswerItem {
  question_id: number
  answer: string[]
}

export interface ExamSubmitRequest {
  answers: ExamAnswerItem[]
}

export interface ExamSubmitResult {
  exam_id: number
  status: 'submitted'
  report_status: ExamReportStatus
  checkin_status: ExamCheckinStatus
  checkin_report_id: number | null
}
