import { getCurrentLearner, loginLearner } from '@/services/learners'
import { getActiveStudyPlan } from '@/services/studyPlans'

export { getCurrentLearner, loginLearner }

export async function resolvePostLoginPath(): Promise<'/today' | '/setup'> {
  try {
    const active = await getActiveStudyPlan()
    return active ? '/today' : '/setup'
  } catch {
    return '/today'
  }
}
