"""Solana public RPC client (no key).

Used as an independent second check for mint authority, freeze
authority, supply, and holder concentration, next to the CoinGecko
onchain endpoints. The public endpoint is rate limited per method:
getTokenLargestAccounts returned HTTP 429 and connection errors in
live tests from this VM, so every call retries with a growing gap
and a persistent failure is reported as unavailable, never invented.
"""

import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_RPC_URL = "https://api.mainnet-beta.solana.com"
REQUEST_TIMEOUT_S = 30
MAX_ATTEMPTS = 3
RETRY_GAPS_S = (10, 20)

# Program ids that tell a classic SPL mint apart from a Token-2022 mint.
SPL_TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
TOKEN_2022_PROGRAM = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"


class SolanaRpcError(Exception):
    """Raised when an RPC call fails on every attempt."""

    def __init__(self, message, method=None):
        super().__init__(message)
        self.method = method


class SolanaRpcClient:
    """Tiny JSON-RPC client for getAccountInfo and getTokenLargestAccounts."""

    def __init__(self, rpc_url=None, timeout_s=REQUEST_TIMEOUT_S):
        self.rpc_url = rpc_url or os.environ.get(
            "SOLANA_RPC_URL", DEFAULT_RPC_URL
        )
        self.timeout_s = timeout_s
        self.calls_made = 0
        self.calls_failed = 0

    def _call(self, method, params):
        payload = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode("utf-8")
        last_error = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self.calls_made += 1
            req = urllib.request.Request(
                self.rpc_url,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "argus/0.1",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    data = json.loads(resp.read().decode("utf-8", "replace"))
                if "error" in data:
                    err = data["error"]
                    raise SolanaRpcError(
                        "RPC %s error %s: %s"
                        % (method, err.get("code"), err.get("message")),
                        method=method,
                    )
                return data.get("result")
            except (
                OSError,
                urllib.error.URLError,
                TimeoutError,
                SolanaRpcError,
            ) as exc:
                last_error = exc
                self.calls_failed += 1
                if attempt < MAX_ATTEMPTS:
                    time.sleep(RETRY_GAPS_S[attempt - 1])
        raise SolanaRpcError(
            "RPC %s failed after %d attempts: %s" % (method, MAX_ATTEMPTS, last_error),
            method=method,
        )

    def get_mint_info(self, mint_address):
        """Return parsed mint account info, or raise SolanaRpcError."""
        result = self._call(
            "getAccountInfo",
            [mint_address, {"encoding": "jsonParsed"}],
        )
        if not result or not result.get("value"):
            raise SolanaRpcError(
                "RPC getAccountInfo returned no account for %s" % mint_address,
                method="getAccountInfo",
            )
        value = result["value"]
        parsed = value.get("data", {}).get("parsed", {})
        info = parsed.get("info", {})
        return {
            "owner_program": value.get("owner"),
            "is_token_2022": value.get("owner") == TOKEN_2022_PROGRAM,
            "decimals": info.get("decimals"),
            "supply_raw": info.get("supply"),
            "mint_authority": info.get("mintAuthority"),
            "freeze_authority": info.get("freezeAuthority"),
            "extensions": info.get("extensions"),
        }

    def get_largest_accounts(self, mint_address):
        """Return the largest token accounts list, or raise SolanaRpcError."""
        result = self._call("getTokenLargestAccounts", [mint_address])
        if not result:
            raise SolanaRpcError(
                "RPC getTokenLargestAccounts returned no result for %s"
                % mint_address,
                method="getTokenLargestAccounts",
            )
        return result.get("value", [])
