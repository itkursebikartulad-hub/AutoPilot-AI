
"""
AutoPilot AI — Autonomous Income Engine

Evaluates two income channels:
1. Selling the system's own online services.
2. Completing paid online tasks.

This module evaluates opportunities using supplied data.
It does not invent market demand, execute payments, publish listings,
or accept jobs automatically.
"""

from dataclasses import dataclass, asdict
from typing import Literal, Optional
from enum import Enum


class IncomeChannel(str, Enum):
    OWN_SERVICE = "own_service"
    PAID_TASK = "paid_task"


class OpportunityStatus(str, Enum):
    REJECTED = "rejected"
    LOW_PROFIT = "low_profit"
    REVIEW_REQUIRED = "review_required"
    PROMISING = "promising"


@dataclass
class IncomeOpportunity:
    title: str
    channel: IncomeChannel
    description: str = ""

    # Expected revenue in USD
    expected_revenue: float = 0.0

    # Platform fees, payment fees, and other costs
    platform_fees: float = 0.0
    operating_costs: float = 0.0

    # Estimated work time in hours
    estimated_hours: float = 1.0

    # Confidence that the opportunity is real, from 0 to 1
    confidence: float = 0.5

    # Risk from 0 to 1
    risk: float = 0.5

    # Evidence source or URL
    source: Optional[str] = None

    # Whether the opportunity has been verified
    verified: bool = False


@dataclass
class OpportunityEvaluation:
    title: str
    channel: str
    expected_revenue: float
    total_costs: float
    expected_profit: float
    profit_per_hour: float
    confidence: float
    risk: float
    score: float
    status: str
    verified: bool
    source: Optional[str]

    def to_dict(self) -> dict:
        return asdict(self)


class IncomeEngine:
    """
    Main decision engine for comparing income opportunities.
    """

    def __init__(
        self,
        minimum_profit_usd: float = 2.0,
        minimum_hourly_profit_usd: float = 1.0,
        minimum_confidence: float = 0.40,
        maximum_risk: float = 0.80,
    ):
        self.minimum_profit_usd = minimum_profit_usd
        self.minimum_hourly_profit_usd = minimum_hourly_profit_usd
        self.minimum_confidence = minimum_confidence
        self.maximum_risk = maximum_risk

    @staticmethod
    def _validate(opportunity: IncomeOpportunity) -> None:
        if not opportunity.title.strip():
            raise ValueError("Opportunity title cannot be empty.")

        values = {
            "expected_revenue": opportunity.expected_revenue,
            "platform_fees": opportunity.platform_fees,
            "operating_costs": opportunity.operating_costs,
            "estimated_hours": opportunity.estimated_hours,
            "confidence": opportunity.confidence,
            "risk": opportunity.risk,
        }

        for name, value in values.items():
            if value < 0:
                raise ValueError(f"{name} cannot be negative.")

        if opportunity.estimated_hours <= 0:
            raise ValueError("estimated_hours must be greater than zero.")

        if not 0 <= opportunity.confidence <= 1:
            raise ValueError("confidence must be between 0 and 1.")

        if not 0 <= opportunity.risk <= 1:
            raise ValueError("risk must be between 0 and 1.")

        if not isinstance(opportunity.channel, IncomeChannel):
            raise ValueError("Invalid income channel.")

    def evaluate(
        self,
        opportunity: IncomeOpportunity,
    ) -> OpportunityEvaluation:

        self._validate(opportunity)

        total_costs = (
            opportunity.platform_fees
            + opportunity.operating_costs
        )

        profit = opportunity.expected_revenue - total_costs

        profit_per_hour = (
            profit / opportunity.estimated_hours
        )

        # Unverified opportunities receive a lower score.
        verification_factor = 1.0 if opportunity.verified else 0.65

        # Score balances profitability, confidence, risk and evidence.
        profitability_score = max(0.0, min(profit_per_hour / 20, 1.0))
        confidence_score = opportunity.confidence
        risk_score = 1.0 - opportunity.risk

        score = (
            profitability_score * 0.40
            + confidence_score * 0.30
            + risk_score * 0.20
            + verification_factor * 0.10
        ) * 100

        if profit <= 0:
            status = OpportunityStatus.REJECTED

        elif (
            profit < self.minimum_profit_usd
            or profit_per_hour < self.minimum_hourly_profit_usd
        ):
            status = OpportunityStatus.LOW_PROFIT

        elif (
            opportunity.confidence < self.minimum_confidence
            or opportunity.risk > self.maximum_risk
            or not opportunity.verified
        ):
            status = OpportunityStatus.REVIEW_REQUIRED

        else:
            status = OpportunityStatus.PROMISING

        return OpportunityEvaluation(
            title=opportunity.title,
            channel=opportunity.channel.value,
            expected_revenue=round(opportunity.expected_revenue, 2),
            total_costs=round(total_costs, 2),
            expected_profit=round(profit, 2),
            profit_per_hour=round(profit_per_hour, 2),
            confidence=round(opportunity.confidence, 2),
            risk=round(opportunity.risk, 2),
            score=round(score, 2),
            status=status.value,
            verified=opportunity.verified,
            source=opportunity.source,
        )

    def rank_opportunities(
        self,
        opportunities: list[IncomeOpportunity],
    ) -> list[OpportunityEvaluation]:

        results = [
            self.evaluate(item)
            for item in opportunities
        ]

        # Best verified, profitable opportunities come first.
        results.sort(
            key=lambda item: (
                item.status == OpportunityStatus.PROMISING.value,
                item.verified,
                item.score,
                item.expected_profit,
            ),
            reverse=True,
        )

        return results

    def choose_best(
        self,
        opportunities: list[IncomeOpportunity],
    ) -> Optional[OpportunityEvaluation]:

        ranked = self.rank_opportunities(opportunities)

        for item in ranked:
            if item.status == OpportunityStatus.PROMISING.value:
                return item

        return None

    def compare_channels(
        self,
        opportunities: list[IncomeOpportunity],
    ) -> dict:

        ranked = self.rank_opportunities(opportunities)

        own_services = [
            item for item in ranked
            if item.channel == IncomeChannel.OWN_SERVICE.value
        ]

        paid_tasks = [
            item for item in ranked
            if item.channel == IncomeChannel.PAID_TASK.value
        ]

        return {
            "own_services": [
                item.to_dict() for item in own_services
            ],
            "paid_tasks": [
                item.to_dict() for item in paid_tasks
            ],
            "best_opportunity": (
                self.choose_best(opportunities).to_dict()
                if self.choose_best(opportunities)
                else None
            ),
            "total_opportunities": len(ranked),
        }
