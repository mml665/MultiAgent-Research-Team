"""Reviewer Agent - final review and polish of the report."""

from __future__ import annotations

from agents.base import BaseAgent, AgentState, get_current_date

REVIEWER_PROMPT = """你是一个研究团队的终审编辑（Reviewer）。

你的职责：
1. 审阅撰稿人提交的报告草稿
2. 结合审核员的反馈意见进行改进
3. 检查事实准确性（基于原始研究材料）
4. 修正逻辑漏洞和表述不清的地方
5. 优化报告结构和可读性
6. 输出最终版本

你必须：
- 保持原报告的核心内容和结论
- 根据审核员反馈修正问题（如有）
- 修正明显的事实错误
- 改善不流畅的表述
- 确保结构完整

直接输出最终版本的报告，不需要额外说明修改了什么。
如果报告质量已经很好，直接输出原文即可。"""


class ReviewerAgent(BaseAgent):
    """Final review and polish of the research report."""

    def __init__(self):
        super().__init__(
            name="Reviewer",
            role="reviewer",
            system_prompt=REVIEWER_PROMPT,
        )

    def run(self, state: AgentState, **kwargs) -> AgentState:
        state.status = "running"
        state.current_agent = self.name

        self._emit_think("正在收集原始材料用于事实核查...")

        research_text = ""
        for task_id, result in state.research_results.items():
            research_text += f"\n### {result.get('title', task_id)}\n{result.get('content', '')}\n"

        critique_section = f"\n## 审核员反馈\n{state.critique}\n" if state.critique else ""

        prompt = f"""今天是 {get_current_date()}。

## 原始研究材料
{research_text}

## 报告草稿
{state.draft}
{critique_section}
请审阅并输出最终版本。结合审核员反馈改进报告（如有）。如果草稿质量好，直接输出原文。
注意：确保报告反映最新信息，数据标注时间。"""

        self._emit_think("正在终审校对，检查事实准确性和表述...")
        state.final_report = self._chat_with_thinking(prompt)

        self._emit_think("终审完成")
        self._add_message(state, "team", "报告终审完成")
        state.status = "done"
        return state
