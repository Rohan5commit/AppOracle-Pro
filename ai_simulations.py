"""
AI Simulations and Predictions Module for AppOracle Pro

Uses Grok API for fast reasoning to perform:
- Monte Carlo simulations on app category growth
- Predictive analytics for emerging app trends
- App build and pricing recommendations

References: data/pipeline.py, models.py, utils.py
"""

import logging
import json
import os
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pandas as pd
import sys

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REQUIRED_BUILD_KEYS = {
    "rank", "name", "category", "revenue_potential", "success_probability"
}

# Grok SDK (optional) — must be initialized before resolve_ai_provider()
try:
    from xai_grok_sdk import GrokClient
    GROK_AVAILABLE = True
except Exception:
    logger.warning("xai-grok-sdk not installed. AI simulations will be disabled.")
    GROK_AVAILABLE = False
    GrokClient = None


def _config_get(key: str, default: str = "") -> str:
    try:
        from app.config_manager import get
        return get(key, default)
    except ImportError:
        return os.getenv(key, default) or default


def resolve_ai_provider() -> str:
    """Resolve AI provider: auto | grok | mock."""
    mode = (_config_get("AI_PROVIDER", "auto") or "auto").lower()
    if mode in ("grok", "mock"):
        return mode
    grok_key = _config_get("GROK_API_KEY", "")
    if grok_key and grok_key != "your_grok_api_key_here" and GROK_AVAILABLE:
        return "grok"
    return "mock"


def validate_json_response(data: Dict, required_keys: set) -> bool:
    if not isinstance(data, dict):
        return False
    return required_keys.issubset(data.keys())


def validate_builds_list(builds: List[Dict]) -> bool:
    if not isinstance(builds, list) or not builds:
        return False
    return all(validate_json_response(b, REQUIRED_BUILD_KEYS) for b in builds[:3])


def derive_market_gaps_from_simulations(sim_results: List[Dict]) -> Dict[str, List[str]]:
    """Build market gap hints from high-volatility / high-growth categories."""
    gaps: Dict[str, List[str]] = {}
    for r in sim_results:
        if r.get("status") != "ok":
            continue
        cat = r.get("category", "Unknown")
        if r.get("median_growth_pct", 0) > 8:
            gaps[cat] = [
                "AI-powered personalization",
                "Offline-first experience",
                "Cross-platform sync",
            ]
        elif r.get("volatility", 0) > 15:
            gaps[cat] = ["Niche underserved segment", "Premium positioning"]
    return gaps


__all__ = [
    "GrokSimulator",
    "resolve_ai_provider",
    "get_grok_simulator",
    "predict_top_builds",
    "derive_market_gaps_from_simulations",
    "validate_json_response",
    "validate_builds_list",
    "GROK_AVAILABLE",
]


class GrokSimulator:
    """
    Grok-powered simulator for Monte Carlo and predictive analytics.

    Uses fast reasoning to generate predictions on app market trends.
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Grok simulator.

        Args:
            api_key: Grok API key (defaults to GROK_API_KEY env var)
        """
        self.api_key = api_key or _config_get("GROK_API_KEY", "")
        self.client = None

        if not self.api_key:
            logger.warning("GROK_API_KEY not found in environment variables")
            return

        if GROK_AVAILABLE:
            try:
                self.client = GrokClient(api_key=self.api_key)
                logger.info("GrokClient initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize GrokClient: {str(e)}")
        else:
            logger.warning("Grok SDK not available. Using mock simulator.")

    def is_available(self) -> bool:
        """Check if Grok client is available and initialized"""
        return resolve_ai_provider() == "grok" and self.client is not None

    def test_connection(self) -> Dict[str, Any]:
        """Health check for Grok API."""
        if resolve_ai_provider() == "mock":
            return {"ok": False, "mode": "mock", "message": "AI_PROVIDER=mock or no API key"}
        if not GROK_AVAILABLE:
            return {"ok": False, "mode": "unavailable", "message": "xai-grok-sdk not installed"}
        if not self.api_key:
            return {"ok": False, "mode": "no_key", "message": "GROK_API_KEY not set"}
        if not self.client:
            return {"ok": False, "mode": "init_failed", "message": "GrokClient failed to initialize"}
        try:
            response = self.client.complete(
                prompt='Return JSON only: {"status":"ok"}',
                use_fast_reasoning=True,
                max_tokens=32,
                temperature=0,
            )
            parsed = self._parse_grok_response(response)
            ok = parsed.get("status") == "ok"
            return {"ok": ok, "mode": "grok", "message": "Connected" if ok else "Unexpected response"}
        except Exception as e:
            return {"ok": False, "mode": "error", "message": str(e)}

    def generate_narrative(self, simulation_result: Dict) -> Dict:
        """
        Generate human-readable narrative from computed simulation stats.
        Grok explains numbers; does not invent percentiles.
        """
        if resolve_ai_provider() == "mock" or not self.client:
            return {
                "summary": (
                    f"Category {simulation_result.get('category', 'N/A')}: "
                    f"median growth {simulation_result.get('median_growth_pct', 0)}% "
                    f"(P5–P95: {simulation_result.get('percentile_5')}–"
                    f"{simulation_result.get('percentile_95')}%)."
                ),
                "recommendation": "BUY"
                if simulation_result.get("median_growth_pct", 0) > 5
                else "HOLD",
                "source": "mock",
            }

        prompt = f"""Explain this statistically computed forecast in 2 sentences. Do NOT change the numbers.

{json.dumps(simulation_result)}

Return JSON: {{"summary": "...", "recommendation": "BUY|HOLD|SELL"}}"""
        try:
            response = self.client.complete(
                prompt=prompt, use_fast_reasoning=True, max_tokens=400, temperature=0.3
            )
            result = self._parse_grok_response(response)
            if validate_json_response(result, {"summary", "recommendation"}):
                result["source"] = "grok"
                return result
        except Exception as e:
            logger.error("Narrative generation failed: %s", e)
        cat = simulation_result.get("category", "N/A")
        med = simulation_result.get("median_growth_pct", 0)
        return {
            "summary": f"Category {cat}: median growth {med}% (statistical model).",
            "recommendation": "BUY" if med > 5 else "HOLD",
            "source": "fallback",
        }

    def monte_carlo_trends(
        self,
        trends_json: str,
        simulations: int = 1000,
        confidence_level: float = 0.95
    ) -> Dict:
        """
        Perform Monte Carlo simulation on category growth trends.

        Uses Grok's fast reasoning to analyze historical trends and simulate
        future category growth trajectories.

        Args:
            trends_json: JSON string with historical trend data
            simulations: Number of Monte Carlo simulations (default 1000)
            confidence_level: Confidence level for predictions (0.95 = 95%)

        Returns:
            Dictionary with simulation results:
            {
                "category": str,
                "simulations": int,
                "median_growth": float,
                "percentile_5": float,
                "percentile_95": float,
                "mean_growth": float,
                "volatility": float,
                "probability_growth": float,
                "confidence": float,
                "recommendation": str
            }
        """
        if not self.client:
            logger.warning("Grok client not available, returning mock results")
            return self._mock_monte_carlo()

        try:
            # Prepare prompt for Grok with fast reasoning
            prompt = f"""Use fast reasoning to perform Monte Carlo simulation analysis.

Historical Trends Data:
{trends_json}

Task: Analyze {simulations} Monte Carlo simulations on app category growth.

Please provide:
1. Median growth rate across all simulations
2. 5th percentile growth (pessimistic scenario)
3. 95th percentile growth (optimistic scenario)
4. Mean growth rate
5. Growth volatility (standard deviation)
6. Probability of positive growth
7. Confidence in predictions based on data completeness
8. Investment recommendation (STRONG_BUY, BUY, HOLD, SELL, AVOID)

Return ONLY valid JSON with these exact fields:
{{
    "median_growth": <float>,
    "percentile_5": <float>,
    "percentile_95": <float>,
    "mean_growth": <float>,
    "volatility": <float>,
    "probability_growth": <float>,
    "confidence": <float>,
    "recommendation": "<string>"
}}"""

            logger.info("Calling Grok API for Monte Carlo simulation...")

            # Call Grok with fast reasoning
            response = self.client.complete(
                prompt=prompt,
                use_fast_reasoning=True,
                max_tokens=1000,
                temperature=0.7
            )

            # Parse response
            result = self._parse_grok_response(response)

            logger.info(f"Monte Carlo simulation completed successfully")
            return result

        except Exception as e:
            logger.error(f"Error during Monte Carlo simulation: {str(e)}")
            return self._mock_monte_carlo()

    def predict_category_growth(
        self,
        category: str,
        historical_data: Dict
    ) -> Dict:
        """
        Predict growth potential for app category.

        Args:
            category: App category name
            historical_data: Dictionary with historical metrics

        Returns:
            Prediction results with growth metrics
        """
        if not self.client:
            return self._mock_prediction(category)

        try:
            # Prepare data JSON
            data_json = json.dumps(historical_data, default=str)

            # Call Monte Carlo simulation
            mc_results = self.monte_carlo_trends(data_json, simulations=1000)

            # Enrich with category-specific insights
            prompt = f"""Analyze the {category} app category and Monte Carlo results:

Monte Carlo Results:
{json.dumps(mc_results)}

Provide:
1. Growth drivers in this category
2. Market saturation level (0-100)
3. Recommended positioning (Premium, Standard, Budget)
4. Market gaps (unfulfilled needs)
5. 6-month and 12-month growth forecasts

Return JSON:
{{
    "category": "{category}",
    "growth_drivers": [<list of strings>],
    "market_saturation": <int>,
    "positioning": "<string>",
    "market_gaps": [<list of strings>],
    "forecast_6m": <float>,
    "forecast_12m": <float>
}}"""

            response = self.client.complete(
                prompt=prompt,
                use_fast_reasoning=True,
                max_tokens=1500,
                temperature=0.7
            )

            prediction = self._parse_grok_response(response)
            prediction.update(mc_results)

            return prediction

        except Exception as e:
            logger.error(f"Error predicting category growth: {str(e)}")
            return self._mock_prediction(category)

    def predict_app_builds(
        self,
        top_categories: List[Dict],
        market_gaps: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Predict top 10 app builds for emerging opportunities.

        Args:
            top_categories: List of top categories with metrics
            market_gaps: Optional dictionary of identified market gaps

        Returns:
            List of predicted app builds with specs
        """
        if not self.client:
            return self._mock_app_builds()

        try:
            # Prepare category data
            categories_json = json.dumps(top_categories, default=str)
            gaps_json = json.dumps(market_gaps or {}, default=str)

            prompt = f"""Analyze market gaps and predict top 10 app build opportunities.

Top Categories:
{categories_json}

Identified Market Gaps:
{gaps_json}

Generate top 10 app build predictions with:
1. App name
2. Category
3. Target audience
4. Core features (3-5 bullet points)
5. Estimated pricing ($9.99-$99.99)
6. Revenue potential (annual)
7. Market entry difficulty (1-10, 10=hardest)
8. Time to build (weeks)
9. Competitive advantage
10. Success probability (0-100%)

Return JSON array:
[
    {{
        "rank": <int>,
        "name": "<string>",
        "category": "<string>",
        "audience": "<string>",
        "features": [<list>],
        "price": <float>,
        "revenue_potential": <float>,
        "difficulty": <int>,
        "build_time": <int>,
        "advantage": "<string>",
        "success_probability": <float>
    }},
    ...
]"""

            response = self.client.complete(
                prompt=prompt,
                use_fast_reasoning=True,
                max_tokens=3000,
                temperature=0.8
            )

            # Parse JSON array response
            builds = self._parse_grok_json_array(response)

            logger.info(f"Generated predictions for {len(builds)} app builds")
            return builds

        except Exception as e:
            logger.error(f"Error predicting app builds: {str(e)}")
            return self._mock_app_builds()

    def analyze_marketing_strategy(
        self,
        app_data: Dict
    ) -> Dict:
        """
        Analyze and recommend marketing strategies.

        Args:
            app_data: Dictionary with app information

        Returns:
            Marketing strategy recommendations
        """
        if not self.client:
            return self._mock_marketing()

        try:
            data_json = json.dumps(app_data, default=str)

            prompt = f"""Analyze app and recommend marketing strategy.

App Data:
{data_json}

Provide marketing recommendations:
1. Primary target audience (demographics)
2. Marketing channels (3-5 channels with allocation %)
3. Messaging strategy
4. User acquisition cost estimate
5. Launch timeline (weeks)
6. Growth hacking tactics

Return JSON:
{{
    "audience": {{
        "primary": "<string>",
        "secondary": "<string>",
        "age_range": "<string>",
        "interests": [<list>]
    }},
    "channels": [
        {{"name": "<string>", "allocation": <float>, "description": "<string>"}},
        ...
    ],
    "messaging": "<string>",
    "uac_estimate": <float>,
    "launch_timeline": <int>,
    "growth_tactics": [<list>]
}}"""

            response = self.client.complete(
                prompt=prompt,
                use_fast_reasoning=True,
                max_tokens=2000,
                temperature=0.7
            )

            strategy = self._parse_grok_response(response)
            return strategy

        except Exception as e:
            logger.error(f"Error analyzing marketing: {str(e)}")
            return self._mock_marketing()

    # ===========================
    # Helper Methods
    # ===========================

    def _parse_grok_response(self, response: str) -> Dict:
        """
        Parse JSON from Grok response.

        Handles various response formats and extracts JSON safely.
        """
        try:
            # If response is already a dict, return it
            if isinstance(response, dict):
                return response

            # Try to find JSON in response
            response_str = str(response).strip()

            # Look for JSON object
            if response_str.startswith("{"):
                # Find closing brace
                brace_count = 0
                for i, char in enumerate(response_str):
                    if char == "{":
                        brace_count += 1
                    elif char == "}":
                        brace_count -= 1
                        if brace_count == 0:
                            json_str = response_str[:i+1]
                            return json.loads(json_str)

            # Try parsing entire response
            return json.loads(response_str)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Grok response: {str(e)}")
            return {}
        except Exception as e:
            logger.error(f"Unexpected error parsing response: {str(e)}")
            return {}

    def _parse_grok_json_array(self, response: str) -> List[Dict]:
        """Parse JSON array from Grok response."""
        try:
            response_str = str(response).strip()

            # Look for JSON array
            if response_str.startswith("["):
                # Find closing bracket
                bracket_count = 0
                for i, char in enumerate(response_str):
                    if char == "[":
                        bracket_count += 1
                    elif char == "]":
                        bracket_count -= 1
                        if bracket_count == 0:
                            json_str = response_str[:i+1]
                            return json.loads(json_str)

            # Try parsing entire response
            return json.loads(response_str)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON array: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error parsing array: {str(e)}")
            return []

    # ===========================
    # Mock Methods (Fallback)
    # ===========================

    def _mock_monte_carlo(self) -> Dict:
        """Generate mock Monte Carlo results"""
        return {
            "median_growth": 0.15,
            "percentile_5": 0.05,
            "percentile_95": 0.35,
            "mean_growth": 0.18,
            "volatility": 0.12,
            "probability_growth": 0.85,
            "confidence": 0.72,
            "recommendation": "BUY"
        }

    def _mock_prediction(self, category: str) -> Dict:
        """Generate mock prediction for category"""
        return {
            "category": category,
            "growth_drivers": [
                "Increasing smartphone adoption",
                "Rising consumer spending",
                "Platform improvements"
            ],
            "market_saturation": 65,
            "positioning": "Premium",
            "market_gaps": [
                "AI-powered personalization",
                "Offline functionality",
                "Cross-platform sync"
            ],
            "forecast_6m": 0.22,
            "forecast_12m": 0.38,
            "median_growth": 0.15,
            "percentile_5": 0.05,
            "percentile_95": 0.35,
            "mean_growth": 0.18,
            "volatility": 0.12,
            "probability_growth": 0.85,
            "confidence": 0.72,
            "recommendation": "BUY"
        }

    def _mock_app_builds(self) -> List[Dict]:
        """Generate mock app build predictions"""
        return [
            {
                "rank": 1,
                "name": "HealthSync Pro",
                "category": "Health & Fitness",
                "audience": "Fitness enthusiasts, 25-45",
                "features": [
                    "AI workout recommendation",
                    "Social challenges",
                    "Wearable integration",
                    "Nutrition tracking"
                ],
                "price": 9.99,
                "revenue_potential": 2500000.0,
                "difficulty": 6,
                "build_time": 16,
                "advantage": "Unique AI personalization engine",
                "success_probability": 0.78
            },
            {
                "rank": 2,
                "name": "SmartBudget AI",
                "category": "Finance",
                "audience": "Young professionals, 22-35",
                "features": [
                    "AI spending prediction",
                    "Bill reminders",
                    "Investment suggestions",
                    "Budget optimization"
                ],
                "price": 4.99,
                "revenue_potential": 1800000.0,
                "difficulty": 7,
                "build_time": 20,
                "advantage": "Financial literacy focus",
                "success_probability": 0.72
            },
            {
                "rank": 3,
                "name": "MindFlow Meditation",
                "category": "Health & Fitness",
                "audience": "Wellness seekers, 20-50",
                "features": [
                    "Personalized meditations",
                    "Mood tracking",
                    "Community support",
                    "Sleep optimization"
                ],
                "price": 6.99,
                "revenue_potential": 2100000.0,
                "difficulty": 5,
                "build_time": 12,
                "advantage": "Content library + AI",
                "success_probability": 0.81
            }
        ]

    def _mock_marketing(self) -> Dict:
        """Generate mock marketing strategy"""
        return {
            "audience": {
                "primary": "Tech-savvy professionals",
                "secondary": "Early adopters",
                "age_range": "25-40",
                "interests": ["productivity", "technology", "innovation"]
            },
            "channels": [
                {
                    "name": "App Store Optimization",
                    "allocation": 0.30,
                    "description": "Keyword optimization, screenshots, reviews"
                },
                {
                    "name": "Social Media",
                    "allocation": 0.25,
                    "description": "TikTok, Instagram, YouTube influencers"
                },
                {
                    "name": "Content Marketing",
                    "allocation": 0.20,
                    "description": "Blog posts, tutorials, webinars"
                },
                {
                    "name": "Paid Advertising",
                    "allocation": 0.15,
                    "description": "Facebook/Google ads, retargeting"
                },
                {
                    "name": "PR & Partnerships",
                    "allocation": 0.10,
                    "description": "Press releases, brand partnerships"
                }
            ],
            "messaging": "Empower users with intelligent automation",
            "uac_estimate": 2.50,
            "launch_timeline": 4,
            "growth_tactics": [
                "Viral loop with referral bonus",
                "Free trial with premium features",
                "Community building program",
                "Integration partnerships"
            ]
        }


# ===========================
# Convenience Functions
# ===========================

def get_grok_simulator() -> GrokSimulator:
    """Get or create Grok simulator instance"""
    return GrokSimulator()


def run_monte_carlo_simulation(trends_data: str) -> Dict:
    """
    Quick function to run Monte Carlo simulation.

    Args:
        trends_data: JSON string with trend data

    Returns:
        Simulation results
    """
    simulator = get_grok_simulator()
    return simulator.monte_carlo_trends(trends_data)


def predict_top_builds(
    categories: List[Dict],
    market_gaps: Optional[Dict] = None,
    simulation_results: Optional[List[Dict]] = None,
) -> List[Dict]:
    """
    Predict top app builds; optional simulation_results for scoring context.
    """
    simulator = get_grok_simulator()
    gaps = market_gaps
    if gaps is None and simulation_results:
        gaps = derive_market_gaps_from_simulations(simulation_results)
    builds = simulator.predict_app_builds(categories, gaps or {})
    if validate_builds_list(builds):
        return builds
    return simulator._mock_app_builds()


if __name__ == "__main__":
    # Test the simulator
    logger.info("Testing GrokSimulator...")

    simulator = GrokSimulator()

    if simulator.is_available():
        logger.info("Grok client is available - running live tests")

        # Test Monte Carlo
        test_trends = json.dumps({
            "category": "Games",
            "data_points": [
                {"date": "2024-01-01", "apps": 1000, "avg_rating": 4.2},
                {"date": "2024-02-01", "apps": 1150, "avg_rating": 4.3},
                {"date": "2024-03-01", "apps": 1320, "avg_rating": 4.35}
            ]
        })

        mc_results = simulator.monte_carlo_trends(test_trends)
        logger.info(f"Monte Carlo results: {mc_results}")

    else:
        logger.info("Grok client not available - using mock data")
        simulator = GrokSimulator()

        # Test with mock data
        mock_trends = json.dumps({"category": "Games", "growth": 0.15})
        mc_results = simulator.monte_carlo_trends(mock_trends)
        logger.info(f"Mock Monte Carlo results: {mc_results}")

        # Test app build predictions
        builds = predict_top_builds([
            {"name": "Games", "app_count": 500000, "growth": 0.18}
        ])
        logger.info(f"Predicted {len(builds)} app builds")
