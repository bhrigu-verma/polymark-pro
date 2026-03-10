"""Cross-Chain Arbitrage Service."""
import logging
from dataclasses import dataclass
from typing import Optional
from decimal import Decimal

logger = logging.getLogger(__name__)


@dataclass
class ChainQuote:
    chain: str
    price_yes: Decimal
    price_no: Decimal
    gas_cost: Decimal
    bridge_time_min: int
    volume_24h: Optional[Decimal] = None


@dataclass
class ArbitrageOpportunity:
    buy_chain: str
    sell_chain: str
    buy_price: Decimal
    sell_price: Decimal
    gross_profit: Decimal
    total_costs: Decimal
    net_profit: Decimal
    roi_percent: Decimal
    bridge_time_min: int
    confidence: str


class CrossChainArbitrage:
    """Detect cross-chain arbitrage opportunities."""

    # Supported chains
    SUPPORTED_CHAINS = ["polygon", "arbitrum", "base"]

    # Default gas costs (in USD)
    DEFAULT_GAS_COSTS = {
        "polygon": Decimal("0.02"),
        "arbitrum": Decimal("0.01"),
        "base": Decimal("0.005"),
    }

    # Default bridge times (in minutes)
    DEFAULT_BRIDGE_TIMES = {
        "polygon": 10,
        "arbitrum": 8,
        "base": 5,
    }

    def __init__(self, min_profit_threshold: float = 0.01):
        self.min_profit_threshold = Decimal(str(min_profit_threshold))

    def get_quotes(self) -> list[ChainQuote]:
        """Get quotes from all supported chains (mock for now)."""
        # In production, this would fetch real prices from each chain
        return [
            ChainQuote(
                chain="polygon",
                price_yes=Decimal("0.52"),
                price_no=Decimal("0.48"),
                gas_cost=self.DEFAULT_GAS_COSTS["polygon"],
                bridge_time_min=self.DEFAULT_BRIDGE_TIMES["polygon"],
            ),
            ChainQuote(
                chain="arbitrum",
                price_yes=Decimal("0.55"),
                price_no=Decimal("0.45"),
                gas_cost=self.DEFAULT_GAS_COSTS["arbitrum"],
                bridge_time_min=self.DEFAULT_BRIDGE_TIMES["arbitrum"],
            ),
            ChainQuote(
                chain="base",
                price_yes=Decimal("0.50"),
                price_no=Decimal("0.50"),
                gas_cost=self.DEFAULT_GAS_COSTS["base"],
                bridge_time_min=self.DEFAULT_BRIDGE_TIMES["base"],
            ),
        ]

    def calculate_spread(self, quote: ChainQuote) -> Decimal:
        """Calculate spread for a quote."""
        return abs(quote.price_yes - quote.price_no)

    def calculate_profit(
        self, buy_quote: ChainQuote, sell_quote: ChainQuote, size: Decimal
    ) -> dict:
        """Calculate profit potential for an arbitrage trade."""
        spread_buy = self.calculate_spread(buy_quote)
        spread_sell = self.calculate_spread(sell_quote)

        # Gross profit: spread capture on both legs
        gross_profit = size * (spread_buy + spread_sell) / 2

        # Total costs: gas on both chains
        total_costs = buy_quote.gas_cost + sell_quote.gas_cost

        # Net profit
        net_profit = gross_profit - total_costs

        # ROI calculation
        total_invested = size * 2
        roi = (net_profit / total_invested) * 100 if total_invested > 0 else 0

        return {
            "gross_profit": gross_profit.quantize(Decimal("0.0001")),
            "total_costs": total_costs.quantize(Decimal("0.0001")),
            "net_profit": net_profit.quantize(Decimal("0.0001")),
            "roi_percent": roi.quantize(Decimal("0.01")),
        }

    def find_opportunities(
        self, size: Decimal = Decimal("100")
    ) -> list[ArbitrageOpportunity]:
        """Find all arbitrage opportunities across chains."""
        quotes = self.get_quotes()
        opportunities = []

        for i, buy in enumerate(quotes):
            for j, sell in enumerate(quotes):
                if i == j:
                    continue

                # Look for price discrepancy (buy low, sell high)
                if buy.price_yes < sell.price_yes:
                    profit = self.calculate_profit(buy, sell, size)

                    if profit["net_profit"] > self.min_profit_threshold:
                        # Determine confidence based on profit margin
                        if profit["net_profit"] > 1.0:
                            confidence = "high"
                        elif profit["net_profit"] > 0.1:
                            confidence = "medium"
                        else:
                            confidence = "low"

                        opportunities.append(
                            ArbitrageOpportunity(
                                buy_chain=buy.chain,
                                sell_chain=sell.chain,
                                buy_price=buy.price_yes,
                                sell_price=sell.price_yes,
                                gross_profit=profit["gross_profit"],
                                total_costs=profit["total_costs"],
                                net_profit=profit["net_profit"],
                                roi_percent=profit["roi_percent"],
                                bridge_time_min=buy.bridge_time_min + sell.bridge_time_min,
                                confidence=confidence,
                            )
                        )

        # Sort by net profit
        return sorted(opportunities, key=lambda x: x.net_profit, reverse=True)

    def get_best_opportunity(
        self, size: Decimal = Decimal("100")
    ) -> Optional[ArbitrageOpportunity]:
        """Get the best arbitrage opportunity."""
        opportunities = self.find_opportunities(size)
        return opportunities[0] if opportunities else None

    def calculate_breakeven_size(self, buy_quote: ChainQuote, sell_quote: ChainQuote) -> Decimal:
        """Calculate minimum size needed to be profitable."""
        total_costs = buy_quote.gas_cost + sell_quote.gas_cost
        spread_total = self.calculate_spread(buy_quote) + self.calculate_spread(sell_quote)

        if spread_total == 0:
            return Decimal("999999")  # No spread = never profitable

        # breakeven: size * spread / 2 = costs
        breakeven = (total_costs * 2) / spread_total
        return breakeven.quantize(Decimal("0.01"))


cross_chain_arb = CrossChainArbitrage()
