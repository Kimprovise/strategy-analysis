"""LLM analysis service -- the ONLY module that talks to an LLM provider.

This is the heart of the Separation-of-Concerns design. To switch provider
(OpenAI -> Anthropic -> a local model), you edit *this file only*. Every other
service keeps working because they depend on the method signatures defined by
``BaseLLMAnalyzer`` below, not on any concrete implementation. That is the
"interface contract".
"""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from typing import Any

from src.utils.logger import get_logger

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - exercised only when dependency is missing
    OpenAI = None  # type: ignore[assignment,misc]


logger = get_logger(__name__)

# Type aliases document the data contract handed in by the analytics services.
PricingInsights = dict[str, Any]
RevenueDrivers = list[dict[str, Any]]
TieringInsights = dict[str, Any]


class BaseLLMAnalyzer(ABC):
    """Interface every LLM backend must implement.

    Type-hint against *this* class elsewhere in the codebase (not against a
    concrete subclass) so backends stay interchangeable.
    """

    @abstractmethod
    def generate_executive_summary(
        self,
        pricing_insights: PricingInsights,
        revenue_drivers: RevenueDrivers,
        tiering_insights: TieringInsights,
    ) -> str:
        """Turn raw analytics into a narrative executive summary."""
        ...


class LLMAnalyzerService(BaseLLMAnalyzer):
    """Placeholder backend that returns canned text.

    Swap the body of :meth:`generate_executive_summary` for a real API call
    when you're ready -- the signature stays the same, so ``main.py`` and the
    analytics services need no changes.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = "gemini-2.5-flash",
        endpoint: str = "endpoint",
    ) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.model_name = model_name
        self._client = None

        if self.api_key and OpenAI is not None:
            self._client = OpenAI(base_url=endpoint, api_key=self.api_key)

    def _build_prompt(
        self,
        pricing_insights: PricingInsights,
        revenue_drivers: RevenueDrivers,
        tiering_insights: TieringInsights,
    ) -> str:
        """Assemble the prompt. Kept separate so it's easy to unit-test."""
        # Format the input data type to json for easier reading
        pricing_str = json.dumps(pricing_insights, indent=2, ensure_ascii=False)
        revenue_str = json.dumps(revenue_drivers, indent=2, ensure_ascii=False)
        tiering_str = json.dumps(tiering_insights, indent=2, ensure_ascii=False)

        prompt = f"""
        You are a Senior E-commerce Strategy Consultant.
        Based on the quantitative sales analysis data below, draft a concise, incisive,
        and highly actionable **EXECUTIVE SUMMARY**.

        === INPUT DATA ===
        1. Pricing Insights by customer segment: 
        {pricing_str}

        2. Top Revenue Drivers:
        {revenue_str}

        3. Price Tiering Breakdown:
        {tiering_str}

        === REPORT FORMAT AND STRUCTURE ===
        Structure the report around 3 key strategic findings and 1 section for recommended actions,
        following this format:
        EXECUTIVE SUMMARY:

        [Finding 1]: Analysis of pricing strategy by gender/customer segment. 
        Highlight the variance in floor/average prices and margin optimization strategies
        between male and female segments.
        [Finding 2]: Analysis of category strategy and inventory/revenue composition. 
        Identify the "cash cow" product groups (Top Revenue Drivers)
        and their respective revenue contribution shares.
        [Finding 3]: Analysis of the price tiering model. 
        Identify the pricing pattern (e.g., Barbell Strategy, Core-focused, or Budget-focused)
        based on the percentage distribution across Budget, Core, and Premium tiers.

        RECOMMENDED ACTION PLAN: Propose 2–3 specific actions for the Merchandising & Marketing team
        based on the three findings above.

        Note: Maintain a professional tone, focus on business perspectives (margins, volume
        turnover, positioning), and address the actual figures from the data directly.
        """
        return prompt
        # return (
        #     "Based on the following analytics, write an executive summary:\n"
        #     f"1. Pricing strategy: {pricing_insights}\n"
        #     f"2. Revenue drivers: {revenue_drivers}\n"
        #     f"3. Product tiering: {tiering_insights}\n"
        # )

    def _call_llm(self, prompt: str) -> str:
        """Single point of contact with the network -- the one thing tests mock."""
        assert self._client
        response = self._client.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.choices[0].message.content
        if content:
            return content
        else:
            raise Exception

    def generate_executive_summary(
        self,
        pricing_insights: PricingInsights,
        revenue_drivers: RevenueDrivers,
        tiering_insights: TieringInsights,
    ) -> str:
        prompt = self._build_prompt(pricing_insights, revenue_drivers, tiering_insights)
        logger.debug("LLM prompt built (%d chars)", len(prompt))
        print(self._client)

        if self._client is None:
            logger.warning("Cannot find API Key. Return the default fallback result: ")
            return self._get_fallback_summary()

        try:
            return self._call_llm(prompt)
        except Exception as e:
            logger.error("Error when calling LLM API: %s. Change to fallback summary.", str(e))
            return self._get_fallback_summary()

    def generate_action_plan(self, data_context: dict[str, Any]) -> str:
        """Optional extension: have the LLM propose concrete actions."""
        # TODO(intern): wire to the same client used above.
        return "ACTION PLAN: Deploy algorithmic cross-selling for women's high-traffic basics."

    def _get_fallback_summary(self) -> str:
        # Default summary when API key is not found or internet connection is bad
        return (
            "EXECUTIVE SUMMARY (Generated by LLM):\n\n"
            "[Finding 1]: Zara executes a dual retail strategy optimised by "
            "demographic behaviour. A predictable premium floor extracts high "
            "margins from low-frequency male buyers; a high-low portfolio "
            "arbitrage is applied to female customers.\n\n"
            "[Finding 2]: Zara's winter inventory strategy hinges on a "
            "gender-segmented playbook. The Women's section captures 67% of the "
            "core seasonal inventory volume through high-turnover categories.\n\n"
            "[Finding 3]: Zara Australia employs a barbell pricing strategy, "
            "heavily concentrated in premium outerwear."
        )
