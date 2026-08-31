export interface LearnerCreateRequest {
  username: string
  password: string
}

export interface LearnerPublic {
  id: number
  username: string
  display_name: string | null
  created_at: string
}

export interface LearnerLoginRequest {
  username: string
  password: string
}

export interface LearnerLoginResponse {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  learner: LearnerPublic
}
