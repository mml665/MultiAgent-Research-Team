"""Researcher Agent - collects information for assigned subtasks."""

from __future__ import annotations

import json
import os
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
from agents.base import BaseAgent, AgentState, get_current_date
from agents.tools import get_all_tools

MAX_SEARCH_ROUNDS = int(os.getenv("MAX_SEARCH_ROUNDS", "3"))

RESEARCHER_PROMPT = """你是一个研究团队的研究员（Researcher）。

当前日期：{current_date}

你的职责：
1. 根据分配的研究方向，搜集最新、最相关的信息
2. 使用搜索工具查找资料，优先搜索最近的信息
3. 搜索时在查询中加入时间限定（如 "{current_year}年"、"最新"、"近期"）
4. 对同一个方向进行多轮搜索，从不同角度搜集信息
5. 整理搜集到的信息，形成结构化的研究笔记
6. 每个关键结论必须标注信息来源 URL

搜索策略（请按顺序执行多轮搜索）：
- 第1轮：搜索主题概述和核心数据
- 第2轮：搜索具体案例、最新动态或补充数据
- 第3轮：搜索反方观点、风险或争议（如有必要）

输出格式：
## [研究方向标题]

### 核心发现
- 发现1 [来源: URL]
- 发现2 [来源: URL]

### 关键数据
- 数据1（标注时间）[来源: URL]
- 数据2（标注时间）[来源: URL]

### 信息来源
- 来源1（URL）
- 来源2（URL）

注意：
- 优先使用最近 1-2 年的信息
- 信息要具体，有数据支撑
- 区分事实和观点
- 如果信息不足，明确说明"""


class ResearcherAgent(BaseAgent):
    """Collects information for a specific research subtask."""

    def __init__(self, subtask_id: str, subtask_title: str, search_enabled: bool = True):
        super().__init__(
            name=f"Researcher-{subtask_id}",
            role="researcher",
            system_prompt=RESEARCHER_PROMPT,
        )
        self.subtask_id = subtask_id
        self.subtask_title = subtask_title
        self.search_enabled = search_enabled
        self.tools = get_all_tools()
        self._tool_map = {t.name: t for t in self.tools}

    def _execute_tool_calls(self, tool_calls: list[dict]) -> list[str]:
        """Execute tool calls and return results."""
        results = []
        for tc in tool_calls:
            tool_name = tc["name"]
            tool_args = tc["args"]
            if tool_name in self._tool_map:
                result = self._tool_map[tool_name].invoke(tool_args)
                results.append(f"【{tool_name}】{result}")
        return results

    def _run_multi_round_search(
        self, system_prompt: str, initial_messages: list, current_date: str
    ) -> str:
        """Run multi-round search loop. Returns accumulated tool results."""
        messages = list(initial_messages)
        all_tool_results = []

        for round_num in range(1, MAX_SEARCH_ROUNDS + 1):
            self._emit_think(f"第 {round_num}/{MAX_SEARCH_ROUNDS} 轮搜索...")

            response = self.llm.bind_tools(self.tools).invoke(messages)

            if not response.tool_calls:
                break

            tool_results = self._execute_tool_calls(response.tool_calls)
            all_tool_results.extend(tool_results)

            # Build messages for next round: add AI response + tool results
            messages.append(AIMessage(
                content=response.content or "",
                tool_calls=response.tool_calls,
            ))
            for tc, result in zip(response.tool_calls, tool_results):
                messages.append(ToolMessage(
                    content=result,
                    tool_call_id=tc["id"],
                ))

            self._emit_think(f"第 {round_num} 轮搜索完成，共收集 {len(all_tool_results)} 条结果")

            # Add a follow-up prompt for the next round
            messages.append(HumanMessage(content=(
                f"这是第 {round_num} 轮搜索结果。"
                f"如果还需要更多信息来全面覆盖研究方向，请继续搜索不同角度。"
                f"如果信息已经足够，请停止搜索。"
            )))

        return "\n\n".join(all_tool_results)

    def run(self, state: AgentState, subtask: dict | None = None, **kwargs) -> AgentState:
        state.status = "running"
        state.current_agent = self.name

        if subtask is None:
            subtask = {"title": state.task, "description": state.task, "key_questions": []}

        current_date = get_current_date()
        current_year = current_date[:4]

        system_prompt = self.system_prompt.format(
            current_date=current_date,
            current_year=current_year,
        )

        questions = "\n".join(f"- {q}" for q in subtask.get("key_questions", []))
        prompt = f"""今天是 {current_date}。请针对以下研究方向进行信息搜集：

研究方向：{subtask.get('title', state.task)}
研究目标：{subtask.get('description', state.task)}
关键问题：
{questions}

请使用搜索工具搜集相关信息（搜索时加上"{current_year}年"或"最新"等时间限定），然后整理成结构化笔记。"""

        self._emit_think(f"正在研究: {subtask.get('title', '')}...")

        try:
            if self.search_enabled:
                all_results = self._run_multi_round_search(
                    system_prompt,
                    [SystemMessage(content=system_prompt), HumanMessage(content=prompt)],
                    current_date,
                )
                self._emit_think("搜索完成，正在整理结果...")
                if all_results:
                    summary_prompt = (
                        f"今天是 {current_date}。基于以下多轮搜索结果，整理成结构化研究笔记，"
                        f"每个关键结论必须标注信息来源 URL：\n\n" + all_results
                    )
                    result_content = self._chat([HumanMessage(content=summary_prompt)]) or all_results
                else:
                    # No tool calls were made, use the initial response
                    response = self.llm.bind_tools(self.tools).invoke(
                        [SystemMessage(content=system_prompt), HumanMessage(content=prompt)]
                    )
                    result_content = response.content or "未获取到搜索结果"
            else:
                self._emit_think("搜索已关闭，正在基于模型知识整理研究笔记...")
                result_content = self._chat_with_thinking(prompt) or "无法生成研究笔记"

        except Exception as e:
            result_content = f"研究过程出错: {e}"

        self._emit_think(f"研究完成，共 {len(result_content)} 字")

        state.research_results[self.subtask_id] = {
            "title": subtask.get("title", ""),
            "content": result_content,
        }
        self._add_message(state, "Director", result_content[:300])
        state.status = "idle"
        return state
