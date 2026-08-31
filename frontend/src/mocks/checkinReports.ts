import type { ApiSuccessEnvelope } from '@/types/api'
import type { CheckinReportRead, ReportQuestionResult } from '@/types/checkinReport'
import { delay, MockHttpError, successEnvelope } from './envelope'
import { requireMockLearnerId } from './learners'
import { getMockCheckinProgress, getMockTodaySnapshot, setMockCheckinProgress } from './planDays'

const DEFAULT_REPORT_ID = 80
const DEFAULT_PLAN_DAY_ID = 101
const HISTORY_DATE = '2026-08-30'
const EARLIER_CHECKED_IN_DATE = '2026-08-28'
const MISSED_DATE = '2026-08-29'
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/
const NOT_CHECKED_IN = '该日未打卡，不能补记'
const NOT_CHECKED_IN_RETRY = '报告未生成，今日尚未打卡'

interface CheckinReportEntity {
  id: number
  plan_day_id: number
  calendar_date: string
  accuracy_rate: number
  streak_days: number
  question_results: ReportQuestionResult[]
  weak_points: string[]
  tomorrow_preview: string
}

const QUESTION_RESULTS: ReportQuestionResult[] = [
  {
    question_id: 901,
    order_index: 1,
    is_correct: true,
    stem: '信用风险主要指什么？',
  },
  {
    question_id: 902,
    order_index: 2,
    is_correct: false,
    stem: '贷款用途调查的目的是？',
  },
]

const REPORTS: Record<string, CheckinReportEntity> = {
  [HISTORY_DATE]: {
    id: DEFAULT_REPORT_ID,
    plan_day_id: DEFAULT_PLAN_DAY_ID,
    calendar_date: HISTORY_DATE,
    accuracy_rate: 0.8,
    streak_days: 4,
    question_results: QUESTION_RESULTS,
    weak_points: ['担保与押品的缓释作用'],
    tomorrow_preview: '集中度监管与房地产贷款政策',
  },
  [EARLIER_CHECKED_IN_DATE]: {
    id: 81,
    plan_day_id: 99,
    calendar_date: EARLIER_CHECKED_IN_DATE,
    accuracy_rate: 0.8,
    streak_days: 4,
    question_results: QUESTION_RESULTS,
    weak_points: ['担保与押品的缓释作用'],
    tomorrow_preview: '集中度监管与房地产贷款政策',
  },
}

function toReportRead(entity: CheckinReportEntity, isHistorical: boolean): CheckinReportRead {
  return {
    id: entity.id,
    plan_day_id: entity.plan_day_id,
    calendar_date: entity.calendar_date,
    accuracy_rate: entity.accuracy_rate,
    streak_days: entity.streak_days,
    is_checked_in: true,
    is_historical: isHistorical,
    question_results: entity.question_results.map((item) => ({
      question_id: item.question_id,
      order_index: item.order_index,
      is_correct: item.is_correct,
      stem: item.stem,
    })),
    weak_points: [...entity.weak_points],
    tomorrow_preview: entity.tomorrow_preview,
  }
}

function hasTodayReport(): boolean {
  if (getMockCheckinProgress() === 'checked_in') return true
  const today = getMockTodaySnapshot()
  return today.checkin_status === 'checked_in' || today.can_view_report
}

function todayReportRead(): CheckinReportRead {
  return toReportRead(REPORTS[HISTORY_DATE], false)
}

function markTodayCheckedIn(): void {
  setMockCheckinProgress('checked_in')
  localStorage.removeItem('mock-exam-scene')
  const raw = localStorage.getItem('mock-exam-session')
  if (!raw) return
  try {
    const parsed = JSON.parse(raw) as {
      status?: string
      report_status?: string
      checkin_status?: string
      checkin_report_id?: number | null
    }
    parsed.status = 'submitted'
    parsed.report_status = 'ready'
    parsed.checkin_status = 'checked_in'
    parsed.checkin_report_id = parsed.checkin_report_id ?? DEFAULT_REPORT_ID
    localStorage.setItem('mock-exam-session', JSON.stringify(parsed))
  } catch {
    localStorage.removeItem('mock-exam-session')
  }
}

export async function mockGetTodayCheckinReport(): Promise<
  ApiSuccessEnvelope<CheckinReportRead | null>
> {
  await delay(80)
  requireMockLearnerId()
  if (!hasTodayReport()) {
    return successEnvelope(null)
  }
  return successEnvelope(todayReportRead())
}

export async function mockRetryTodayCheckinReport(): Promise<ApiSuccessEnvelope<CheckinReportRead>> {
  await delay(80)
  requireMockLearnerId()
  if (hasTodayReport()) {
    return successEnvelope(todayReportRead())
  }
  const today = getMockTodaySnapshot()
  const examScene = localStorage.getItem('mock-exam-scene')
  const canRetry =
    today.can_retry_report ||
    today.checkin_status === 'report_failed' ||
    getMockCheckinProgress() === 'report_failed' ||
    examScene === 'reportfail'
  if (!canRetry) {
    throw new MockHttpError(409, 'CONFLICT', NOT_CHECKED_IN_RETRY)
  }
  markTodayCheckedIn()
  return successEnvelope(todayReportRead())
}

export async function mockGetCheckinReportByDate(
  calendarDate: string,
): Promise<ApiSuccessEnvelope<CheckinReportRead>> {
  await delay(80)
  requireMockLearnerId()
  if (!DATE_PATTERN.test(calendarDate) || calendarDate === MISSED_DATE) {
    throw new MockHttpError(404, 'NOT_FOUND', NOT_CHECKED_IN)
  }
  const stored = REPORTS[calendarDate]
  if (!stored) {
    throw new MockHttpError(404, 'NOT_FOUND', NOT_CHECKED_IN)
  }
  return successEnvelope(toReportRead(stored, true))
}
