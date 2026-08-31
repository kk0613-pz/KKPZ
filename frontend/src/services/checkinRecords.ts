import type { ApiEnvelope } from '@/types/api'
import type { ProgressCalendarRead } from '@/types/checkinRecord'
import { applyMockProgressQuery, mockGetProgressCalendar } from '@/mocks'
import api, { isMockEnabled, unwrapEnvelope } from './api'

export function applyProgressScenarioQuery(query: { closed?: unknown }): void {
  if (isMockEnabled()) {
    applyMockProgressQuery(query)
  }
}

export async function getProgressCalendar(
  year: number,
  month: number,
): Promise<ProgressCalendarRead> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockGetProgressCalendar(year, month))
  }
  const response = await api.get<ApiEnvelope<ProgressCalendarRead>>(
    '/checkin_records/progress',
    { params: { year, month } },
  )
  return unwrapEnvelope(response.data)
}
