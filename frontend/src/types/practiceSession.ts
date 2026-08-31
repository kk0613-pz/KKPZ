export type PracticeQuestionType = 'single_choice' | 'multiple_choice' | 'true_false'

export type PracticeSessionStatus = 'in_progress' | 'completed'

export interface QuestionOption {
  key: string
  text: string
}

export interface PracticeQuestionRead {
  id: number
  order_index: number
  question_type: PracticeQuestionType
  stem: string
  options: QuestionOption[]
  user_answer: string[] | null
  is_correct: boolean | null
  explanation: string | null
}

export interface PracticeSessionRead {
  id: number
  plan_day_id: number
  status: PracticeSessionStatus
  total_questions: number
  answered_count: number
  questions: PracticeQuestionRead[]
}

export interface PracticeSessionCreateRequest {
  plan_day_id: number
}

export interface PracticeAnswerSubmitRequest {
  question_id: number
  answer: string[]
}

export interface PracticeAnswerResult {
  question_id: number
  is_correct: boolean
  explanation: string
  answered_count: number
  total_questions: number
  session_status: PracticeSessionStatus
}
