<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCurrentLearner, getErrorMessage } from '@/services/learners'
import { createLearningGoal, getCurrentLearningGoal } from '@/services/learningGoals'
import { addBookMaterial, uploadDocument } from '@/services/materials'
import { getActiveStudyPlan } from '@/services/studyPlans'
import { useAuthStore } from '@/stores/auth'
import { useSetupStore } from '@/stores/setup'
import type { LearningIntent } from '@/types/learningGoal'

const DEFAULT_JOB = '银行对公客户经理'
const DEFAULT_OUTCOME = '能讲清贷前调查要点和近期对公信贷政策变化'
const DEFAULT_BOOK = '商业银行风险管理'
const DEFAULT_DOC_NAME = '对公客户经理岗位说明书.pdf'
const INVALID_DOC_NAME = '扫描件照片.jpg'
const HINT_NEED = '请填写岗位目标并上传文档或填写书名'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const setup = useSetupStore()

const blocked = ref(false)
const intent = ref<LearningIntent>('on_job')
const jobTitle = ref(DEFAULT_JOB)
const desiredOutcome = ref(DEFAULT_OUTCOME)
const bookTitle = ref(DEFAULT_BOOK)
const selectedFileName = ref(DEFAULT_DOC_NAME)
const selectedFile = ref<File | null>(null)
const hasValidDoc = ref(true)
const badFileVisible = ref(false)
const submitting = ref(false)
const submitError = ref('')
const ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.txt']

const canStart = computed(() => {
  return Boolean(
    jobTitle.value.trim() &&
      desiredOutcome.value.trim() &&
      (hasValidDoc.value || bookTitle.value.trim()),
  )
})

function fileExtension(filename: string): string {
  const index = filename.lastIndexOf('.')
  if (index < 0) return ''
  return filename.slice(index).toLowerCase()
}

function resolveDocumentFile(): File | null {
  if (!hasValidDoc.value) return null
  if (selectedFile.value) return selectedFile.value
  return new File(['mock-document'], selectedFileName.value, { type: 'application/pdf' })
}

function applyDocument(filename: string, file: File | null): void {
  selectedFileName.value = filename
  selectedFile.value = file
  const allowed = ALLOWED_EXTENSIONS.includes(fileExtension(filename))
  hasValidDoc.value = allowed
  badFileVisible.value = !allowed
  submitError.value = ''
}

function onPickDocument(): void {
  if (hasValidDoc.value && selectedFileName.value.includes('岗位说明书')) {
    applyDocument(INVALID_DOC_NAME, null)
    return
  }
  applyDocument(DEFAULT_DOC_NAME, null)
}

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  applyDocument(file.name, file)
}

async function ensureSession(): Promise<boolean> {
  if (auth.learner) return true
  try {
    const current = await getCurrentLearner()
    if (auth.token) {
      auth.applySession(auth.token, current)
    }
    return true
  } catch {
    auth.clearSession()
    await router.replace({ path: '/login', query: { guard: '1' } })
    return false
  }
}

async function loadSetup(): Promise<void> {
  submitError.value = ''
  const active = await getActiveStudyPlan(route.query.blocked)
  if (active) {
    blocked.value = true
    return
  }
  blocked.value = false
  const current = await getCurrentLearningGoal()
  if (!current.goal) return
  intent.value = current.goal.intent
  jobTitle.value = current.goal.job_title
  desiredOutcome.value = current.goal.desired_outcome
  const documentMaterial = current.materials.find((item) => item.material_type === 'document')
  const bookMaterial = current.materials.find((item) => item.material_type === 'book')
  if (documentMaterial?.filename) {
    selectedFileName.value = documentMaterial.filename
    selectedFile.value = null
    hasValidDoc.value = true
    badFileVisible.value = false
  }
  if (bookMaterial?.book_title) {
    bookTitle.value = bookMaterial.book_title
  }
}

async function onStart(): Promise<void> {
  if (!canStart.value || submitting.value || blocked.value) return
  submitError.value = ''
  submitting.value = true
  try {
    const goal = await createLearningGoal({
      intent: intent.value,
      job_title: jobTitle.value.trim(),
      desired_outcome: desiredOutcome.value.trim(),
    })
    setup.setGoalId(goal.id)
    const documentFile = resolveDocumentFile()
    if (documentFile) {
      await uploadDocument(goal.id, documentFile)
    }
    const book = bookTitle.value.trim()
    if (book) {
      await addBookMaterial({ learning_goal_id: goal.id, book_title: book })
    }
    await router.push('/knowledge')
  } catch (error) {
    const message = getErrorMessage(error)
    if (message === '请先放弃当前计划') {
      blocked.value = true
      return
    }
    if (message === '该文件不能用于整理') {
      hasValidDoc.value = false
      badFileVisible.value = true
      return
    }
    submitError.value = message
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  const ok = await ensureSession()
  if (!ok) return
  try {
    await loadSetup()
  } catch (error) {
    submitError.value = getErrorMessage(error)
  }
})

watch(
  () => route.query.blocked,
  async () => {
    if (!auth.learner && !auth.token) return
    try {
      await loadSetup()
    } catch (error) {
      submitError.value = getErrorMessage(error)
    }
  },
)
</script>

<template>
  <main class="wrap">
    <template v-if="blocked">
      <div class="card">
        <div class="banner warn">
          已有进行中的学习计划，不能再建立新的目标与资料。请先放弃当前计划。
        </div>
        <p class="hint">放弃入口在今日任务或进度页，本页不能直接放弃。</p>
        <div class="row-actions">
          <button type="button" class="btn" disabled>开始整理</button>
          <button id="go-today" type="button" class="ghost" @click="router.push('/today')">
            返回今日
          </button>
        </div>
      </div>
    </template>
    <template v-else>
      <div class="steps">
        <span class="is-on">确定目标</span>
        <span>→ 导入资料</span>
      </div>
      <div class="card">
        <h1 style="font-size:20px;margin-bottom:16px">设定学习目标</h1>
        <p class="hint" style="margin-bottom:16px">请选择一项意向。</p>
        <div class="grid-2" style="margin-bottom:8px">
          <button
            id="c1"
            type="button"
            class="choice"
            :class="{ 'is-on': intent === 'on_job' }"
            @click="intent = 'on_job'"
          >
            已在岗补知识
          </button>
          <button
            id="c2"
            type="button"
            class="choice"
            :class="{ 'is-on': intent === 'career_switch' }"
            @click="intent = 'career_switch'"
          >
            转岗求职
          </button>
        </div>
        <label class="label">目标岗位</label>
        <input id="job" v-model="jobTitle" class="field" />
        <label class="label">希望掌握的结果</label>
        <textarea id="goal" v-model="desiredOutcome" class="field" rows="3" />
        <h2 style="font-size:16px;margin:24px 0 8px">导入资料</h2>
        <p class="hint">支持 PDF、Word、纯文本。至少上传文档或填写书名一种。</p>
        <div class="row-actions">
          <button id="add-doc" type="button" class="ghost" @click="onPickDocument">选择文档</button>
          <span id="doc-tag" class="file-tag">{{ selectedFileName }}</span>
          <input id="doc-file" class="hidden" type="file" @change="onFileChange" />
        </div>
        <p id="bad-file" class="err" :class="{ hidden: !badFileVisible }">该文件不能用于整理</p>
        <label class="label">书籍名称</label>
        <input id="book" v-model="bookTitle" class="field" />
        <div class="row-actions">
          <button
            id="start"
            type="button"
            class="btn"
            :disabled="!canStart"
            @click="onStart"
          >
            开始整理
          </button>
          <span id="need" class="hint" :class="{ hidden: canStart }">{{ HINT_NEED }}</span>
        </div>
        <p class="err" :class="{ hidden: !submitError }">{{ submitError }}</p>
      </div>
    </template>
  </main>
</template>
