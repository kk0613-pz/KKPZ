import type { ApiEnvelope } from '@/types/api'
import type { CheckinReportRead } from '@/types/checkinReport'
import { mockGetCheckinReportByDate, mockGetTodayCheckinReport, mockRetryTodayCheckinReport } from '@/mocks'
import api, { isMockEnabled, unwrapEnvelope } from './api'

export async function getTodayCheckinReport(): Promise<CheckinReportRead | null> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockGetTodayCheckinReport())
  }
  const response = await api.get<ApiEnvelope<CheckinReportRead | null>>('/checkin_reports/today')
  return unwrapEnvelope(response.data)
}

export async function getCheckinReportByDate(calendarDate: string): Promise<CheckinReportRead> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockGetCheckinReportByDate(calendarDate))
  }
  const response = await api.get<ApiEnvelope<CheckinReportRead>>(
    `/checkin_reports/${calendarDate}`,
  )
  return unwrapEnvelope(response.data)
}

export async function retryTodayCheckinReport(): Promise<CheckinReportRead> {
  if (isMockEnabled()) {
    return unwrapEnvelope(await mockRetryTodayCheckinReport())
  }
  const response = await api.post<ApiEnvelope<CheckinReportRead>>('/checkin_reports/today/retry')
  return unwrapEnvelope(response.data)
}
