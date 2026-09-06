"""HTTP access to loggator.com - authentication and raw page fetching."""

import requests

from ..config import settings

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

BASE_URL = f"https://loggator.com/users/{settings.loggator_username}/private_events"


def fetch_html(url):
    """Fetch a page's HTML, authenticated with the configured Loggator credentials"""
    response = requests.get(
        url,
        auth=(settings.loggator_username, settings.loggator_password),
        headers=HEADERS,
    )
    response.raise_for_status()
    return response.text
