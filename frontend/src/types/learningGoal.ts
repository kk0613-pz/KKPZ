import type { MaterialListItem } from './material'

export type LearningIntent = 'on_job' | 'career_switch'

export type LearningGoalStatus = 'draft' | 'confirmed'

export interface LearningGoalCreateRequest {
  intent: LearningIntent
  job_title: string
  desired_outcome: string
}

export interface LearningGoalRead {
  id: number
  intent: LearningIntent
  job_title: string
  desired_outcome: string
  status: LearningGoalStatus
  created_at: string
}

export interface LearningGoalCurrentResponse {
  goal: LearningGoalRead | null
  materials: MaterialListItem[]
  can_start_organize: boolean
}
