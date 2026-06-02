const API_BASE = '/api/research'
const CONFIG_BASE = '/api/config'
const WS_BASE = `ws://${location.host}`

export interface WorkflowUpdate {
  agent: string
  status: 'running' | 'done' | 'warning' | 'error' | 'completed' | 'thinking' | 'cancelled'
  message: string
  subtasks?: string[]
  report?: string
  elapsed?: number
}

export interface AppConfig {
  model: string
  llm_base_url: string
  temperature: number
  search_enabled: boolean
  tavily_topic: string
  tavily_max_results: number
  tavily_search_depth: string
  researcher_count: number
  agent_timeout: number
  max_search_rounds: number
}

export async function createTask(task: string): Promise<{ task_id: number }> {
  const res = await fetch(`${API_BASE}/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ task }),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `创建任务失败 (${res.status})`)
  }
  return res.json()
}

export function connectResearch(
  taskId: number,
  task: string,
  onUpdate: (update: WorkflowUpdate) => void,
  onDone: () => void,
  onError: (err: string) => void,
): { ws: WebSocket; close: () => void; cancel: () => void } {
  let retries = 0
  const MAX_RETRIES = 3
  let closed = false
  let finished = false
  let timer: ReturnType<typeof setTimeout> | null = null
  let socket: WebSocket

  function connect() {
    socket = new WebSocket(`${WS_BASE}/ws/research/${taskId}`)

    socket.onopen = () => {
      retries = 0
      if (!finished) {
        socket.send(JSON.stringify({ action: 'start', task }))
      }
    }

    socket.onmessage = (event) => {
      try {
        const data: WorkflowUpdate = JSON.parse(event.data)
        onUpdate(data)
        if (data.status === 'completed' || data.status === 'cancelled') {
          finished = true
          onDone()
        }
        if (data.status === 'error' && data.agent === 'system') {
          finished = true
          onError(data.message)
        }
      } catch {}
    }

    socket.onerror = () => {
      if (!finished) onError('WebSocket 连接错误')
    }
    socket.onclose = (event) => {
      if (closed || finished) return
      if (!event.wasClean && retries < MAX_RETRIES) {
        retries++
        const delay = Math.min(1000 * 2 ** (retries - 1), 8000)
        timer = setTimeout(connect, delay)
      } else if (!event.wasClean) {
        finished = true
        onError('WebSocket 连接已断开')
      }
    }

    return socket
  }

  socket = connect()

  return {
    ws: socket,
    close: () => {
      closed = true
      if (timer) clearTimeout(timer)
      socket.close()
    },
    cancel: () => {
      if (socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ action: 'cancel' }))
      }
    },
  }
}

export async function listTasks() {
  const res = await fetch(`${API_BASE}/tasks`)
  if (!res.ok) {
    throw new Error(`加载任务列表失败 (${res.status})`)
  }
  return res.json()
}

export async function getTask(id: number) {
  const res = await fetch(`${API_BASE}/tasks/${id}`)
  if (!res.ok) {
    throw new Error(`加载任务失败 (${res.status})`)
  }
  return res.json()
}

export async function deleteTask(id: number) {
  const res = await fetch(`${API_BASE}/tasks/${id}`, { method: 'DELETE' })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `删除任务失败 (${res.status})`)
  }
  return res.json()
}

export async function rerunTask(id: number): Promise<{ task_id: number; task: string }> {
  const res = await fetch(`${API_BASE}/tasks/${id}/rerun`, { method: 'POST' })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `重跑任务失败 (${res.status})`)
  }
  return res.json()
}

export async function getConfig(): Promise<AppConfig> {
  const res = await fetch(CONFIG_BASE)
  if (!res.ok) {
    throw new Error(`加载配置失败 (${res.status})`)
  }
  return res.json()
}

export async function updateConfig(config: Partial<AppConfig>): Promise<AppConfig> {
  const res = await fetch(CONFIG_BASE, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail || `保存配置失败 (${res.status})`)
  }
  return res.json()
}
