import { ref } from 'vue'
import { defineStore } from 'pinia'

export const useSetupStore = defineStore('setup', () => {
  const goalId = ref<number | null>(null)

  function setGoalId(id: number): void {
    goalId.value = id
  }

  function clearGoalId(): void {
    goalId.value = null
  }

  return { goalId, setGoalId, clearGoalId }
})
