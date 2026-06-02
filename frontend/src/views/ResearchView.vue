<template>
  <div>
    <!-- Input area -->
    <el-card shadow="never" style="margin-bottom: 20px">
      <template #header>
        <span style="font-weight: 600">输入研究课题</span>
      </template>
      <el-input
        v-model="taskInput"
        type="textarea"
        :rows="3"
        placeholder="请输入研究课题，例如：2025年国内大模型创业赛道的竞争格局分析"
        :disabled="loading"
        maxlength="2000"
        show-word-limit
      />
      <div style="margin-top: 12px; display: flex; gap: 8px">
        <el-button
          type="primary"
          :loading="loading"
          :disabled="!taskInput.trim()"
          @click="store.startResearch(taskInput)"
        >
          {{ loading ? '研究中...' : '开始研究' }}
        </el-button>
        <el-button
          v-if="loading"
          type="danger"
          @click="handleCancel"
        >
          取消
        </el-button>
      </div>
    </el-card>

    <!-- Usage guide (when no report and not loading) -->
    <div v-if="!loading && !report && !workflowSteps.length" class="guide-card">
      <div class="guide-steps">
        <div class="guide-step">
          <div class="step-num">1</div>
          <div class="step-text">
            <div class="step-title">输入课题</div>
            <div class="step-desc">描述你想研究的主题</div>
          </div>
        </div>
        <div class="guide-step">
          <div class="step-num">2</div>
          <div class="step-text">
            <div class="step-title">AI 协作</div>
            <div class="step-desc">Director 拆解、Researcher 搜索、Critic 审核</div>
          </div>
        </div>
        <div class="guide-step">
          <div class="step-num">3</div>
          <div class="step-text">
            <div class="step-title">生成报告</div>
            <div class="step-desc">Writer 撰写、Reviewer 终审，输出完整研报</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Workflow display -->
    <WorkflowDisplay
      v-if="workflowSteps.length"
      :steps="workflowSteps"
      :thinking-log="thinkingLog"
    />

    <!-- Result -->
    <el-card v-if="report" shadow="never" style="margin-top: 20px">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span style="font-weight: 600">研究报告</span>
          <div style="display: flex; gap: 8px; align-items: center">
            <el-tag type="success">完成</el-tag>
            <el-button size="small" @click="handleCopy">复制</el-button>
            <el-button size="small" @click="handleDownload">导出 Markdown</el-button>
          </div>
        </div>
      </template>
      <div class="report-content" v-html="renderedReport" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import WorkflowDisplay from '../components/WorkflowDisplay.vue'
import { useResearchStore } from '../store/research'
import { copyToClipboard, downloadAsFile } from '../utils/clipboard'

const route = useRoute()
const store = useResearchStore()
const { taskInput, loading, report, workflowSteps, thinkingLog } = store

const renderedReport = computed(() => {
  if (!report.value) return ''
  const html = marked.parse(report.value) as string
  return DOMPurify.sanitize(html)
})

onMounted(() => {
  const qTask = route.query.task as string
  const qTaskId = route.query.task_id as string
  if (qTask && qTaskId) {
    store.startResearchWithId(Number(qTaskId), qTask)
  }
})

async function handleCancel() {
  try {
    await ElMessageBox.confirm('正在取消研究，已收集的中间结果将保留。确定取消？', '确认取消', {
      confirmButtonText: '确定',
      cancelButtonText: '继续研究',
      type: 'warning',
    })
    store.cancelResearch()
  } catch {
    // User clicked "继续研究"
  }
}

function handleCopy() {
  copyToClipboard(report.value)
}

function handleDownload() {
  downloadAsFile(report.value, `research-report-${Date.now()}.md`)
}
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

.guide-card {
  padding: 24px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}
.guide-steps {
  display: flex;
  gap: 32px;
  justify-content: center;
}
.guide-step {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}
.step-num {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #409eff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 14px;
  flex-shrink: 0;
}
.step-title {
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 4px;
}
.step-desc {
  color: #909399;
  font-size: 13px;
}
</style>
