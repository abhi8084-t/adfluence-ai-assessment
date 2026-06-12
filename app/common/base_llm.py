
from abc import ABC, abstractmethod
from typing import Any


class BaseLLMService(ABC):
    """Interface that all LLM service implementations must satisfy."""

    @abstractmethod
    def analyze_compliance(
        self,
        transcript: str,
        brand_rules: list[str],
    ) -> dict[str, Any]:
        """
        Run semantic compliance analysis on a transcript.

        Returns:
            {"is_compliant": bool, "reason": str, "violations": list[str]}
        """
        ...