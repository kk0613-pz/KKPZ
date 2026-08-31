import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { getCurrentLearner } from '@/services/learners'
import type { LearnerPublic } from '@/types/learner'

const TOKEN_KEY = 'token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) ?? '')
  const learner = ref<LearnerPublic | null>(null)

  const isAuthenticated = computed(() => Boolean(token.value))
  const displayName = computed(() => learner.value?.display_name || learner.value?.username || '')

  function applySession(accessToken: string, current: LearnerPublic): void {
    token.value = accessToken
    learner.value = current
    localStorage.setItem(TOKEN_KEY, accessToken)
  }

  function clearSession(): void {
    token.value = ''
    learner.value = null
    localStorage.removeItem(TOKEN_KEY)
  }

  async function restoreSession(): Promise<boolean> {
    if (!token.value) return false
    try {
      const current = await getCurrentLearner()
      learner.value = current
      return true
    } catch {
      clearSession()
      return false
    }
  }

  return {
    token,
    learner,
    isAuthenticated,
    displayName,
    applySession,
    clearSession,
    restoreSession,
  }
})
