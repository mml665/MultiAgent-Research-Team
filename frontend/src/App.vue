<template>
  <el-container class="app-shell">
    <el-header class="app-header">
      <div class="brand">
        <h2>Multi-Agent Research Team</h2>
        <span class="brand-sub">多智能体协作研报生成</span>
      </div>
      <el-menu
        :default-active="$route.path"
        mode="horizontal"
        router
        background-color="#1a1a2e"
        text-color="#cfd3e6"
        active-text-color="#ffffff"
        class="top-nav"
      >
        <el-menu-item index="/">研究工作台</el-menu-item>
        <el-menu-item index="/tasks">历史任务</el-menu-item>
        <el-menu-item index="/settings">配置</el-menu-item>
      </el-menu>
    </el-header>
    <el-main class="app-main">
      <router-view v-slot="{ Component }">
        <transition name="page-fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </el-main>
  </el-container>
</template>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.app-shell {
  min-height: 100vh;
}

.app-header {
  height: 64px;
  background: #1a1a2e;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.brand {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.brand h2 {
  margin: 0;
  font-size: 18px;
}

.brand-sub {
  opacity: 0.68;
  font-size: 13px;
}

.top-nav {
  border-bottom: none;
  min-width: 220px;
  justify-content: flex-end;
}

.app-main {
  padding: 24px;
  background: #f5f5f5;
  min-height: calc(100vh - 64px);
}

/* Page transition */
.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.2s ease;
}
.page-fade-enter-from,
.page-fade-leave-to {
  opacity: 0;
}

/* Responsive */
@media (max-width: 768px) {
  .app-header {
    flex-direction: column;
    height: auto;
    padding: 12px 16px;
    gap: 8px;
  }
  .brand-sub {
    display: none;
  }
  .top-nav {
    min-width: auto;
  }
  .app-main {
    padding: 12px;
  }
}
</style>
