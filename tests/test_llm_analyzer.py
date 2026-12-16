"""Tests for the LLM analysis service and its interface contract."""

from __future__ import annotations

from typing import Any

import pytest

from src.services.llm_analyzer import BaseLLMAnalyzer, LLMAnalyzerService


@pytest.fixture
def service() -> LLMAnalyzerService:
    return LLMAnalyzerService(api_key="test-key", model_name="test-model")


@pytest.fixture
def sample_inputs() -> dict[str, Any]:
    return {
        "pricing_insights": {"Male": {"avg_price": 42.0}},
        "revenue_drivers": [{"category": "Outerwear", "revenue_share": 0.31}],
        "tiering_insights": {"premium": {"share": 0.5}},
    }


class TestInterfaceContract:
    """The whole point of BaseLLMAnalyzer: backends are interchangeable."""

    def test_service_is_a_base_analyzer(self, service: LLMAnalyzerService) -> None:
        assert isinstance(service, BaseLLMAnalyzer)

    def test_abstract_base_cannot_be_instantiated(self) -> None:
        with pytest.raises(TypeError):
            BaseLLMAnalyzer()  # type: ignore[abstract]

    def test_incomplete_backend_is_rejected(self) -> None:
        class BrokenBackend(BaseLLMAnalyzer):
            pass  # forgot to implement generate_executive_summary

        with pytest.raises(TypeError):
            BrokenBackend()  # type: ignore[abstract]

    def test_a_conforming_backend_can_be_swapped_in(self) -> None:
        class FakeBackend(BaseLLMAnalyzer):
            def generate_executive_summary(
                self, pricing_insights, revenue_drivers, tiering_insights
            ) -> str:  # noqa: E501
                return "fake summary"

        backend: BaseLLMAnalyzer = FakeBackend()
        assert backend.generate_executive_summary({}, [], {}) == "fake summary"


class TestBuildPrompt:
    def test_prompt_contains_all_three_sections(self, service, sample_inputs) -> None:
        prompt = service._build_prompt(**sample_inputs)
        assert "Pricing Insights by customer segment" in prompt
        assert "Top Revenue Drivers" in prompt
        assert "Price Tiering Breakdown" in prompt

    def test_prompt_embeds_the_input_data(self, service, sample_inputs) -> None:
        prompt = service._build_prompt(**sample_inputs)
        assert "Outerwear" in prompt
        assert "42.0" in prompt  # prompt is formatted to json.dumps instead of str


class TestGenerateExecutiveSummary:
    def test_returns_non_empty_string_without_api_key(self, sample_inputs) -> None:
        service = LLMAnalyzerService(api_key=None)
        result = service.generate_executive_summary(**sample_inputs)
        assert isinstance(result, str)
        assert result.strip()

    def test_fallback_is_clearly_labelled_without_api_key(self, sample_inputs) -> None:
        service = LLMAnalyzerService(api_key=None)
        result = service.generate_executive_summary(**sample_inputs)
        assert "EXECUTIVE SUMMARY UNAVAILABLE" in result
        assert "[Finding" not in result  # the fallback must not fabricate findings
