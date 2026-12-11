"""HTTP client for the CoinGecko REST API (keyless by default).

Pacing rules (verified, see evidence/endpoint-verification.md):
- Keyless public API allows about 5 calls per minute per shared IP.
  This client never exceeds 4 calls per minute: it sleeps at least
  MIN_INTERVAL_S (default 15 s) between calls.
- On HTTP 429 it honours Retry-After (default 60 s) and retries once.
- Every response is cached for the lifetime of one run, so a repeated
  URL is never fetched twice.
- An optional COINGECKO_API_KEY env var (Analyst plan Pro key, e.g.
  the hackathon key emailed 11 Dec 2026, access ends 31 Dec 2026)
  switches the client to the Pro API at pro-api.coingecko.com and
  sends it as x-cg-pro-api-key. With a key the interval drops to
  1 s (Analyst plan allows 500 calls per minute; the client stays
  well under that). No key is stored anywhere in the repo; the key
  lives only in a local .env file (gitignored).
"""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://api.coingecko.com/api/v3"
PRO_BASE_URL = "https://pro-api.coingecko.com/api/v3"
KEYLESS_MIN_INTERVAL_S = 15.0
KEYED_MIN_INTERVAL_S = 1.0
REQUEST_TIMEOUT_S = 25
RETRY_AFTER_DEFAULT_S = 60


class CoinGeckoError(Exception):
    """Raised when a CoinGecko call fails after retries."""

    def __init__(self, message, status=None, body=None):
        super().__init__(message)
        self.status = status
        self.body = body


class CoinGeckoClient:
    """Minimal keyless CoinGecko client with polite pacing and a run cache."""

    def __init__(self, min_interval_s=None, timeout_s=REQUEST_TIMEOUT_S):
        self.api_key = os.environ.get("COINGECKO_API_KEY", "").strip() or None
        # A key means the Pro API: the hackathon Analyst key is a Pro
        # key (pro-api.coingecko.com, x-cg-pro-api-key). Keyless mode
        # stays on the public API exactly as before.
        self.base_url = PRO_BASE_URL if self.api_key else BASE_URL
        if min_interval_s is None:
            min_interval_s = (
                KEYED_MIN_INTERVAL_S if self.api_key else KEYLESS_MIN_INTERVAL_S
            )
        self.min_interval_s = min_interval_s
        self.timeout_s = timeout_s
        self.cache = {}
        self.calls_made = 0
        self.calls_cached = 0
        self.last_call_at = 0.0
        self.rate_limit_hits = 0

    def _headers(self):
        headers = {
            "Accept": "application/json",
            "User-Agent": "argus/0.1 (hackathon demo%s)"
            % ("; pro key" if self.api_key else ", keyless"),
        }
        if self.api_key:
            headers["x-cg-pro-api-key"] = self.api_key
        return headers

    def _pace(self):
        wait = self.min_interval_s - (time.monotonic() - self.last_call_at)
        if wait > 0:
            time.sleep(wait)

    def get(self, path, params=None):
        """GET a path like /coins/solana. Returns (status, parsed_json_or_None).

        Every HTTP outcome is returned, including 401/403/404/429/5xx,
        so callers can record an endpoint as unavailable with its
        status instead of crashing the memo. Only a transport failure
        (no HTTP response) raises CoinGeckoError.
        """
        url = self.base_url + path
        if params:
            query = "&".join(
                "%s=%s" % (k, urllib.parse.quote(str(v), safe=""))
                for k, v in params.items()
            )
            url += "?" + query
        if url in self.cache:
            self.calls_cached += 1
            return self.cache[url]
        result = self._fetch_with_retry(url)
        self.cache[url] = result
        return result

    def _fetch_with_retry(self, url):
        """Return (status, parsed_json_or_None) for every HTTP outcome.

        Only transport failures (no HTTP response at all) raise
        CoinGeckoError. A 401/403/404/429/5xx is returned so the
        caller can record the endpoint as unavailable with its status
        instead of killing the whole memo. 429 is retried once after
        the Retry-After wait; if it still 429s, (429, body) is returned.
        """
        last_429_body = None
        for attempt in (1, 2):
            self._pace()
            self.last_call_at = time.monotonic()
            self.calls_made += 1
            req = urllib.request.Request(url, headers=self._headers())
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    body = resp.read().decode("utf-8", "replace")
                    return resp.status, json.loads(body) if body else None
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", "replace")
                parsed = None
                try:
                    parsed = json.loads(body) if body else None
                except ValueError:
                    parsed = None
                if exc.code == 429 and attempt == 1:
                    self.rate_limit_hits += 1
                    last_429_body = parsed
                    retry_after = exc.headers.get("Retry-After")
                    try:
                        wait_s = int(retry_after)
                    except (TypeError, ValueError):
                        wait_s = RETRY_AFTER_DEFAULT_S
                    time.sleep(wait_s)
                    continue
                return exc.code, parsed
            except (urllib.error.URLError, TimeoutError) as exc:
                raise CoinGeckoError(
                    "CoinGecko GET %s failed: %s" % (url, exc),
                    status=None,
                    body=None,
                )
        return 429, last_429_body
