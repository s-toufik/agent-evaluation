from typing import Any

from langchain_core.messages import BaseMessage


class FakeLLM:
    def __init__(self, parsed: list[Any] | None = None) -> None:
        self._parsed = list(parsed or [])
        self.calls: list[list[BaseMessage]] = []

    def with_structured_output(self, schema: type, include_raw: bool = True) -> _Structured:
        assert include_raw is True
        return _Structured(self)

    def prompt(self, call: int = -1) -> str:
        return "\n".join(str(message.content) for message in self.calls[call])


class _Structured:
    def __init__(self, llm: FakeLLM) -> None:
        self._llm = llm

    async def ainvoke(self, messages: list[BaseMessage]) -> dict:
        self._llm.calls.append(messages)
        return {"parsed": self._llm._parsed.pop(0)}
