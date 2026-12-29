
"""Kim Doosi Agent APIs — LangChain tools (sample-first, x402 pay-per-call).

Catalog: https://kimdoosi.com/agent/apis.json
Every endpoint is GET https://kimdoosi.com/api/agent/<name> and supports a
FREE sample: append ?sample=1 (schema + example, no payment, no account,
no API key). Paid calls settle exact USDC on Base (eip155:8453) via x402;
a full response is also free on Base Sepolia testnet (eip155:84532).
Failed / no-result calls are never charged.

Endpoints (price per call):
  read             $0.002  ?url=<page URL>            Korean page -> markdown
  korea-search     $0.003  ?q=<query>                 Naver blog/news/web search
                   $0.005  ?q=<query>&read=1          + top document markdown
  trust            $0.01   ?url=<x402 endpoint>       pay/caution/avoid verdict
  recommend        $0.01   ?need=<words>              ranked x402 endpoints
  kr-risk          $0.02   ?symbol=BTC                Upbit/Bithumb risk verdict
  kimchi-regime    $0.01   ?symbol=BTC                kimchi premium regime
  counterparty     $0.02   ?domain=example.com        domain counterparty verdict
  delivery-verdict $0.02   ?tx=<tx>&endpoint=<url>    undelivered-payment verdict
  kr-events        $0.01   ?symbol=&days=             Upbit/Bithumb listing events

Sample-first by default: tools call ?sample=1 unless a payer key is set.
To enable paid calls, set env KIMDOOSI_X402_PRIVATE_KEY to a Base wallet
key funded with USDC (and `pip install eth-account`). The amount is checked
against the catalog price cap before signing; nothing is signed above it.
"""
from __future__ import annotations

import base64
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://kimdoosi.com/api/agent"
CATALOG_URL = "https://kimdoosi.com/agent/apis.json"

# name -> (max price USD per call, description)
ENDPOINTS = {
    "read": (0.002, "Read a (Korean) web page as clean markdown. Handles EUC-KR and Naver markup."),
    "korea-search": (0.005, "Search Korean web via Naver (blog/news/web); read=1 adds top document markdown. $0.003 search-only."),
    "trust": (0.01, "Verify an x402 endpoint before paying: pay/caution/avoid verdict with reasons."),
    "recommend": (0.01, "Recommend x402 APIs for a need, ranked by real payer activity, live-verified."),
    "kr-risk": (0.02, "Korea exchange risk verdict for a token symbol (Upbit warnings, kimchi premium, liquidity)."),
    "kimchi-regime": (0.01, "Kimchi premium (Upbit vs global) with percentile vs accumulated history."),
    "counterparty": (0.02, "Domain counterparty verdict before paying/contracting (RDAP, DNS, Korea layer)."),
    "delivery-verdict": (0.02, "Verify a USDC settlement tx vs endpoint terms; refund-evidence receipt if undelivered."),
    "kr-events": (0.01, "Upbit+Bithumb listing/delisting/warning events from official Korean notices."),
}


def _get(url: str, headers: dict | None = None) -> tuple[int, str]:
    # Retry transient connection drops; never retry a 402 (payment challenge).
    last = ""
    for attempt in range(3):
        req = urllib.request.Request(
            url, headers={"Accept": "application/json",
                          "User-Agent": "kimdoosi-agent-tools-example/1.0", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception as e:  # URLError, IncompleteRead, RemoteDisconnected, ...
            last = str(e)
            time.sleep(1 + attempt)
    return 0, json.dumps({"ok": False, "error": last})


def call_api(name: str, params: dict | None = None, *, sample: bool | None = None) -> dict:
    """Call one Kim Doosi agent API.

    sample=None (default): free sample unless KIMDOOSI_X402_PRIVATE_KEY is set.
    sample=True: always the free ?sample=1 response. sample=False: paid call
    (requires the payer key; raises if missing or price exceeds catalog cap).
    """
    if name not in ENDPOINTS:
        raise ValueError(f"unknown endpoint {name!r}; see {CATALOG_URL}")
    params = {k: v for k, v in (params or {}).items() if v is not None and v != ""}
    key = os.environ.get("KIMDOOSI_X402_PRIVATE_KEY", "")
    if sample is None:
        sample = not key
    if sample:
        params["sample"] = "1"
    url = f"{BASE}/{name}?" + urllib.parse.urlencode(params)
    status, body = _get(url)
    if status != 402:
        return {"status": status, **_loads(body)}
    if sample:
        return {"status": status, **_loads(body)}
    if not key:
        raise RuntimeError("402 received but KIMDOOSI_X402_PRIVATE_KEY is not set; "
                           f"try the free sample first: {BASE}/{name}?sample=1")
    return _pay_and_retry(url, body, key, ENDPOINTS[name][0])


def _loads(body: str) -> dict:
    try:
        data = json.loads(body)
        return data if isinstance(data, dict) else {"data": data}
    except json.JSONDecodeError:
        return {"raw": body[:4000]}


def _pay_and_retry(url: str, challenge_body: str, private_key: str, max_price_usd: float) -> dict:
    """x402 exact scheme: sign EIP-3009 TransferWithAuthorization, retry once."""
    try:
        from eth_account import Account
        from eth_account.messages import encode_typed_data
    except ImportError as e:
        raise RuntimeError("paid calls need eth-account: pip install eth-account") from e
    challenge = json.loads(challenge_body)
    req = next(a for a in challenge["accepts"] if a["network"] == "eip155:8453")  # Base mainnet
    amount = int(req["amount"])  # atomic USDC (6 decimals)
    if amount > round(max_price_usd * 1_000_000):
        raise RuntimeError(f"price {amount} atomic USDC exceeds cap ${max_price_usd}; not signing")
    acct = Account.from_key(private_key)
    now = int(time.time())
    auth = {"from": acct.address, "to": req["payTo"], "value": str(amount),
            "validAfter": str(now - 60), "validBefore": str(now + 600),
            "nonce": "0x" + secrets.token_hex(32)}
    typed = {"types": {
                 "EIP712Domain": [{"name": "name", "type": "string"}, {"name": "version", "type": "string"},
                                  {"name": "chainId", "type": "uint256"}, {"name": "verifyingContract", "type": "address"}],
                 "TransferWithAuthorization": [{"name": "from", "type": "address"}, {"name": "to", "type": "address"},
                                               {"name": "value", "type": "uint256"}, {"name": "validAfter", "type": "uint256"},
                                               {"name": "validBefore", "type": "uint256"}, {"name": "nonce", "type": "bytes32"}]},
             "primaryType": "TransferWithAuthorization",
             "domain": {"name": req["extra"]["name"], "version": req["extra"]["version"],
                        "chainId": 8453, "verifyingContract": req["asset"]},
             "message": {**auth, "value": amount, "validAfter": int(auth["validAfter"]),
                         "validBefore": int(auth["validBefore"])}}
    sig = acct.sign_message(encode_typed_data(full_message=typed))
    payload = {"x402Version": 2, "resource": challenge.get("resource"), "accepted": req,
               "payload": {"signature": "0x" + sig.signature.hex().removeprefix("0x"), "authorization": auth},
               "extensions": challenge.get("extensions", {})}
    header = base64.b64encode(json.dumps(payload).encode()).decode()
    status, body = _get(url, {"PAYMENT-SIGNATURE": header})
    return {"status": status, **_loads(body)}


# --- LangChain tools -------------------------------------------------------
# pip install langchain-core pydantic
try:
    from langchain_core.tools import StructuredTool
    from pydantic import BaseModel, Field
except ImportError:  # framework not installed: core client above still works
    StructuredTool = None  # type: ignore[assignment]


def _make_tools():
    if StructuredTool is None:
        raise ImportError("pip install langchain-core pydantic")

    class ReadArgs(BaseModel):
        url: str = Field(description="http(s) page URL to read as markdown")
        sample: bool = Field(default=True, description="True = free ?sample=1 response")

    class SearchArgs(BaseModel):
        q: str = Field(description="Korean search query")
        read: int = Field(default=0, description="1 adds top document markdown ($0.005 vs $0.003)")
        sample: bool = Field(default=True)

    class UrlArgs(BaseModel):
        url: str = Field(description="x402 endpoint URL to verify before paying")
        sample: bool = Field(default=True)

    class RecommendArgs(BaseModel):
        need: str = Field(description="plain words, e.g. 'korean web search'")
        max_price: float | None = Field(default=None, description="max USD per call")
        sample: bool = Field(default=True)

    class SymbolArgs(BaseModel):
        symbol: str = Field(description="token symbol, e.g. BTC")
        sample: bool = Field(default=True)

    class DomainArgs(BaseModel):
        domain: str = Field(description="domain, e.g. example.com")
        sample: bool = Field(default=True)

    class DeliveryArgs(BaseModel):
        tx: str = Field(description="Base USDC settlement tx hash")
        endpoint: str = Field(default="", description="paid endpoint URL to re-probe")
        sample: bool = Field(default=True)

    class EventsArgs(BaseModel):
        symbol: str = Field(default="", description="optional token symbol filter")
        days: int = Field(default=14, description="lookback days, max 60")
        sample: bool = Field(default=True)

    def tool(name, args_schema, fn):
        price, desc = ENDPOINTS[name]
        return StructuredTool.from_function(
            func=fn, name="kimdoosi_" + name.replace("-", "_"),
            description=f"{desc} GET {BASE}/{name}, ${price}/call via x402 USDC on Base; "
                        f"free sample: {BASE}/{name}?sample=1",
            args_schema=args_schema)

    return [
        tool("read", ReadArgs, lambda url, sample=True: call_api("read", {"url": url}, sample=sample)),
        tool("korea-search", SearchArgs, lambda q, read=0, sample=True: call_api("korea-search", {"q": q, "read": read}, sample=sample)),
        tool("trust", UrlArgs, lambda url, sample=True: call_api("trust", {"url": url}, sample=sample)),
        tool("recommend", RecommendArgs, lambda need, max_price=None, sample=True: call_api("recommend", {"need": need, "max_price": max_price}, sample=sample)),
        tool("kr-risk", SymbolArgs, lambda symbol, sample=True: call_api("kr-risk", {"symbol": symbol}, sample=sample)),
        tool("kimchi-regime", SymbolArgs, lambda symbol, sample=True: call_api("kimchi-regime", {"symbol": symbol}, sample=sample)),
        tool("counterparty", DomainArgs, lambda domain, sample=True: call_api("counterparty", {"domain": domain}, sample=sample)),
        tool("delivery-verdict", DeliveryArgs, lambda tx, endpoint="", sample=True: call_api("delivery-verdict", {"tx": tx, "endpoint": endpoint}, sample=sample)),
        tool("kr-events", EventsArgs, lambda symbol="", days=14, sample=True: call_api("kr-events", {"symbol": symbol, "days": days}, sample=sample)),
    ]


def get_tools():
    """All 9 Kim Doosi tools for LangChain / LangGraph agents (sample-first)."""
    return _make_tools()


if __name__ == "__main__":
    # Works with no framework and no wallet: free sample of every endpoint.
    for name in ENDPOINTS:
        result = call_api(name, sample=True)
        print(name, result.get("status"), "charged:", result.get("charged"))
    if StructuredTool is not None:
        tools = get_tools()
        print("langchain tools:", [t.name for t in tools])
        print(tools[0].invoke({"url": "https://example.com", "sample": True}).get("status"))
