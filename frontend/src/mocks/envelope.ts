import type { ApiErrorCode, ApiErrorEnvelope, ApiSuccessEnvelope } from '@/types/api'

export function nowIso(): string {
  return new Date().toISOString().replace(/\.\d{3}Z$/, 'Z')
}

export function successEnvelope<T>(data: T): ApiSuccessEnvelope<T> {
  return {
    code: 200,
    message: 'ok',
    data,
  }
}

export class MockHttpError extends Error {
  readonly status: number
  readonly envelope: ApiErrorEnvelope

  constructor(status: number, code: ApiErrorCode, message: string) {
    super(message)
    this.name = 'MockHttpError'
    this.status = status
    this.envelope = {
      code,
      message,
      data: null,
    }
  }
}

export function delay(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms)
  })
}
