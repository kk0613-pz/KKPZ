<script setup lang="ts">
import { computed, ref } from 'vue'
import { getErrorMessage, registerLearner } from '@/services/learners'

const username = ref('')
const password = ref('')
const successVisible = ref(false)
const duplicateVisible = ref(false)
const fieldErrorVisible = ref(false)
const submitting = ref(false)

const canSubmit = computed(() => Boolean(username.value.trim() && password.value))

async function onRegister(): Promise<void> {
  if (!canSubmit.value || submitting.value) return
  successVisible.value = false
  duplicateVisible.value = false
  fieldErrorVisible.value = false
  submitting.value = true
  try {
    await registerLearner({
      username: username.value.trim(),
      password: password.value,
    })
    successVisible.value = true
  } catch (error) {
    const message = getErrorMessage(error)
    if (message === '该账号已注册，请直接登录') {
      duplicateVisible.value = true
    } else {
      fieldErrorVisible.value = true
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <main class="wrap">
    <div class="card auth">
      <h1 style="font-size:20px;margin-bottom:8px">学习打卡</h1>
      <p class="hint">创建账号后开始岗位学习。</p>
      <label class="label">账号</label>
      <input id="reg-user" v-model="username" class="field" autocomplete="off" />
      <p id="reg-user-err" class="err" :class="{ hidden: !fieldErrorVisible }">请填写账号和密码</p>
      <label class="label">密码</label>
      <input id="reg-pass" v-model="password" class="field" type="password" />
      <div class="row-actions">
        <button id="reg-btn" type="button" class="btn" :disabled="!canSubmit" @click="onRegister">
          注册
        </button>
        <span id="reg-hint" class="hint" :class="{ hidden: canSubmit }">请填写账号和密码</span>
      </div>
      <p id="reg-ok" class="ok" :class="{ hidden: !successVisible }">注册成功，请登录</p>
      <p id="reg-dup" class="err" :class="{ hidden: !duplicateVisible }">该账号已注册，请直接登录</p>
      <p class="footer-note">
        <router-link id="to-login" to="/login">已有账号，去登录</router-link>
      </p>
    </div>
  </main>
</template>
