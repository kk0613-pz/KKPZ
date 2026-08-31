<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppHeader from '@/components/AppHeader.vue'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { getTodayPlanDay } from '@/services/planDays'
import {
  completePracticeSession,
  getTodayPracticeSession,
  startPracticeSession,
  submitPracticeAnswer,
} from '@/services/practiceSessions'
import { useAuthStore } from '@/stores/auth'
import type { PracticeQuestionRead, PracticeSessionRead } from '@/types/practiceSession'

const router = useRouter()
const auth = useAuthStore()

const session = ref<PracticeSessionRead | null>(null)
const currentIndex = ref(0)
const pickedKey = ref<string | null>(null)
const submitted = ref(false)
const submitting = ref(false)
const loaded = ref(false)
const loadError = ref('')
const actionError = ref('')
const feedbackOk = ref(false)
const feedbackText = ref('')

const questions = computed(() => session.value?.questions ?? [])
const current = computed<PracticeQuestionRead | null>(
  () => questions.value[currentIndex.value] ?? null,
)
const total = computed(
  () => session.value?.total_questions ?? questions.value.length,
)
const isLast = computed(() => currentIndex.value >= total.value - 1)
const nextLabel = computed(() => (isLast.value ? '完成练习' : '下一题'))
const progressText = computed(
  () => `第 ${currentIndex.value + 1} 题 / 共 ${total.value} 题 · 练习（提交后可见解析）`,
)
const submitDisabled = computed(
  () => submitted.value || !pickedKey.value || submitting.value,
)
const nextDisabled = computed(() => !submitted.value || submitting.value)

function firstOpenIndex(items: PracticeQuestionRead[]): number {
  const open = items.findIndex((item) => item.user_answer == null)
  if (open >= 0) return open
  return Math.max(0, items.length - 1)
}

function applyQuestionState(question: PracticeQuestionRead | null): void {
  actionError.value = ''
  if (question?.user_answer?.length && question.explanation != null) {
    submitted.value = true
    pickedKey.value = question.user_answer[0] ?? null
    feedbackOk.value = Boolean(question.is_correct)
    feedbackText.value = `${question.is_correct ? '正确。' : '错误。'}${question.explanation}`
    return
  }
  submitted.value = false
  pickedKey.value = null
  feedbackOk.value = false
  feedbackText.value = ''
}

function patchLocalQuestion(result: {
  question_id: number
  is_correct: boolean
  explanation: string
  answered_count: number
  session_status: PracticeSessionRead['status']
}): void {
  if (!session.value) return
  session.value = {
    ...session.value,
    answered_count: result.answered_count,
    status: result.session_status,
    questions: session.value.questions.map((item) =>
      item.id === result.question_id
        ? {
            id: item.id,
            order_index: item.order_index,
            question_type: item.question_type,
            stem: item.stem,
            options: item.options.map((option) => ({ key: option.key, text: option.text })),
            user_answer: pickedKey.value ? [pickedKey.value] : item.user_answer,
            is_correct: result.is_correct,
            explanation: result.explanation,
          }
        : item,
    ),
  }
}

async function ensureSession(): Promise<boolean> {
  if (auth.learner) return true
  try {
    const currentLearner = await getCurrentLearner()
    if (auth.token) {
      auth.applySession(auth.token, currentLearner)
    }
    return true
  } catch {
    auth.clearSession()
    await router.replace({ path: '/login', query: { guard: '1' } })
    return false
  }
}

async function loadPage(): Promise<void> {
  loadError.value = ''
  try {
    let next = await getTodayPracticeSession()
    if (!next) {
      const today = await getTodayPlanDay()
      if (today.plan_day_id == null) {
        loadError.value = '只能完成今天的练习'
        return
      }
      next = await startPracticeSession({ plan_day_id: today.plan_day_id })
    }
    session.value = next
    currentIndex.value = firstOpenIndex(next.questions)
    applyQuestionState(next.questions[currentIndex.value] ?? null)
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    loaded.value = true
  }
}

function onPick(key: string): void {
  if (submitted.value || submitting.value) return
  pickedKey.value = key
}

async function onSubmit(): Promise<void> {
  if (submitDisabled.value || !session.value || !current.value || !pickedKey.value) return
  submitting.value = true
  actionError.value = ''
  try {
    const result = await submitPracticeAnswer(session.value.id, {
      question_id: current.value.id,
      answer: [pickedKey.value],
    })
    patchLocalQuestion(result)
    submitted.value = true
    feedbackOk.value = result.is_correct
    feedbackText.value = `${result.is_correct ? '正确。' : '错误。'}${result.explanation}`
  } catch (error) {
    actionError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}

async function onNext(): Promise<void> {
  if (nextDisabled.value || !session.value) return
  if (!isLast.value) {
    currentIndex.value += 1
    applyQuestionState(questions.value[currentIndex.value] ?? null)
    return
  }
  submitting.value = true
  actionError.value = ''
  try {
    await completePracticeSession(session.value.id)
    await router.push('/today')
  } catch (error) {
    actionError.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  const ok = await ensureSession()
  if (!ok) return
  await loadPage()
})
</script>

<template>
  <AppHeader />
  <main class="wrap">
    <p v-if="loaded && loadError && !session" class="err">{{ loadError }}</p>
    <div v-else-if="loaded && current" class="card" style="max-width:720px;margin:0 auto">
      <p class="hint">{{ progressText }}</p>
      <h1 style="font-size:20px;margin:12px 0">{{ current.stem }}</h1>
      <div id="opts">
        <button
          v-for="option in current.options"
          :key="option.key"
          type="button"
          class="opt"
          :class="{ 'is-on': pickedKey === option.key }"
          :disabled="submitted"
          @click="onPick(option.key)"
        >
          {{ option.text }}
        </button>
      </div>
      <p
        id="explain"
        :class="[feedbackText ? (feedbackOk ? 'ok' : 'err') : 'hidden']"
      >
        {{ feedbackText }}
      </p>
      <div class="row-actions">
        <button
          id="submit-p"
          type="button"
          class="btn"
          :disabled="submitDisabled"
          @click="onSubmit"
        >
          提交本题
        </button>
        <button
          id="next-p"
          type="button"
          class="ghost"
          :disabled="nextDisabled"
          @click="onNext"
        >
          {{ nextLabel }}
        </button>
      </div>
      <p class="err" :class="{ hidden: !actionError }">{{ actionError }}</p>
    </div>
  </main>
</template>
