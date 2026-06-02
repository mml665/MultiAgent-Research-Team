<template>
  <div>
    <el-card shadow="never">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span style="font-weight: 600">历史任务</span>
          <el-select v-model="statusFilter" placeholder="状态筛选" clearable size="small" style="width: 120px">
            <el-option label="全部" value="" />
            <el-option label="已完成" value="done" />
            <el-option label="运行中" value="running" />
            <el-option label="已创建" value="created" />
            <el-option label="错误" value="error" />
            <el-option label="已取消" value="cancelled" />
          </el-select>
        </div>
      </template>

      <el-table :data="filteredTasks" stripe size="small" v-loading="loading">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="task" label="课题" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="160" />
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="$router.push(`/tasks/${row.id}`)">详情</el-button>
            <el-button link type="primary" size="small" @click="handleRerun(row)">重跑</el-button>
            <el-popconfirm title="确定删除该任务？" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button link type="danger" size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <!-- Empty state -->
      <div v-if="!loading && filteredTasks.length === 0" class="empty-state">
        <el-empty description="暂无研究任务">
          <el-button type="primary" @click="$router.push('/')">去创建研究</el-button>
        </el-empty>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listTasks, deleteTask as apiDeleteTask, rerunTask as apiRerunTask } from '../api/index'
import { statusLabel, statusType } from '../utils/status'

const router = useRouter()
const tasks = ref<any[]>([])
const loading = ref(false)
const statusFilter = ref('')

const filteredTasks = computed(() => {
  if (!statusFilter.value) return tasks.value
  return tasks.value.filter(t => t.status === statusFilter.value)
})

async function loadTasks() {
  loading.value = true
  try {
    const res = await listTasks()
    tasks.value = res.tasks
  } catch (e: any) {
    ElMessage.error(e.message || '加载任务列表失败')
  } finally {
    loading.value = false
  }
}

async function handleDelete(id: number) {
  try {
    await apiDeleteTask(id)
    tasks.value = tasks.value.filter(t => t.id !== id)
    ElMessage.success('任务已删除')
  } catch (e: any) {
    ElMessage.error(e.message || '删除任务失败')
  }
}

async function handleRerun(task: any) {
  try {
    const { task_id } = await apiRerunTask(task.id)
    ElMessage.success('已创建新任务')
    router.push({ path: '/', query: { task: task.task, task_id } })
  } catch (e: any) {
    ElMessage.error(e.message || '重跑任务失败')
  }
}

onMounted(loadTasks)
</script>

<style scoped>
.empty-state {
  padding: 40px 0;
}
</style>
