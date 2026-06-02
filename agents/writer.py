"""Writer Agent - synthesizes research into a structured report."""

from __future__ import annotations

from agents.base import BaseAgent, AgentState, get_current_date

WRITER_PROMPT = """你是一个研究团队的撰稿人（Writer）。

你的职责：
1. 基于各研究员的研究结果，撰写一份结构完整、逻辑清晰的研究报告初稿
2. 确保报告覆盖所有关键方面
3. 引用具体数据和来源
4. 每个关键结论必须标注来源 URL

报告结构：
# [研究课题]

## 摘要
（200字以内的核心结论）

## 背景与概述
（研究课题的背景和意义）

## 主要发现
（分主题呈现关键发现，每个主题一个小节）
- 每个发现标注来源：[来源: URL]

## 数据与分析
（关键数据的呈现和分析）
- 数据标注时间，格式：[来源: URL, 时间: YYYY-MM]

## 结论与建议
（总结核心结论，给出建议）

## 参考来源
（列出所有引用的信息来源，格式：编号. 标题 - URL）

注意：
- 语言专业、客观
- 有数据支撑，每个关键结论标注 URL
- 逻辑连贯
- 篇幅适中（1500-3000字）
- 参考来源章节必须完整列出报告中引用的所有 URL"""


class WriterAgent(BaseAgent):
    """Synthesizes research results into a final report."""

    def __init__(self):
        super().__init__(
            name="Writer",
            role="writer",
            system_prompt=WRITER_PROMPT,
        )

    def run(self, state: AgentState, **kwargs) -> AgentState:
        state.status = "running"
        state.current_agent = self.name

        self._emit_think("正在整理研究材料...")

        research_text = ""
        for task_id, result in state.research_results.items():
            research_text += f"\n### {result.get('title', task_id)}\n{result.get('content', '')}\n"

        prompt = f"""今天是 {get_current_date()}。

原始研究课题：{state.task}

## 各研究员的研究结果
{research_text}

请基于以上研究结果，撰写一份完整的研究报告初稿。
注意：引用数据时标注时间，优先使用最新的数据和趋势。"""

        self._emit_think("正在撰写报告，预计需要一些时间...")
        state.draft = self._chat_with_thinking(prompt)
        self._emit_think(f"草稿完成，共 {len(state.draft)} 字")

        self._add_message(state, "Reviewer", state.draft[:300])
        state.status = "idle"
        return state
