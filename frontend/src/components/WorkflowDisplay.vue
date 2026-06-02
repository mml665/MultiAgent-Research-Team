<template>
  <el-card shadow="never" style="margin-bottom: 20px">
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span style="font-weight: 600">执行流程</span>
        <el-button v-if="thinkingLog.length" link size="small" @click="showThinking = !showThinking">
          {{ showThinking ? '收起思考过程' : '查看思考过程' }}
        </el-button>
      </div>
    </template>

    <!-- Workflow steps -->
    <div class="workflow">
      <div
        v-for="(step, i) in steps"
        :key="step.agent"
        class="workflow-step"
      >
        <div class="step-node" :class="step.status">
          <div class="step-icon">
            <el-icon v-if="step.status === 'done'" color="#67c23a"><Check /></el-icon>
            <el-icon v-else-if="step.status === 'running'" color="#409eff" class="spinning"><Loading /></el-icon>
            <el-icon v-else-if="step.status === 'warning'" color="#e6a23c"><Warning /></el-icon>
            <el-icon v-else-if="step.status === 'error'" color="#f56c6c"><Close /></el-icon>
            <span v-else class="step-num">{{ i + 1 }}</span>
          </div>
          <div class="step-label">{{ step.agent }}</div>
          <div v-if="step.message" class="step-msg">{{ step.message }}</div>
          <div v-if="step.elapsed" class="step-elapsed">{{ step.elapsed }}s</div>
          <div v-if="step.subtasks?.length" class="step-subtasks">
            <el-tag v-for="t in step.subtasks" :key="t" size="small" type="info" style="margin: 2px">{{ t }}</el-tag>
          </div>
        </div>
        <div v-if="i < steps.length - 1" class="step-arrow">
          <el-icon><ArrowRight /></el-icon>
        </div>
      </div>
    </div>

    <!-- Thinking log -->
    <transition name="el-fade-in">
      <div v-if="showThinking && thinkingLog.length" class="thinking-panel">
        <div class="thinking-title">
          <el-icon><Monitor /></el-icon>
          Agent 思考过程
        </div>
        <div class="thinking-list">
          <div v-for="(item, idx) in thinkingLog" :key="idx" class="thinking-item">
            <div class="thinking-agent">
              <el-tag :type="agentColor(item.agent)" size="small">{{ item.agent }}</el-tag>
            </div>
            <div class="thinking-text">{{ item.text }}</div>
          </div>
        </div>
      </div>
    </transition>
  </el-card>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Check, Close, Loading, ArrowRight, Monitor, Warning } from '@element-plus/icons-vue'

const props = defineProps<{
  steps: Array<{
    agent: string
    status: string
    message: string
    subtasks?: string[]
    elapsed?: number
  }>
  thinkingLog: Array<{ agent: string; text: string }>
}>()

const showThinking = ref(false)

function agentColor(name: string): string {
  if (name === 'Director') return 'primary'
  if (name.startsWith('Researcher')) return 'success'
  if (name === 'Critic') return 'warning'
  if (name === 'Writer') return ''
  if (name === 'Reviewer') return 'info'
  return ''
}
</script>

<style scoped>
.workflow {
  display: flex;
  align-items: flex-start;
  overflow-x: auto;
  padding: 8px 0;
}
.workflow-step {
  display: flex;
  align-items: flex-start;
  flex-shrink: 0;
}
.step-node {
  text-align: center;
  min-width: 100px;
  padding: 12px;
  border-radius: 8px;
  border: 2px solid #e4e7ed;
  background: #fff;
  transition: all 0.3s;
}
.step-node.running { border-color: #409eff; background: #ecf5ff; }
.step-node.done { border-color: #67c23a; background: #f0f9eb; }
.step-node.warning { border-color: #e6a23c; background: #fdf6ec; }
.step-node.error { border-color: #f56c6c; background: #fef0f0; }
.step-icon { font-size: 24px; margin-bottom: 4px; }
.step-num { font-size: 18px; font-weight: 600; color: #909399; }
.step-label { font-size: 13px; font-weight: 600; color: #303133; }
.step-msg { font-size: 11px; color: #909399; margin-top: 4px; max-width: 120px; }
.step-elapsed { font-size: 10px; color: #b0b4bc; margin-top: 2px; }
.step-subtasks { margin-top: 6px; }
.step-arrow {
  display: flex;
  align-items: center;
  padding: 0 4px;
  color: #c0c4cc;
  font-size: 18px;
  margin-top: 20px;
}
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

/* Thinking panel */
.thinking-panel {
  margin-top: 16px;
  border-top: 1px solid #ebeef5;
  padding-top: 12px;
}
.thinking-title {
  font-size: 14px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.thinking-list {
  max-height: 300px;
  overflow-y: auto;
}
.thinking-item {
  display: flex;
  gap: 10px;
  margin-bottom: 10px;
  padding: 8px 12px;
  background: #f9f9fb;
  border-radius: 6px;
  border-left: 3px solid #dcdfe6;
}
.thinking-item:hover {
  background: #f0f2f5;
}
.thinking-agent {
  flex-shrink: 0;
  padding-top: 2px;
}
.thinking-text {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
  word-break: break-all;
  white-space: pre-wrap;
}
</style>
