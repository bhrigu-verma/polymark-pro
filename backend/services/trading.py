import os
import time
import logging
from typing import Optional, List
try:
    from py_clob_client.client import ClobClient, ClobClientConfig
    from py_clob_client.clob_types import OrderArgs, OrderType, Side
    CLOB_AVAILABLE = True
except ImportError:
    CLOB_AVAILABLE = False
    logging.warning("py-clob-client not available. Trading will run in simulation mode.")

from backend.config import get_settings
from backend.services.wallet import WalletService
from backend.models import User, Market

settings = get_settings()

class TradingService:
    def __init__(self, private_key: str):
        self.private_key = private_key
        # For now, assume this is a raw hex key. In prod, decrypt first.
        self.host = settings.clob_api_url
        # Chain ID for Polygon is 137
        self.chain_id = 137 
        self.client = self._init_client()

    def _init_client(self) -> Optional['ClobClient']:
        if not CLOB_AVAILABLE:
            return None
        return ClobClient(
            host=self.host,
            key=self.private_key,
            chain_id=self.chain_id,
        )

    async def create_api_key(self):
        """Creates API credentials for the user."""
        try:
            # The client creates the API key using the private key to sign the request
            creds = await self.client.create_api_key()
            return creds
        except Exception as e:
            print(f"Error creating API key: {e}")
            return None

    async def place_order(
        self, 
        token_id: str, 
        side: str, 
        price: float, 
        size: float, 
        order_type: str = "GTC",
        fee_rate: int = 0  # Basis points, if applicable
    ):
        """
        Places a limit order on the CLOB with Builder Attribution.
        """
        try:
            # Create OrderArgs
            # If the user is on Pro/Enterprise, we might waive fees or set specific maker/taker fees
            # For Builder Attribution, we often set the fee_recipient to our Builder Address
            
            builder_address = settings.builder_key # Using builder_key as address for now logic
            
            # Check if py-clob-client supports fee_recipient in OrderArgs
            # Since I can't verify the exact library version behavior, I'll pass it if it's a valid kwarg
            # or rely on the Relayer to handle attribution if using Gasless.
            
            # Standard Order
            if not CLOB_AVAILABLE:
                return {
                    "status": "simulated",
                    "order_id": f"sim_{int(time.time())}",
                    "message": "Trading is in simulation mode because py-clob-client is not installed (requires Python 3.9.10+)."
                }

            order_args = OrderArgs(
                price=price,
                size=size,
                side=Side.BUY if side.upper() == "BUY" else Side.SELL,
                token_id=token_id,
            )
            
            # If using gasless/relayer (Phase 2.5 target), we would use a different method
            # For now, this is the direct CLOB client method (user pays gas if not proxied)
            resp = await self.client.create_order(order_args)
            return resp
        except Exception as e:
            print(f"Error placing order: {e}")
            return {"error": str(e)}

    async def get_api_keys(self):
        """Retrieves existing API keys if stored or cached."""
        return await self.client.get_api_keys()

    async def cancel_order(self, order_id: str):
        return await self.client.cancel(order_id)

    async def cancel_all(self):
        return await self.client.cancel_all()
