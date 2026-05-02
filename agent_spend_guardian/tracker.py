"""Python SDK for logging agent costs programmatically"""
import httpx
from typing import Optional, List, Dict
from datetime import datetime


class SpendTracker:
    """Client for logging agent costs to Spend Guardian API"""
    
    def __init__(self, api_key: str, base_url: str = "http://localhost:8000"):
        self.api_key = api_key
        self.base_url = base_url
        self.client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"}
        )
    
    def log_call(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float,
        tags: Optional[List[str]] = None
    ) -> Dict:
        """Log a single API call"""
        response = self.client.post(
            "/costs/",
            json={
                "provider": provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost_usd": cost_usd,
                "tags": tags or []
            }
        )
        response.raise_for_status()
        return response.json()
    
    def get_daily_spend(self, days: int = 1) -> float:
        """Get total spend for last N days"""
        response = self.client.get(f"/costs/summary?days={days}")
        response.raise_for_status()
        return response.json()["total_cost"]
    
    def send_alert(self, message: str):
        """Send budget alert (requires webhook configured)"""
        # In production, this would trigger webhook
        print(f"Alert: {message}")
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.client.close()


# Example usage:
if __name__ == "__main__":
    tracker = SpendTracker(api_key="your-token-here")
    
    # Log a GPT-4 call
    tracker.log_call(
        provider="openai",
        model="gpt-4",
        input_tokens=150,
        output_tokens=300,
        cost_usd=0.012,
        tags=["n8n-workflow", "customer-support"]
    )
    
    # Check daily spend
    daily = tracker.get_daily_spend()
    print(f"Today's spend: ${daily:.2f}")
