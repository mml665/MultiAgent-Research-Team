"""Orchestrator - manages the multi-agent research workflow with WebSocket push."""

from __future__ import annotations

import asyncio
import copy
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Callable, Awaitable
from agents.base import AgentState
from agents.director import DirectorAgent
from agents.researcher import ResearcherAgent
from agents.critic import CriticAgent
from agents.writer import WriterAgent
from agents.reviewer import ReviewerAgent

AGENT_TIMEOUT = 900  # 15 minutes per agent
_pool_size = int(os.getenv("AGENT_POOL_SIZE", "16"))
_agent_executor = ThreadPoolExecutor(max_workers=_pool_size)


class Orchestrator:
    """Coordinates the multi-agent research workflow.

    Workflow:
    Director -> Researcher(s) [parallel] -> Critic + Writer [parallel] -> Reviewer
    """

    def __init__(self, config: dict | None = None):
        self.config = config or {}
        self.director = DirectorAgent()
        self.critic = CriticAgent()
        self.writer = WriterAgent()
        self.reviewer = ReviewerAgent()
        self._cancelled = False
        self._apply_config()

    def _apply_config(self):
        model = self.config.get("model")
        temperature = self.config.get("temperature")
        researcher_count = int(self.config.get("researcher_count", 3) or 3)
        researcher_count = max(1, min(8, researcher_count))
        self._agent_timeout = int(self.config.get("agent_timeout", AGENT_TIMEOUT) or AGENT_TIMEOUT)
        self._agent_timeout = max(60, min(3600, self._agent_timeout))

        for agent in [self.director, self.critic, self.writer, self.reviewer]:
            agent.set_model(model, temperature=temperature)
        self.director.target_researcher_count = researcher_count

    def cancel(self):
        """Signal cancellation between pipeline steps."""
        self._cancelled = True

    def _make_think_cb(
        self,
        agent_name: str,
        push: Callable[[dict], Awaitable[None]],
        loop: asyncio.AbstractEventLoop,
    ):
        def cb(_agent_name: str, text: str):
            asyncio.run_coroutine_threadsafe(
                push({"agent": agent_name, "status": "thinking", "message": text}),
                loop,
            )
        return cb

    def _build_fallback_report(self, state: AgentState, reason: str) -> str:
        """Create a usable report from completed intermediate results."""
        sections = [
            f"# {state.task}",
            "",
            f"> 说明：{reason}，以下内容基于已经完成的研究材料自动整理。",
            "",
        ]

        if state.research_results:
            sections.append("## 已完成研究材料")
            for result in state.research_results.values():
                title = result.get("title", "未命名方向")
                content = result.get("content", "").strip()
                sections.append(f"\n### {title}\n")
                sections.append(content or "该方向没有返回有效内容。")
        else:
            sections.append("## 已完成研究材料\n\n暂无可用研究材料。")

        if state.critique:
            sections.append("\n## 审核意见\n")
            sections.append(state.critique)

        sections.append("\n## 后续建议\n")
        sections.append("- 可以提高 Agent 超时时间后重新运行。")
        sections.append("- 如果网络搜索较慢，可以减少 Researcher 数量或最大搜索轮次。")
        sections.append("- 如果只需要快速草稿，可以在配置页关闭网络搜索。")
        return "\n".join(sections)

    async def run(
        self,
        task: str,
        push: Callable[[dict], Awaitable[None]] | None = None,
        task_id: int | None = None,
    ) -> str:
        state = AgentState(task=task)
        loop = asyncio.get_event_loop()
        pipeline_start = time.time()

        async def emit(agent: str, status: str, message: str, **extra):
            data = {"agent": agent, "status": status, "message": message, **extra}
            if push:
                await push(data)

        if push:
            for agent in [self.director, self.critic, self.writer, self.reviewer]:
                agent.set_think_callback(self._make_think_cb(agent.name, push, loop))

        # Step 1: Director decomposes the task
        if self._cancelled:
            await emit("system", "error", "任务已取消")
            return "任务已取消"
        await emit("Director", "running", "正在分析课题，拆解研究方向...")
        try:
            state = await asyncio.wait_for(
                loop.run_in_executor(_agent_executor, self.director.run, copy.deepcopy(state)),
                timeout=self._agent_timeout,
            )
        except asyncio.TimeoutError:
            await emit("Director", "error", "任务拆解超时")
            return "任务拆解超时，请稍后重试"
        await emit("Director", "done",
                     f"已拆解为 {len(state.subtasks)} 个子任务",
                     subtasks=[s.get("title", "") for s in state.subtasks],
                     elapsed=round(time.time() - pipeline_start, 1))

        # Persist subtasks to database
        if task_id is not None:
            import db
            db.update_task(task_id, subtasks=json.dumps(state.subtasks, ensure_ascii=False))

        # Step 2: Researchers work in parallel (each gets isolated state)
        if self._cancelled:
            await emit("system", "error", "任务已取消")
            return "任务已取消"
        researchers = []
        for subtask in state.subtasks:
            r = ResearcherAgent(
                subtask["id"],
                subtask.get("title", ""),
                search_enabled=bool(self.config.get("search_enabled", True)),
            )
            r.set_model(self.config.get("model"), temperature=self.config.get("temperature"))
            if push:
                r.set_think_callback(self._make_think_cb(r.name, push, loop))
            researchers.append((r, subtask))
            await emit(r.name, "running", f"正在研究: {subtask.get('title', '')}...")

        tasks = [
            asyncio.wait_for(
                loop.run_in_executor(_agent_executor, r.run, copy.deepcopy(state), subtask),
                timeout=self._agent_timeout,
            )
            for r, subtask in researchers
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for (r, _), result in zip(researchers, results):
            if isinstance(result, asyncio.TimeoutError):
                await emit(r.name, "warning", "研究超时，已跳过该子任务并继续")
            elif isinstance(result, Exception):
                await emit(r.name, "warning", f"研究出错，已跳过该子任务并继续: {result}")
            else:
                state.research_results.update(result.research_results)
                state.messages.extend(result.messages)
                await emit(r.name, "done", f"{r.name} 研究完成",
                           elapsed=round(time.time() - pipeline_start, 1))

        if not state.research_results:
            state.final_report = self._build_fallback_report(
                state,
                "所有 Researcher 均未在超时时间内返回结果",
            )
            await emit(
                "system",
                "completed",
                "研究任务结束，但没有研究员返回有效结果",
                report=state.final_report,
                elapsed=round(time.time() - pipeline_start, 1),
            )
            return state.final_report

        # Persist research results to database
        if task_id is not None and state.research_results:
            import db
            db.update_task(task_id, research_data=json.dumps(state.research_results, ensure_ascii=False))

        # Step 3+4: Critic and Writer run in parallel
        if self._cancelled:
            await emit("system", "error", "任务已取消")
            return "任务已取消"
        await emit("Critic", "running", "正在交叉验证研究结果...")
        await emit("Writer", "running", "正在撰写研究报告...")

        critic_task = loop.run_in_executor(
            _agent_executor, partial(self.critic.run, copy.deepcopy(state))
        )
        writer_task = loop.run_in_executor(
            _agent_executor, partial(self.writer.run, copy.deepcopy(state))
        )
        critic_result, writer_result = await asyncio.gather(
            asyncio.wait_for(critic_task, timeout=self._agent_timeout),
            asyncio.wait_for(writer_task, timeout=self._agent_timeout),
            return_exceptions=True,
        )

        if isinstance(critic_result, (asyncio.TimeoutError, Exception)):
            await emit(
                "Critic",
                "warning",
                "审核超时，已跳过审核并继续"
                if isinstance(critic_result, asyncio.TimeoutError)
                else f"审核出错，已跳过审核并继续: {critic_result}",
            )
        else:
            state.critique = critic_result.critique
            state.messages.extend(critic_result.messages)
            await emit("Critic", "done", "审核完成",
                       elapsed=round(time.time() - pipeline_start, 1))

        if isinstance(writer_result, (asyncio.TimeoutError, Exception)):
            await emit(
                "Writer",
                "warning",
                "撰写超时，已使用已完成研究材料生成兜底草稿"
                if isinstance(writer_result, asyncio.TimeoutError)
                else f"撰写出错，已生成兜底草稿: {writer_result}",
            )
            state.draft = self._build_fallback_report(
                state,
                "Writer 未能在超时时间内完成正式撰写"
                if isinstance(writer_result, asyncio.TimeoutError)
                else "Writer 生成失败",
            )
        else:
            state.draft = writer_result.draft
            state.messages.extend(writer_result.messages)
            await emit("Writer", "done", "草稿完成",
                       elapsed=round(time.time() - pipeline_start, 1))

        # Persist critique and draft to database
        if task_id is not None:
            import db
            if state.critique:
                db.update_task(task_id, critique=state.critique)
            if state.draft:
                db.update_task(task_id, draft=state.draft)

        # Step 5: Reviewer finalizes (in executor, not blocking event loop)
        if self._cancelled:
            await emit("system", "error", "任务已取消")
            return "任务已取消"
        await emit("Reviewer", "running", "正在终审校对...")

        try:
            reviewer_result = await asyncio.wait_for(
                loop.run_in_executor(
                    _agent_executor, partial(self.reviewer.run, copy.deepcopy(state))
                ),
                timeout=self._agent_timeout,
            )
            state.final_report = reviewer_result.final_report
            state.messages.extend(reviewer_result.messages)
            await emit("Reviewer", "done", "报告终审完成",
                       elapsed=round(time.time() - pipeline_start, 1))
        except asyncio.TimeoutError:
            await emit("Reviewer", "warning", "终审超时，已使用草稿作为最终报告")
            state.final_report = state.draft or self._build_fallback_report(
                state,
                "Reviewer 未能在超时时间内完成终审",
            )
        except Exception as e:
            await emit("Reviewer", "warning", f"终审出错，已使用草稿作为最终报告: {type(e).__name__}")
            state.final_report = state.draft or self._build_fallback_report(
                state,
                f"Reviewer 生成失败：{type(e).__name__}",
            )

        total_elapsed = round(time.time() - pipeline_start, 1)
        await emit("system", "completed", "研究任务完成", report=state.final_report, elapsed=total_elapsed)
        return state.final_report
