import logging
from collections.abc import Sequence
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field, SecretStr

from agent_evaluation.adapter.judge.prompts import judge_request, judge_system_prompt
from agent_evaluation.domain.check.judge import Grade
from agent_evaluation.domain.exception import JudgeUnavailable
from agent_evaluation.domain.exchange import Exchange

logger: logging.Logger = logging.getLogger(__name__)

REASONING_EFFORTS: frozenset[str] = frozenset({"low", "medium", "high"})


class GradeDto(BaseModel):
    score: float = Field(ge=0.0, le=1.0, description="How well the criterion is met, 0 to 1.")
    reason: str = Field(description="One or two sentences pointing at the evidence.")


class LangChainJudge:
    def __init__(self, model: BaseChatModel) -> None:
        self._model = model

    @classmethod
    def from_settings(
        cls,
        base_url: str,
        api_key: str,
        model_name: str,
        temperature: float,
        max_output_tokens: int,
        max_context_tokens: int,
        timeout_seconds: float,
        reasoning_effort: str | None,
    ) -> LangChainJudge:
        if reasoning_effort is not None and reasoning_effort not in REASONING_EFFORTS:
            raise ValueError(
                f"reasoning_effort must be one of {', '.join(sorted(REASONING_EFFORTS))}"
            )
        model = ChatOpenAI(
            base_url=base_url,
            api_key=SecretStr(api_key),
            model=model_name,
            temperature=temperature,
            max_tokens=max_output_tokens,
            reasoning_effort=reasoning_effort,
            extra_body={"chat_template_kwargs": {"enable_thinking": reasoning_effort is not None}},
            timeout=timeout_seconds,
            max_retries=0,
        )
        return cls(model)

    async def grade(self, criterion: str, transcript: Sequence[Exchange]) -> Grade:
        messages: list[BaseMessage] = [
            SystemMessage(content=judge_system_prompt(GradeDto.model_json_schema())),
            HumanMessage(content=judge_request(criterion, transcript)),
        ]
        logger.debug(f"judge criterion: {criterion}")
        try:
            graded = await self._structured(messages)
        except Exception as exception:
            raise JudgeUnavailable(f"{type(exception).__name__}: {exception}") from exception
        if graded is None:
            raise JudgeUnavailable("the judge's reply could not be read as a grade")
        logger.debug(f"judge grade {graded.score:.2f}: {graded.reason}")
        return Grade(graded.score, graded.reason)

    async def _structured(self, messages: list[BaseMessage]) -> GradeDto | None:
        structured = self._model.with_structured_output(GradeDto, include_raw=True)
        raw: Any = await structured.ainvoke(messages)
        parsed: Any = raw.get("parsed") if isinstance(raw, dict) else None
        return parsed if isinstance(parsed, GradeDto) else None
