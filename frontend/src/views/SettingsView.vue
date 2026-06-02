<template>
  <el-card shadow="never" class="settings-card" v-loading="loading">
    <template #header>
      <div class="card-header">
        <div>
          <div class="title">系统配置</div>
          <div class="subtitle">配置会保存到后端 SQLite，下次启动自动沿用。</div>
        </div>
        <el-button type="primary" :loading="saving" @click="submit">保存配置</el-button>
      </div>
    </template>

    <el-form label-position="top" class="settings-form">
      <el-divider content-position="left">LLM 配置</el-divider>

      <el-form-item label="模型名称">
        <el-input v-model="form.model" placeholder="例如 qwen3.6-plus、deepseek-chat" maxlength="100" clearable />
      </el-form-item>

      <el-form-item label="API 地址">
        <el-input v-model="form.llm_base_url" placeholder="https://dashscope.aliyuncs.com/compatible-mode/v1" clearable />
      </el-form-item>

      <el-form-item label="温度">
        <el-slider v-model="form.temperature" :min="0" :max="2" :step="0.1" show-input />
      </el-form-item>

      <el-divider content-position="left">搜索配置</el-divider>

      <el-form-item label="启用网络搜索">
        <el-switch v-model="form.search_enabled" active-text="开启" inactive-text="关闭" />
      </el-form-item>

      <el-form-item label="搜索主题">
        <el-select v-model="form.tavily_topic" style="width: 100%">
          <el-option label="通用 (general)" value="general" />
          <el-option label="新闻 (news)" value="news" />
        </el-select>
      </el-form-item>

      <el-form-item label="搜索结果数">
        <el-input-number v-model="form.tavily_max_results" :min="1" :max="20" />
      </el-form-item>

      <el-form-item label="搜索深度">
        <el-select v-model="form.tavily_search_depth" style="width: 100%">
          <el-option label="基础 (basic)" value="basic" />
          <el-option label="高级 (advanced)" value="advanced" />
        </el-select>
      </el-form-item>

      <el-divider content-position="left">Agent 配置</el-divider>

      <el-form-item label="Researcher 数量">
        <el-input-number v-model="form.researcher_count" :min="1" :max="8" />
      </el-form-item>

      <el-form-item label="Agent 超时 (秒)">
        <el-input-number v-model="form.agent_timeout" :min="60" :max="3600" :step="60" />
      </el-form-item>

      <el-form-item label="最大搜索轮次">
        <el-input-number v-model="form.max_search_rounds" :min="1" :max="5" />
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getConfig, updateConfig } from '../api'

const loading = ref(true)
const saving = ref(false)

const form = reactive({
  model: 'qwen3.6-plus',
  llm_base_url: '',
  temperature: 0,
  search_enabled: true,
  tavily_topic: 'news',
  tavily_max_results: 5,
  tavily_search_depth: 'advanced',
  researcher_count: 3,
  agent_timeout: 900,
  max_search_rounds: 3,
})

async function load() {
  loading.value = true
  try {
    Object.assign(form, await getConfig())
  } catch (err: any) {
    ElMessage.error(err.message || '加载配置失败')
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!form.model.trim()) {
    ElMessage.warning('模型不能为空')
    return
  }

  saving.value = true
  try {
    const saved = await updateConfig({ ...form })
    Object.assign(form, saved)
    ElMessage.success('配置已保存')
  } catch (err: any) {
    ElMessage.error(err.message || '保存配置失败')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.settings-card {
  max-width: 760px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.title {
  font-size: 16px;
  font-weight: 600;
}

.subtitle {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}

.settings-form {
  max-width: 520px;
}
</style>
