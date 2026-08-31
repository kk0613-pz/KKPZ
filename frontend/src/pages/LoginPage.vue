<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { resolvePostLoginPath } from '@/services/auth'
import { getErrorMessage, loginLearner } from '@/services/learners'
import { useAuthStore } from '@/stores/auth'

const GUARD_MESSAGE = '请先登录后查看学习数据'
const CREDENTIALS_MESSAGE = '账号或密码不正确'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const username = ref('wangli')
const password = ref('')
const errorMessage = ref('')
const submitting = ref(false)

function syncGuardMessage(): void {
  if (route.query.guard) {
    errorMessage.value = GUARD_MESSAGE
  }
}

watch(
  () => route.query.guard,
  () => {
    syncGuardMessage()
  },
  { immediate: true },
)

async function onLogin(): Promise<void> {
  if (submitting.value) return
  errorMessage.value = ''
  submitting.value = true
  try {
    const result = await loginLearner({
      username: username.value.trim(),
      password: password.value,
    })
    auth.applySession(result.access_token, result.learner)
    const target = await resolvePostLoginPath()
    await router.push(target)
  } catch (error) {
    errorMessage.value = getErrorMessage(error) || CREDENTIALS_MESSAGE
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="wrap">
    <div class="card auth">
      <h1 style="font-size:20px;margin-bottom:8px">学习打卡</h1>
      <p id="login-err" class="err" :class="{ hidden: !errorMessage }">
        {{ errorMessage || CREDENTIALS_MESSAGE }}
      </p>
      <label class="label">账号</label>
      <input id="login-user" v-model="username" class="field" />
      <label class="label">密码</label>
      <input id="login-pass" v-model="password" class="field" type="password" />
      <div class="row-actions">
        <button id="login-btn" type="button" class="btn" @click="onLogin">
          登录
        </button>
      </div>
      <p class="footer-note">
        <router-link id="to-reg" to="/register">没有账号，去注册</router-link>
      </p>
    </div>
  </main>
</template>
