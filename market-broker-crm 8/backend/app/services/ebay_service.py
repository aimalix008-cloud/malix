import os
import requests
from app.core.config import settings

EBAY_TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
EBAY_BROWSE_SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"


class EbayService:
    def __init__(self):
        self.client_id = settings.ebay_client_id
        self.client_secret = settings.ebay_client_secret
        self.marketplace = settings.ebay_marketplace
        self._token = None

    def get_token(self) -> str:
        if self._token:
            return self._token
        auth = (self.client_id, self.client_secret)
        data = {
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope"
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        r = requests.post(EBAY_TOKEN_URL, data=data, auth=auth, headers=headers, timeout=10)
        r.raise_for_status()
        self._token = r.json()["access_token"]
        return self._token

    def search_items(self, query: str, limit: int = 20, condition_ids: list = None,
                     min_price: float = None, max_price: float = None) -> dict:
        """Search eBay listings by keyword with optional filters."""
        token = self.get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "X-EBAY-C-MARKETPLACE-ID": self.marketplace
        }
        params = {"q": query, "limit": limit}

        filters = []
        if condition_ids:
            filters.append(f"conditionIds:{{{','.join(condition_ids)}}}")
        if min_price is not None:
            filters.append(f"price:[{min_price}]")
        if max_price is not None:
            filters.append(f"price:[..{max_price}]")
        if filters:
            params["filter"] = ",".join(filters)

        r = requests.get(EBAY_BROWSE_SEARCH_URL, headers=headers, params=params, timeout=15)
        r.raise_for_status()
        return r.json()

    def detect_price_surge(self, query: str, baseline_price: float, threshold: float = 2.0) -> list:
        """Find listings where current price is above threshold * baseline."""
        results = self.search_items(query, limit=50)
        surges = []
        for item in results.get("itemSummaries", []):
            price_str = item.get("price", {}).get("value", "0")
            try:
                current_price = float(price_str)
                if current_price >= baseline_price * threshold:
                    surges.append({
                        "title": item.get("title"),
                        "price": current_price,
                        "baseline": baseline_price,
                        "multiplier": round(current_price / baseline_price, 2),
                        "url": item.get("itemWebUrl"),
                        "condition": item.get("condition")
                    })
            except (ValueError, TypeError):
                continue
        return surges


ebay_service = EbayService()
