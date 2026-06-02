const STATUS_LABELS: Record<string, string> = {
  pending: '等待中',
  running: '运行中',
  done: '已完成',
  error: '错误',
  created: '已创建',
  cancelled: '已取消',
}

const STATUS_TYPES: Record<string, string> = {
  done: 'success',
  error: 'danger',
  running: 'warning',
  cancelled: 'info',
  created: '',
  pending: '',
}

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] || status
}

export function statusType(status: string): string {
  return STATUS_TYPES[status] || ''
}
