export type ApiErrorCode =
  | 'VALIDATION_ERROR'
  | 'UNAUTHORIZED'
  | 'FORBIDDEN'
  | 'NOT_FOUND'
  | 'CONFLICT'
  | 'INTERNAL_ERROR'

export interface ApiSuccessEnvelope<T> {
  code: 200
  message: string
  data: T
}

export interface ApiErrorEnvelope {
  code: ApiErrorCode
  message: string
  data: null
}

export type ApiEnvelope<T> = ApiSuccessEnvelope<T> | ApiErrorEnvelope
