"""Base agent class - all agents inherit from this."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Callable
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from agents.llm import get_llm

logger = logging.getLogger(__name__)


def get_current_date() -> str:
    """Return today's date as a string, e.g. '2026-05-31'."""
    return date.today().isoformat()


@dataclass
class AgentMessage:
    """Message passed between agents."""
    sender: str
    receiver: str
    content: str
    msg_type: str = "task"  # task, result, feedback, question


@dataclass
class AgentState:
    """Shared state across agents."""
    task: str = ""
    subtasks: list[dict] = field(default_factory=list)
    research_results: dict = field(default_factory=dict)
    critique: str = ""
    draft: str = ""
    final_report: str = ""
    messages: list[AgentMessage] = field(default_factory=list)
    status: str = "idle"  # idle, running, done, error
    current_agent: str = ""
    error: str = ""


class BaseAgent:
    """Base class for all agents in the research team."""

    def __init__(self, name: str, role: str, system_prompt: str):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.model: str | None = None
        self._temperature: float | None = None
        self._llm = None
        self._on_think: Callable[[str, str], None] | None = None

    @property
    def llm(self):
        if self._llm is None:
            self._llm = get_llm(model=self.model, temperature=self._temperature, timeout=60)
        return self._llm

    def set_model(self, model: str | None, temperature: float | None = None):
        """Set the model and temperature used by this agent and reset any cached client."""
        self.model = model
        self._temperature = temperature
        self._llm = None

    def set_think_callback(self, callback: Callable[[str, str], None]):
        """Set callback to emit thinking process: callback(agent_name, thinking_text)."""
        self._on_think = callback

    def _emit_think(self, text: str):
        """Emit a thinking update."""
        if self._on_think:
            self._on_think(self.name, text)

    def run(self, state: AgentState, **kwargs) -> AgentState:
        """Execute this agent's task. Override in subclasses."""
        raise NotImplementedError

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError, OSError)),
        reraise=True,
    )
    def _chat(self, messages: list[BaseMessage], **kwargs) -> str:
        """Call LLM with messages and return text response."""
        logger.info("[%s] LLM call with %d messages", self.name, len(messages))
        response = self.llm.invoke(
            [SystemMessage(content=self.system_prompt)] + messages,
            **kwargs,
        )
        return response.content or ""

    def _chat_with_thinking(self, user_prompt: str) -> str:
        """Call LLM and capture thinking process via streaming."""
        self._emit_think("正在思考中...")
        full_text = ""
        try:
            for chunk in self.llm.stream(
                [SystemMessage(content=self.system_prompt),
                 HumanMessage(content=user_prompt)]
            ):
                if chunk.content:
                    full_text += chunk.content
                    if len(full_text) % 100 < 10:
                        self._emit_think(full_text[-200:] if len(full_text) > 200 else full_text)
            self._emit_think(full_text[-300:] if len(full_text) > 300 else full_text)
        except Exception:
            full_text = self._chat([HumanMessage(content=user_prompt)])
            self._emit_think(full_text[:300])
        return full_text

    def _add_message(self, state: AgentState, receiver: str, content: str, msg_type: str = "result"):
        """Add a message to shared state."""
        state.messages.append(AgentMessage(
            sender=self.name,
            receiver=receiver,
            content=content[:500],
            msg_type=msg_type,
        ))
