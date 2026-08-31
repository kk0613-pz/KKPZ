<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { getErrorMessage } from '@/services/learners'
import { abandonStudyPlan, getAbandonPreview } from '@/services/studyPlans'
import type { StudyPlanAbandonPreview } from '@/types/studyPlan'

const FALLBACK_HINT = '将关闭：9 月 1 日、9 月 2 日等未完成日。将保留：8 月 30 日打卡报告。'

const props = defineProps<{
  open: boolean
  planId: number
}>()

const emit = defineEmits<{
  cancel: []
  abandoned: []
}>()

const preview = ref<StudyPlanAbandonPreview | null>(null)
const submitting = ref(false)
const errorText = ref('')

const hintText = computed(() => {
  if (!preview.value) return FALLBACK_HINT
  const closePart = preview.value.will_close_dates.map(formatZhDate).join('、')
  const keepPart = preview.value.will_keep_report_dates.map(formatZhDate).join('、')
  return `将关闭：${closePart}等未完成日。将保留：${keepPart}打卡报告。`
})

function formatZhDate(iso: string): string {
  const parts = iso.split('-')
  const month = Number(parts[1])
  const day = Number(parts[2])
  if (!month || !day) return iso
  return `${month} 月 ${day} 日`
}

async function loadPreview(): Promise<void> {
  errorText.value = ''
  preview.value = null
  if (!props.planId) return
  try {
    preview.value = await getAbandonPreview(props.planId)
  } catch (error) {
    errorText.value = getErrorMessage(error)
  }
}

function onCancel(): void {
  if (submitting.value) return
  emit('cancel')
}

async function onConfirm(): Promise<void> {
  if (submitting.value || !props.planId) return
  submitting.value = true
  errorText.value = ''
  try {
    await abandonStudyPlan(props.planId, { confirmed: true })
    emit('abandoned')
  } catch (error) {
    errorText.value = getErrorMessage(error)
  } finally {
    submitting.value = false
  }
}

watch(
  () => [props.open, props.planId],
  async ([open]) => {
    if (!open) return
    await loadPreview()
  },
)
</script>

<template>
  <div v-if="open" id="modal" class="mask">
    <div class="card" style="max-width:480px">
      <h2 style="font-size:16px;margin-bottom:12px">放弃当前计划？</h2>
      <p>未完成的日期将关闭，不能再打卡。已打卡报告仍可在进度中查看。之后可重新设定目标。</p>
      <p class="hint">{{ hintText }}</p>
      <div class="row-actions">
        <button id="cancel-ab" type="button" class="ghost" :disabled="submitting" @click="onCancel">
          取消
        </button>
        <button id="ok-ab" type="button" class="danger" :disabled="submitting" @click="onConfirm">
          确认放弃
        </button>
      </div>
      <p class="err" :class="{ hidden: !errorText }">{{ errorText }}</p>
    </div>
  </div>
</template>
