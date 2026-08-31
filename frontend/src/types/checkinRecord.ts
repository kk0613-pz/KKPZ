export type ProgressDisplayStatus =
  | 'not_started'
  | 'checkinable'
  | 'checked_in'
  | 'missed'
  | 'closed'

export type ProgressPlanStatus = 'active' | 'completed' | 'abandoned'

export interface ProgressDayRead {
  calendar_date: string
  display_status: ProgressDisplayStatus
  has_report: boolean
}

export interface ProgressCalendarRead {
  streak_days: number
  plan_id: number
  plan_status: ProgressPlanStatus
  can_abandon: boolean
  days: ProgressDayRead[]
}
