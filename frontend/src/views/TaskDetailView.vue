<template>
  <div v-loading="loading">
    <el-page-header @back="$router.back()" style="margin-bottom: 20px">
      <template #content>
        <span style="font-size: 16px; font-weight: 600">{{ task?.task || '加载中...' }}</span>
      </template>
    </el-page-header>

    <template v-if="task">
      <!-- Task info -->
      <el-card shadow="never" style="margin-bottom: 16px">
        <div style="display: flex; gap: 16px; align-items: center; flex-wrap: wrap">
          <el-tag :type="statusType(task.status)">{{ statusLabel(task.status) }}</el-tag>
          <span style="color: #666; font-size: 13px">创建时间: {{ task.created_at }}</span>
          <div style="margin-left: auto; display: flex; gap: 8px">
            <el-button size="small" type="primary" @click="handleRerun">重新运行</el-button>
            <el-popconfirm title="确定删除该任务？" @confirm="handleDelete">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </div>
      </el-card>

      <!-- Running state hint -->
      <el-card v-if="task.status === 'created' || task.status === 'running'" shadow="never" style="margin-bottom: 16px">
        <div style="display: flex; align-items: center; gap: 12px; color: #909399">
          <el-icon class="is-loading" color="#409eff"><Loading /></el-icon>
          <span>任务{{ task.status === 'running' ? '研究中' : '已创建，等待开始' }}，请稍候...</span>
        </div>
      </el-card>

      <!-- Director breakdown -->
      <el-card v-if="subtasks.length" shadow="never" style="margin-bottom: 16px">
        <template #header>
          <span style="font-weight: 600">Director 拆解结果</span>
        </template>
        <div v-for="(st, i) in subtasks" :key="i" style="margin-bottom: 12px; padding: 12px; background: #f9f9f9; border-radius: 6px">
          <div style="font-weight: 500; margin-bottom: 4px">{{ st.title || `子任务 ${i + 1}` }}</div>
          <div v-if="st.description" style="color: #666; font-size: 13px">{{ st.description }}</div>
          <div v-if="st.key_questions?.length" style="margin-top: 8px">
            <div v-for="(q, j) in st.key_questions" :key="j" style="color: #888; font-size: 12px">- {{ q }}</div>
          </div>
        </div>
      </el-card>

      <!-- Researcher raw data -->
      <el-card v-if="researchResults.length" shadow="never" style="margin-bottom: 16px">
        <template #header>
          <span style="font-weight: 600">Researcher 原始资料</span>
        </template>
        <el-collapse>
          <el-collapse-item v-for="r in researchResults" :key="r.id" :title="r.title" :name="r.id">
            <div class="report-content" v-html="renderMd(r.content)" />
          </el-collapse-item>
        </el-collapse>
      </el-card>

      <!-- Critic review -->
      <el-card v-if="task.critique" shadow="never" style="margin-bottom: 16px">
        <template #header>
          <span style="font-weight: 600">Critic 审核意见</span>
        </template>
        <div class="report-content" v-html="renderMd(task.critique)" />
      </el-card>

      <!-- Writer draft -->
      <el-card v-if="task.draft" shadow="never" style="margin-bottom: 16px">
        <template #header>
          <span style="font-weight: 600">Writer 初稿</span>
        </template>
        <div class="report-content" v-html="renderMd(task.draft)" />
      </el-card>

      <!-- Final report -->
      <el-card v-if="task.report" shadow="never" style="margin-bottom: 16px">
        <template #header>
          <div style="display: flex; justify-content: space-between; align-items: center">
            <span style="font-weight: 600">最终报告</span>
            <div style="display: flex; gap: 8px">
              <el-button size="small" @click="handleCopy">复制</el-button>
              <el-button size="small" @click="handleDownload">导出 Markdown</el-button>
            </div>
          </div>
        </template>
        <div class="report-content" v-html="renderMd(task.report)" />
      </el-card>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { Loading } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getTask, deleteTask as apiDeleteTask, rerunTask as apiRerunTask } from '../api/index'
import { copyToClipboard, downloadAsFile } from '../utils/clipboard'
import { statusLabel, statusType } from '../utils/status'

const route = useRoute()
const router = useRouter()
const task = ref<any>(null)
const loading = ref(true)

const subtasks = computed(() => {
  if (!task.value?.subtasks) return []
  try {
    const parsed = JSON.parse(task.value.subtasks)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
})

const researchResults = computed(() => {
  if (!task.value?.research_data) return []
  try {
    const parsed = JSON.parse(task.value.research_data)
    return Object.entries(parsed).map(([id, data]: [string, any]) => ({
      id,
      title: data.title || id,
      content: data.content || '',
    }))
  } catch {
    return []
  }
})

function renderMd(text: string): string {
  if (!text) return ''
  const html = marked.parse(text) as string
  return DOMPurify.sanitize(html)
}

async function loadTask() {
  loading.value = true
  try {
    const id = Number(route.params.id)
    task.value = await getTask(id)
  } catch (e: any) {
    ElMessage.error(e.message || '加载任务失败')
  } finally {
    loading.value = false
  }
}

async function handleDelete() {
  if (!task.value) return
  try {
    await apiDeleteTask(task.value.id)
    ElMessage.success('任务已删除')
    router.push('/tasks')
  } catch (e: any) {
    ElMessage.error(e.message || '删除任务失败')
  }
}

async function handleRerun() {
  if (!task.value) return
  try {
    const { task_id } = await apiRerunTask(task.value.id)
    ElMessage.success('已创建新任务')
    router.push({ path: '/', query: { task: task.value.task, task_id: String(task_id) } })
  } catch (e: any) {
    ElMessage.error(e.message || '重跑失败')
  }
}

function handleCopy() {
  if (!task.value?.report) return
  copyToClipboard(task.value.report)
}

function handleDownload() {
  if (!task.value?.report) return
  downloadAsFile(task.value.report, `research-report-${task.value.id}.md`)
}

onMounted(loadTask)
</script>

<style scoped>
.report-content {
  line-height: 1.8;
  font-size: 15px;
}
.report-content :deep(h1) { font-size: 22px; margin: 16px 0 8px; }
.report-content :deep(h2) { font-size: 18px; margin: 14px 0 6px; border-bottom: 1px solid #eee; padding-bottom: 4px; }
.report-content :deep(h3) { font-size: 16px; margin: 12px 0 4px; }
.report-content :deep(ul), .report-content :deep(ol) { padding-left: 20px; }
.report-content :deep(li) { margin: 4px 0; }
.report-content :deep(code) { background: #f0f0f0; padding: 2px 4px; border-radius: 3px; font-size: 13px; }
</style>
