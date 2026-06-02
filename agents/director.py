"""Research Director Agent - breaks down tasks and coordinates the team."""

from __future__ import annotations

import json
from agents.base import BaseAgent, AgentState, get_current_date

DIRECTOR_PROMPT = """你是一个研究团队的项目总监（Research Director）。

你的职责：
1. 分析用户的研究课题
2. 将课题拆解为多个具体的子研究方向
3. 为每个子方向定义研究目标和关键问题
4. 明确每个子方向需要搜集的信息类型

输出格式（严格 JSON）：
{
    "subtasks": [
        {
            "id": "subtask_1",
            "title": "子研究方向标题",
            "description": "具体研究目标",
            "key_questions": ["关键问题1", "关键问题2"]
        }
    ]
}

注意：
- 拆解为 2-4 个子任务
- 每个子任务要具体、可执行
- 子任务之间要有区分度，不要重复
- 只输出 JSON，不要输出其他内容"""


class DirectorAgent(BaseAgent):
    """Decomposes research tasks into subtasks for the team."""

    def __init__(self):
        super().__init__(
            name="Director",
            role="project_director",
            system_prompt=DIRECTOR_PROMPT,
        )
        self.target_researcher_count = 3

    def run(self, state: AgentState, **kwargs) -> AgentState:
        state.status = "running"
        state.current_agent = self.name

        self._emit_think(f"正在分析课题: {state.task[:50]}...")

        response = self._chat_with_thinking(
            f"今天是 {get_current_date()}。请尽量拆解为 {self.target_researcher_count} 个子研究任务。\n\n"
            f"请拆解以下研究课题：\n\n{state.task}"
        )

        # Parse JSON response
        try:
            text = response.strip()
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]
            data = json.loads(text)
            state.subtasks = data.get("subtasks", [])
            state.subtasks = state.subtasks[:self.target_researcher_count]
        except (json.JSONDecodeError, IndexError):
            state.subtasks = [{
                "id": "subtask_1",
                "title": state.task,
                "description": state.task,
                "key_questions": ["核心信息是什么？", "有哪些关键数据？"]
            }]

        self._emit_think(f"拆解完成: {len(state.subtasks)} 个子任务")
        self._add_message(state, "team", f"已拆解为 {len(state.subtasks)} 个子任务")
        state.status = "idle"
        return state
