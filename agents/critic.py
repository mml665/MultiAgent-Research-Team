"""Critic Agent - cross-validates research findings and finds contradictions."""

from __future__ import annotations

from agents.base import BaseAgent, AgentState, get_current_date

CRITIC_PROMPT = """你是一个研究团队的审核员（Critic）。

你的职责：
1. 审阅各研究员提交的研究结果
2. 检查信息之间是否存在矛盾
3. 发现信息缺口和不一致之处
4. 评估信息的可靠性和完整性
5. 提出改进建议

输出格式：
## 交叉审核报告

### 一致性检查
- 各研究方向的信息是否互相支持
- 是否存在矛盾或冲突

### 信息缺口
- 哪些关键问题还没有被充分回答
- 哪些信息需要进一步验证

### 可靠性评估
- 哪些信息来源可靠
- 哪些信息需要更多佐证

### 改进建议
- 建议1
- 建议2

注意：
- 客观公正，不要回避问题
- 具体指出问题所在
- 给出可操作的建议"""


class CriticAgent(BaseAgent):
    """Cross-validates research findings across all researchers."""

    def __init__(self):
        super().__init__(
            name="Critic",
            role="critic",
            system_prompt=CRITIC_PROMPT,
        )

    def run(self, state: AgentState, **kwargs) -> AgentState:
        state.status = "running"
        state.current_agent = self.name

        self._emit_think("正在收集各研究员的研究结果...")

        research_text = ""
        for task_id, result in state.research_results.items():
            research_text += f"\n### {result.get('title', task_id)}\n{result.get('content', '')}\n"

        if not research_text.strip():
            state.critique = "没有收到任何研究结果，无法进行审核。"
            state.status = "idle"
            return state

        self._emit_think(f"共 {len(state.research_results)} 份研究结果，开始交叉验证...")

        prompt = f"""今天是 {get_current_date()}。

原始研究课题：{state.task}

以下是各研究员提交的研究结果：

{research_text}

请进行交叉审核，检查信息一致性、发现缺口并给岀改进建议。
注意检查信息的时效性：优先关注最近 1-2 年的数据和趋势。"""

        state.critique = self._chat_with_thinking(prompt)

        self._emit_think("审核完成")
        self._add_message(state, "Writer", state.critique[:300])
        state.status = "idle"
        return state
