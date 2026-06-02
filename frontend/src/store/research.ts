import { reactive, toRefs } from 'vue'
import { connectResearch, type WorkflowUpdate } from '../api/index'

interface WorkflowStep {
  agent: string
  status: 'pending' | 'running' | 'done' | 'warning' | 'error'
  message: string
  subtasks?: string[]
  elapsed?: number
}

interface ResearchState {
  taskInput: string
  loading: boolean
  report: string
  workflowSteps: WorkflowStep[]
  thinkingLog: { agent: string; text: string }[]
  taskId: number | null
}

const AGENT_ORDER = ['Director', 'Researcher', 'Critic', 'Writer', 'Reviewer']

const state = reactive<ResearchState>({
  taskInput: '',
  loading: false,
  report: '',
  workflowSteps: [],
  thinkingLog: [],
  taskId: null,
})

let wsClose: (() => void) | null = null
let wsCancel: (() => void) | null = null

function initWorkflow() {
  state.workflowSteps = AGENT_ORDER.map(name => ({
    agent: name,
    status: 'pending' as const,
    message: '',
  }))
  state.thinkingLog = []
}

function updateWorkflow(update: WorkflowUpdate) {
  const agentName = update.agent

  if (update.status === 'thinking') {
    const existing = state.thinkingLog.find(t => t.agent === agentName)
    if (existing) {
      existing.text = update.message
    } else {
      state.thinkingLog.push({ agent: agentName, text: update.message })
    }
    return
  }

  const step = state.workflowSteps.find(s =>
    s.agent === agentName || (s.agent === 'Researcher' && agentName.startsWith('Researcher'))
  )
  if (step) {
    step.status = update.status === 'completed' ? 'done' : update.status as any
    step.message = update.message
    if (update.subtasks) step.subtasks = update.subtasks
    if (update.elapsed) step.elapsed = update.elapsed
  }
  if (update.report) state.report = update.report
}

function connectAndStart(task_id: number, taskText: string) {
  state.taskId = task_id
  state.taskInput = taskText

  const { close, cancel } = connectResearch(
    task_id,
    taskText,
    (update) => updateWorkflow(update),
    async () => {
      state.loading = false
      wsClose = null
      wsCancel = null
    },
    (err) => {
      state.loading = false
      state.report = `研究失败: ${err}`
      wsClose = null
      wsCancel = null
    },
  )
  wsClose = close
  wsCancel = cancel
}

export function useResearchStore() {
  return {
    ...toRefs(state),
    state,

    startResearch(taskText: string) {
      if (!taskText.trim() || state.loading) return
      state.loading = true
      state.report = ''
      initWorkflow()
      // Import dynamically to avoid circular dep
      import('../api/index').then(({ createTask }) => {
        createTask(taskText).then(({ task_id }) => {
          connectAndStart(task_id, taskText)
        }).catch((e: any) => {
          state.loading = false
          state.report = `启动失败: ${e.message}`
        })
      })
    },

    startResearchWithId(task_id: number, taskText: string) {
      state.loading = true
      state.report = ''
      state.taskInput = taskText
      initWorkflow()
      connectAndStart(task_id, taskText)
    },

    cancelResearch() {
      if (wsCancel) wsCancel()
      state.loading = false
    },

    reset() {
      state.taskInput = ''
      state.loading = false
      state.report = ''
      state.workflowSteps = []
      state.thinkingLog = []
      state.taskId = null
      if (wsClose) { wsClose(); wsClose = null }
      wsCancel = null
    },
  }
}
