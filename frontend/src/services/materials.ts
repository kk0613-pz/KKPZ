import type { ApiEnvelope } from '@/types/api'
import type { BookMaterialCreateRequest, BookMaterialRead, DocumentMaterialRead } from '@/types/material'
import { mockAddBookMaterial, mockUploadDocument } from '@/mocks'
import api, { shouldUseMock, unwrapEnvelope } from './api'

export async function uploadDocument(
  learningGoalId: number,
  file: File,
): Promise<DocumentMaterialRead> {
  if (shouldUseMock('uploadDocument')) {
    return unwrapEnvelope(await mockUploadDocument(learningGoalId, file))
  }
  const form = new FormData()
  form.append('learning_goal_id', String(learningGoalId))
  form.append('file', file)
  const response = await api.post<ApiEnvelope<DocumentMaterialRead>>('/materials/documents', form)
  return unwrapEnvelope(response.data)
}

export async function addBookMaterial(
  request: BookMaterialCreateRequest,
): Promise<BookMaterialRead> {
  if (shouldUseMock('addBook')) {
    return unwrapEnvelope(await mockAddBookMaterial(request))
  }
  const response = await api.post<ApiEnvelope<BookMaterialRead>>('/materials/books', request)
  return unwrapEnvelope(response.data)
}
