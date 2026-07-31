"""Retail pricing pipeline entry point.

Flow:  Raw Data  ->  Clean Data  ->  Analytics  ->  LLM  ->  Final Report

Run with:  python main.py
"""

from __future__ import annotations

from src.config import settings
from src.services.data_prep import DataPrepService
from src.services.llm_analyzer import LLMAnalyzerService
from src.services.pricing_analyzer import PricingAnalyzerService
from src.services.tier_classifier import TierClassifierService
from src.services.report_visualizer import ReportVisualizerService
from src.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> None:
    logger.info("--- STARTING RETAIL PRICING PIPELINE ---")

    # 1. Prepare data: raw CSV -> clean DataFrame
    prep_service = DataPrepService(settings.DATA_PATH)
    clean_df = prep_service.process()

    # 2 & 3. Traditional analytics (maths + ML), no LLM involved
    pricing_service = PricingAnalyzerService(clean_df)
    pricing_insights = pricing_service.get_gender_pricing_insights(clean_df)
    revenue_drivers = pricing_service.get_top_revenue_drivers(clean_df)

    tier_service = TierClassifierService(clean_df)
    tiering_insights = tier_service.classify_tiers()

    # 4. Hand the structured analytics to the LLM service for narration
    logger.info("Generating automated insights via LLM (%s)...", settings.LLM_MODEL_NAME)
    llm_service = LLMAnalyzerService(
        api_key=settings.LLM_API_KEY,
        model_name=settings.LLM_MODEL_NAME,
        endpoint=settings.LLM_ENDPOINT,
    )
    final_report = llm_service.generate_executive_summary(
        pricing_insights=pricing_insights,
        revenue_drivers=revenue_drivers,
        tiering_insights=tiering_insights,
    )

    print("\n" + "=" * 60)
    with open("sales_report.txt", "w") as f:
        f.write(final_report)
    print("=" * 60 + "\n")
    visualizer = ReportVisualizerService(output_path="sales_report.pdf")  
    visualizer.build_report(
        executive_summary=final_report,
        pricing_insights=pricing_insights,
        revenue_drivers=revenue_drivers,
        tiering_insights=tiering_insights,
    )


if __name__ == "__main__":
    main()
