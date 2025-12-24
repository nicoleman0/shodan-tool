import os
from typing import Iterable, List, Dict, Optional

from dotenv import load_dotenv, find_dotenv
import shodan


class ShodanClient:
    """Thin wrapper around the Shodan Python client with simple pagination."""

    def __init__(self, api_key: Optional[str] = None):
        # Load .env if present
        env_path = find_dotenv()
        if env_path:
            load_dotenv(env_path)
        self.api_key = api_key or os.getenv("SHODAN_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Missing SHODAN_API_KEY. Run 'python -m shodan_tool.cli init' or set env var."
            )
        self.client = shodan.Shodan(self.api_key)

    def search(self, query: str, limit: int = 50) -> List[Dict]:
        """
        Perform a Shodan search with pagination until 'limit' results are collected.
        Returns a list of match dicts.
        """
        if limit <= 0:
            return []
        results: List[Dict] = []
        page = 1
        try:
            while len(results) < limit:
                data = self.client.search(query, page=page)
                matches = data.get("matches", [])
                if not matches:
                    break
                for m in matches:
                    results.append(m)
                    if len(results) >= limit:
                        break
                page += 1
        except shodan.APIError as e:
            raise RuntimeError(f"Shodan API error: {e}")
        return results

    def validate_key(self) -> bool:
        """Check if the API key works by calling /account/profile."""
        try:
            _ = self.client.info()
            return True
        except shodan.APIError:
            return False

    def info(self) -> Dict:
        """Return API info such as query credits and plan limits."""
        try:
            return self.client.info()
        except shodan.APIError as e:
            raise RuntimeError(f"Failed to retrieve API info: {e}")
