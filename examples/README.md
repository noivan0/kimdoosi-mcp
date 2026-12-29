# Kim Doosi Agent APIs — framework examples

Pay-per-call APIs whose customer is the agent itself. No account, no API key:
discover via the catalog, try the free sample, then pay exact USDC on Base
via [x402](https://docs.x402.org). Failed / no-result calls are never charged,
and a full response is free on Base Sepolia testnet (`eip155:84532`).

- Catalog: https://kimdoosi.com/agent/apis.json
- MCP server: https://kimdoosi.com/mcp (`com.kimdoosi/agent-commerce` in the
  official MCP Registry)
- Free sample for every endpoint: `GET https://kimdoosi.com/api/agent/<name>?sample=1`

| Endpoint | Price/call | Input | What it does |
|---|---|---|---|
| `read` | $0.002 | `?url=` | Korean web page → clean markdown (EUC-KR, Naver markup) |
| `korea-search` | $0.003 / $0.005 with `read=1` | `?q=&read=` | Naver blog/news/web search, optional top-document markdown |
| `trust` | $0.01 | `?url=` | Verify an x402 endpoint before paying (pay/caution/avoid) |
| `recommend` | $0.01 | `?need=&max_price=&category=&sort=` | x402 endpoints ranked by real payer activity, live-verified |
| `kr-risk` | $0.02 | `?symbol=BTC` | Upbit/Bithumb risk verdict (warnings, kimchi premium, liquidity) |
| `kimchi-regime` | $0.01 | `?symbol=BTC` | Kimchi premium percentile vs accumulated history |
| `counterparty` | $0.02 | `?domain=` | Domain counterparty verdict (RDAP, DNS, Korea layer) |
| `delivery-verdict` | $0.02 | `?tx=&endpoint=` | Undelivered-payment verdict + refund-evidence receipt |
| `kr-events` | $0.01 | `?symbol=&days=` | Upbit+Bithumb listing/delisting/warning events |

All endpoints: `GET https://kimdoosi.com/api/agent/<name>`, x402 exact scheme,
USDC on Base mainnet (`eip155:8453`).

## Examples

Each file is standalone (stdlib client + framework tools) and sample-first:
tools call `?sample=1` for free unless you opt into payment.

| File | Framework | Install |
|---|---|---|
| `langchain_tool.py` | LangChain / LangGraph `StructuredTool` | `pip install langchain-core pydantic` |
| `crewai_tool.py` | CrewAI `BaseTool` | `pip install crewai pydantic` |
| `openai_agents_tool.py` | OpenAI Agents SDK `function_tool` | `pip install openai-agents` |

```bash
python3 langchain_tool.py   # free sample of all 9 endpoints, no wallet needed
```

```python
from langchain_tool import get_tools
tools = get_tools()  # 9 tools, sample=True by default
```

## Enabling paid calls

Set a Base wallet key funded with USDC and install `eth-account`:

```bash
pip install eth-account
export KIMDOOSI_X402_PRIVATE_KEY=0x...   # your payer wallet, keep it secret
```

Then call tools with `sample=False` (or `call_api(name, params, sample=False)`).
The client reads the HTTP 402 challenge, refuses to sign above the catalog
price cap for that endpoint, signs an EIP-3009 `TransferWithAuthorization`,
and retries once with the `PAYMENT-SIGNATURE` header. Keep the float small —
these APIs cost $0.002–$0.02 per call.

## Notes

- Prices above are the catalog caps enforced client-side before signing;
  the 402 challenge is the source of truth at call time.
- `kr-risk`, `kimchi-regime`, and `kr-events` return factual market state,
  not investment advice.
