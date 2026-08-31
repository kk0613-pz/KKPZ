import type { ApiSuccessEnvelope } from '@/types/api'
import type {
  ProgressCalendarRead,
  ProgressDayRead,
  ProgressDisplayStatus,
} from '@/types/checkinRecord'
import { delay, successEnvelope } from './envelope'
import { requireMockLearnerId } from './learners'
import { getMockPlanStatus } from './studyPlans'

const DEFAULT_PLAN_ID = 10

interface ProgressQueryFlags {
  closed?: unknown
}

let closedOverride: boolean | null = null

export function applyMockProgressQuery(query: ProgressQueryFlags): void {
  if (query.closed === '1') {
    closedOverride = true
    return
  }
  if (query.closed === '0') {
    closedOverride = false
    return
  }
  closedOverride = null
}

function isClosedScene(): boolean {
  if (closedOverride === true) return true
  if (closedOverride === false) return false
  return getMockPlanStatus() === 'abandoned'
}

function toDay(
  calendarDate: string,
  displayStatus: ProgressDisplayStatus,
  hasReport: boolean,
): ProgressDayRead {
  return {
    calendar_date: calendarDate,
    display_status: displayStatus,
    has_report: hasReport,
  }
}

function buildDays(closed: boolean): ProgressDayRead[] {
  return [
    toDay('2026-08-25', 'not_started', false),
    toDay('2026-08-26', 'not_started', false),
    toDay('2026-08-27', 'not_started', false),
    toDay('2026-08-28', 'checked_in', true),
    toDay('2026-08-29', 'missed', false),
    toDay('2026-08-30', 'checked_in', true),
    toDay('2026-08-31', closed ? 'closed' : 'checkinable', false),
  ]
}

function toCalendarRead(closed: boolean): ProgressCalendarRead {
  return {
    streak_days: 1,
    plan_id: DEFAULT_PLAN_ID,
    plan_status: closed ? 'abandoned' : 'active',
    can_abandon: !closed,
    days: buildDays(closed),
  }
}

export async function mockGetProgressCalendar(
  _year: number,
  _month: number,
): Promise<ApiSuccessEnvelope<ProgressCalendarRead>> {
  await delay(80)
  requireMockLearnerId()
  return successEnvelope(toCalendarRead(isClosedScene()))
}
