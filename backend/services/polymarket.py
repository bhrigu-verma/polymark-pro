"""Polymarket API client."""
from __future__ import annotations
import httpx
import json
from typing import Optional
from backend.config import get_settings

settings = get_settings()


class PolymarketClient:
    """Client for the Polymarket Gamma API.

    Uses the /public-search endpoint for full-text search,
    /markets for filtered queries, and CLOB for price history/spreads.
    """

    def __init__(self):
        self.base_url = settings.polymarket_api_url
        self.clob_url = settings.clob_api_url
        self._client = httpx.AsyncClient(timeout=15.0)

    async def search(
        self,
        q: str,
        sort: Optional[str] = None,
        ascending: bool = False,
        limit: int = 10,
        page: int = 1,
        tags: Optional[list[str]] = None,
        keep_closed_markets: bool = False,
    ) -> list[dict]:
        """Search markets via the /public-search endpoint.

        Args:
            q: Full-text search query
            sort: Sort by 'volume', 'liquidity', 'recent', 'created'
            ascending: Sort in ascending order
            limit: Number of results per type
            page: Page number
            tags: Filter by event tags (categories)
            keep_closed_markets: Include resolved markets
        """
        params = {
            "q": q,
            "limit_per_type": limit,
            "page": page,
            "keep_closed_markets": keep_closed_markets,
        }
        if sort:
            params["sort"] = sort
            params["ascending"] = ascending
        if tags:
            params["events_tag"] = ",".join(tags)

        resp = await self._client.get(f"{self.base_url}/public-search", params=params)
        resp.raise_for_status()
        data = resp.json()

        # Extract markets from events and candidates
        markets = []
        for event in data.get("events", []):
            for market in event.get("markets", []):
                market["_source"] = "event"
                markets.append(market)
        for candidate in data.get("candidates", []):
            if "markets" in candidate:
                for market in candidate.get("markets", []):
                    market["_source"] = "candidate"
                    markets.append(market)

        return markets[:limit]

    async def get_markets_filtered(
        self,
        volume_min: Optional[float] = None,
        volume_max: Optional[float] = None,
        liquidity_min: Optional[float] = None,
        liquidity_max: Optional[float] = None,
        end_date_min: Optional[str] = None,
        end_date_max: Optional[str] = None,
        order: str = "volume",
        ascending: bool = False,
        limit: int = 10,
        offset: int = 0,
        active: bool = True,
        closed: bool = False,
        tags: Optional[list[str]] = None,
    ) -> list[dict]:
        """Fetch filtered markets via /markets endpoint.

        Args:
            volume_min: Minimum 24h volume
            volume_max: Maximum 24h volume
            liquidity_min: Minimum liquidity
            liquidity_max: Maximum liquidity
            end_date_min: Markets ending after this date (ISO)
            end_date_max: Markets ending before this date (ISO)
            order: Sort order - 'volume', 'liquidity', 'created_date', 'end_date'
            ascending: Sort ascending
            limit: Number of results
            offset: Pagination offset
            active: Include active markets
            closed: Include closed markets
            tags: Filter by tags
        """
        params = {
            "limit": limit,
            "offset": offset,
            "active": active,
        }
        if closed:
            params["closed"] = "true"
        if volume_min is not None:
            params["volumeMin"] = volume_min
        if volume_max is not None:
            params["volumeMax"] = volume_max
        if liquidity_min is not None:
            params["liquidityMin"] = liquidity_min
        if liquidity_max is not None:
            params["liquidityMax"] = liquidity_max
        if end_date_min:
            params["endDateMin"] = end_date_min
        if end_date_max:
            params["endDateMax"] = end_date_max
        if tags:
            params["tags"] = ",".join(tags)
        if order:
            params["order"] = order
            params["ascending"] = str(ascending).lower()

        resp = await self._client.get(f"{self.base_url}/markets", params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_events_filtered(
        self,
        volume_min: Optional[float] = None,
        tag_id: Optional[str] = None,
        tag_slug: Optional[str] = None,
        order: str = "volume",
        ascending: bool = False,
        limit: int = 10,
        offset: int = 0,
    ) -> list[dict]:
        """Fetch filtered events via /events endpoint.

        Args:
            volume_min: Minimum total volume
            tag_id: Filter by tag ID
            tag_slug: Filter by tag slug
            order: Sort order - 'volume', 'liquidity', 'created_at'
            ascending: Sort ascending
            limit: Number of results
            offset: Pagination offset
        """
        params = {
            "limit": limit,
            "offset": offset,
            "order": order,
            "ascending": ascending,
        }
        if volume_min is not None:
            params["volume_min"] = volume_min
        if tag_id:
            params["tag_id"] = tag_id
        if tag_slug:
            params["tag_slug"] = tag_slug

        resp = await self._client.get(f"{self.base_url}/events", params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_markets(self, limit: int = 50, offset: int = 0, active: bool = True) -> list[dict]:
        """Fetch markets list (open markets) - legacy method."""
        params = {"limit": limit, "offset": offset, "active": active, "closed": False}
        resp = await self._client.get(f"{self.base_url}/markets", params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_market(self, condition_id: str) -> dict | None:
        """Fetch a single market by condition ID."""
        resp = await self._client.get(f"{self.base_url}/markets/{condition_id}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()

    async def search_markets(self, query: str, limit: int = 10) -> list[dict]:
        """Legacy search method - uses /events with slug_contains."""
        params = {"slug_contains": query, "limit": limit, "closed": False}
        resp = await self._client.get(f"{self.base_url}/events", params=params)
        resp.raise_for_status()
        events = resp.json()

        markets = []
        for event in events:
            for market in event.get("markets", []):
                if not market.get("closed", True):
                    markets.append(market)
                if len(markets) >= limit:
                    break
            if len(markets) >= limit:
                break
        return markets

    async def get_price_history(
        self,
        token_id: str,
        interval: str = "1d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> list[dict]:
        """Fetch price history from CLOB API.

        Args:
            token_id: CLOB token ID
            interval: Time interval - '1m', '5m', '15m', '1h', '1d'
            start_date: Start date (ISO)
            end_date: End date (ISO)
        """
        params = {
            "token_id": token_id,
            "interval": interval,
        }
        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date

        resp = await self._client.get(f"{self.clob_url}/prices-history", params=params)
        resp.raise_for_status()
        return resp.json()

    async def get_spreads(self, token_ids: list[str]) -> list[dict]:
        """Fetch bid-ask spreads for tokens.

        Args:
            token_ids: List of CLOB token IDs
        """
        resp = await self._client.post(
            f"{self.base_url}/spreads",
            json=token_ids,
        )
        resp.raise_for_status()
        return resp.json()

    async def get_tags(self) -> list[dict]:
        """Fetch all available category tags."""
        resp = await self._client.get(f"{self.base_url}/tags")
        resp.raise_for_status()
        return resp.json()

    async def close(self):
        await self._client.aclose()


polymarket_client = PolymarketClient()
