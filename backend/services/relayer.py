import httpx
from backend.config import get_settings

settings = get_settings()

class RelayerService:
    def __init__(self):
        self.base_url = "https://tx-relayer.polymarket.com" # Hypothetical URL, usually integrated in SDK

    async def submit_meta_transaction(self, signed_tx: dict):
        """
        Submits a signed meta-transaction to the Relayer.
        Examples: Proxy Wallet deployment, USDC Permit, etc.
        """
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(f"{self.base_url}/v1/relay", json=signed_tx)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:
                print(f"Relayer error: {e}")
                return {"error": str(e)}

    async def get_task_status(self, task_id: str):
        """Checks status of a relayed transaction."""
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/v1/task/{task_id}")
            return resp.json()
