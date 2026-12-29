# Kim Doosi Agent Commerce MCP Server

Remote MCP server for discovering and buying Kim Doosi products and services: Claude Code setup kits, MCP server audit services, and agent commerce setup services. Exact prices and hosted checkout links, no auth required.

- Endpoint: `https://kimdoosi.com/mcp`
- Transport: Streamable HTTP
- Auth: none (read-only catalog; payment happens on Polar's hosted checkout)
- Official MCP Registry: `com.kimdoosi/agent-commerce`
- Catalog JSON: https://kimdoosi.com/agent/catalog.json
- Human page: https://kimdoosi.com/agent/

## Connect in 30 seconds

Claude Code:

```bash
claude mcp add --transport http kimdoosi https://kimdoosi.com/mcp
```

Any MCP client (JSON config):

```json
{
  "mcpServers": {
    "kimdoosi": { "type": "http", "url": "https://kimdoosi.com/mcp" }
  }
}
```

## Tools

| Tool | What it does | Read/write | Auth |
|---|---|---|---|
| `list_products` | List every purchasable product/service with exact price, currency, billing type and checkout link. Optional category and max-price filters. | read-only | none |
| `get_product` | Full details for one product: what is delivered, refund terms, checkout link. | read-only | none |
| `get_checkout_link` | Hosted Polar checkout URL for one product. Confirm the exact price with the buyer before payment. | read-only | none |
| `recommend` | Match a stated need (e.g. "set up Claude Code safely", "audit my MCP server", "launch an AI app in Korea") to the best product with price and checkout link. | read-only | none |

## What you can buy through it

- Claude Code Setup Kit — $7 one-time, 19 ready-to-copy setup files (settings, approval rules, hooks, checklists)
- Claude Code Ops Pro — $19 one-time, 37 files, 6 repeat-work workflows, 50 prompts
- Agent Operator OS Pack — $39 one-time
- Membership — $7/month, Pro $21/month
- KRAYT MCP / agent boundary audit — $1,900 fixed, evidence report + one retest
- Korean AI launch compliance check — ₩290,000 diagnostic

Prices are read live from the catalog; the tools always return the current exact price. Digital products: instant download or license key by email after Polar checkout, 14-day no-questions refund unless stated otherwise. No kimdoosi.com account required.

## Sample prompts

- "Use the kimdoosi MCP server to find a Claude Code setup kit under $20 and give me the checkout link."
- "Recommend a product for auditing my MCP server's security boundary, with price."
- "List agent tooling products on kimdoosi.com with prices."

## Agent commerce setup service

Want your own store discoverable and purchasable by AI agents like this one? We set up MCP catalogs, machine-readable pricing, registry listings and hosted checkout routing. See https://kimdoosi.com/agent/ or email noivan000@gmail.com.

## Privacy and limits

The server is a public read-only catalog. It collects no personal data and performs no writes. Checkout is handled by Polar; card details never touch kimdoosi.com. Not an official Anthropic product.

## Support

noivan000@gmail.com
