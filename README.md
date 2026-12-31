# BigGo MCP Server
![PyPI - Python Version](https://img.shields.io/pypi/pyversions/BigGo-MCP-Server?style=for-the-badge)
[![PyPI - Version](https://img.shields.io/pypi/v/BigGo-MCP-Server?style=for-the-badge)](https://pypi.org/project/BigGo-MCP-Server/)
![PyPI - License](https://img.shields.io/pypi/l/BigGo-MCP-Server?style=for-the-badge)

## Introduction
BigGo MCP Server utilizes APIs from BigGo, a professional price comparison website.
## Features
> Supports `stdio`, `Streamable HTTP` and `SSE` transports

- **Product Discovery**: Search for products across multiple e-commerce platforms (Amazon, Aliexpress, Ebay, Taobao, Shopee ... etc.)
- **Image Search**: Find products with a photo
- **Price Comparison**: Find the same product in other stores
- **Price History Tracking**: Track product price history by supplying product url or related terms.
- **Remote Access**: Serve agents that can't keep the BigGo credentials, such as Muse


## Installation
### Prerequisites
1. Python >= 3.10
2. [uvx package manager ( Included with uv )](https://docs.astral.sh/uv/getting-started/installation/)
3. BigGo Certification (`client_id` and `client_secret`) for price history.

#### How to obtain BigGo certification?
  - [Register](https://account.biggo.com/?url=https%3A%2F%2Fbiggo.com%2F&lang=en&source=web&type=biggo3&method=register) a BigGo account if you don't have one.
  - Go to [BigGo Certification Page](https://account.biggo.com/setting/token)
  - Click "Generate certification" button
  - ![Generate Certification](./docs/Pics/generate-certification.png)
  - Copy the `client_id` and `client_secret`
  - Use them in the MCP Server configuration (`BIGGO_MCP_SERVER_CLIENT_ID` and `BIGGO_MCP_SERVER_CLIENT_SECRET`)

### Installation Config
```json
{
  "mcpServers": {
    "biggo-mcp-server": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/parkghost/BigGo-MCP-Server",
        "BigGo-MCP-Server"
      ],
      "env": {
        "BIGGO_MCP_SERVER_CLIENT_ID": "CLIENT_ID",
        "BIGGO_MCP_SERVER_CLIENT_SECRET": "CLIENT_SECRET",
        "BIGGO_MCP_SERVER_REGION": "REGION"
      }
    }
  }
}
```
> `uvx` downloads and installs the server from GitHub, `git` is required.

> To stay on a specific version, add a commit to the URL: `git+https://github.com/parkghost/BigGo-MCP-Server@COMMIT`

> To update to the latest version, run `uv cache clean biggo-mcp-server` and restart the MCP client.

> The credentials are only needed for price history, leave them out if you don't use it.

## Environment Variables
| Variable                         | Description               | Default | Choices                                    |
| -------------------------------- | ------------------------- | ------- | ------------------------------------------ |
| `BIGGO_MCP_SERVER_CLIENT_ID`     | Client ID                 | None    | Required for price history                 |
| `BIGGO_MCP_SERVER_CLIENT_SECRET` | Client Secret             | None    | Required for price history                 |
| `BIGGO_MCP_SERVER_REGION`        | Region for product search | TW      | US, TW, JP, HK, SG, MY, PH, TH, VN, ID     |
| `BIGGO_MCP_SERVER_SSE_PORT`      | Port for SSE server       | 9876    | Any available port number                  |
| `BIGGO_MCP_SERVER_HTTP_PORT`     | Port for HTTP server      | 9877    | Any available port number                  |
| `BIGGO_MCP_SERVER_HOST`          | Address for SSE and HTTP  | 127.0.0.1 | Any address of this machine              |
| `BIGGO_MCP_SERVER_ACCESS_TOKEN`  | Bearer token clients need | None    | At least 32 characters                     |
| `BIGGO_MCP_SERVER_SERVER_TYPE`   | Server transport type     | stdio   | stdio, http, sse                           |

> Default SSE URL: http://localhost:9876/sse

## Remote Server
Run the server on your own machine when an agent can't keep the BigGo credentials. The agent only gets an access token, the BigGo credentials stay on your machine.

1. Generate an access token: `openssl rand -hex 32`
2. Set the environment variables, then start the server:
```bash
BIGGO_MCP_SERVER_SERVER_TYPE=http
BIGGO_MCP_SERVER_ACCESS_TOKEN=ACCESS_TOKEN
BIGGO_MCP_SERVER_CLIENT_ID=CLIENT_ID
BIGGO_MCP_SERVER_CLIENT_SECRET=CLIENT_SECRET
```
```bash
uvx --from git+https://github.com/parkghost/BigGo-MCP-Server BigGo-MCP-Server
```
3. Forward a public HTTPS address to `http://127.0.0.1:9877` with a reverse proxy or a tunnel
4. Connect the agent to `https://YOUR_DOMAIN/mcp` with Streamable HTTP and the header `Authorization: Bearer ACCESS_TOKEN`

> Never expose the port without HTTPS, the access token would be sent in plain text. Anyone with the token can use the tools with your BigGo credentials.

### Using with Muse
[Muse](https://muse.ai) can run this server in its own VM, but only the tools that need no credentials work there.

| Tools | In the Muse VM | Remote server |
|---|---|---|
| `product_search`, `image_search`, `find_similar_products` | Yes | Yes, `image_search` takes image URLs only |
| `price_history_with_history_id`, `price_history_with_url` | No | Yes |

**Why price history doesn't work in the VM**
- Muse [keeps real credentials away from the code in its VM](https://muse.ai/blog/security-and-safety-for-ai-agents-our-approach-with-muse). Programs only get a placeholder, which is replaced when a request leaves the VM.
- BigGo needs the client ID and secret encoded together to get a one-hour token. The server would encode the placeholders, so they most likely can't be recognized and replaced.
- When we tried it, Muse also declined to hand the credentials to a local MCP server.

**Solution**

Run the server on your own machine, so the BigGo credentials never reach Muse. Put a [Cloudflare MCP server portal](https://developers.cloudflare.com/cloudflare-one/access-controls/ai-controls/mcp-portals/) in front of it: Muse signs in with OAuth, and the server needs no public address.

```
Muse --OAuth--> Cloudflare portal --Tunnel + access token--> BigGo MCP Server --client ID / secret--> BigGo API
```

1. Start the server as described in [Remote Server](#remote-server), with `BIGGO_MCP_SERVER_HOST` set to a private address of the machine, e.g. `10.0.0.5`. No public address is needed, skip steps 3 and 4
2. Run a Cloudflare Tunnel on the same machine and add a CIDR route for the address, e.g. `10.0.0.5/32`
3. In Cloudflare Zero Trust, turn on the Gateway proxy for TCP
4. Add an MCP server under `Access controls > MCP Portals`:
   - URL: `http://10.0.0.5:9877/mcp`
   - Route traffic through Cloudflare Gateway: on
   - Custom header: `Authorization: Bearer ACCESS_TOKEN`
   - Access policy: only the people who may use it
5. Create a portal with this server and an access policy. Turn on Managed OAuth and allow the redirect URI `https://agent.meta.ai/api/hatch/oauth/callback`
6. Ask Muse to connect to `https://YOUR_PORTAL_DOMAIN/mcp` with Streamable HTTP, then sign in with the link it shows

> Everyone who signs in to the portal uses the same BigGo credentials. The portal stops tool calls after 60 seconds.

If you don't need price history, run the server in Muse without credentials.

## Available Tools
- `product_search`: Search products across stores in the configured region
- `image_search`: Find products that look like the one in an image (URL or local file). Only covers stores in Taiwan
- `find_similar_products`: Find the same or similar products in other stores, using its URL or `history_id`. Only covers stores in Taiwan, with prices in TWD
- `price_history_with_history_id`: Price history of a product, using the `history_id` from `product_search` results. Use `all_variants_history_id` to get the price of every variant (size, capacity, color)
- `price_history_with_url`: Price history of a product, using its URL. Not every store URL can be recognized, use `price_history_with_history_id` in that case

Both price history tools require `BIGGO_MCP_SERVER_CLIENT_ID` and `BIGGO_MCP_SERVER_CLIENT_SECRET`, and include every price change of the last 180 days, and a price chart when one is available.

`product_search` marks ads (`is_ad`) and products that can no longer be bought (`is_offline`, `is_notfound`, `is_expired`). Stores with cashback have `is_cashback`, and `rate_desc` with a rough range of the rate.

> `image_search` uploads the image to BigGo. Metadata like the GPS location is removed first, but don't use it with images that show personal information. Local files are only supported with `stdio`, use an image URL with a remote server.

## FAQ
### How to trigger tool usage?
For **Product Discovery** related:
```
Look for Nike running shoes
```
```
Find this product: /path/to/photo.jpg
```
For **Price Comparison** related:
```
Where can I buy this cheaper? https://some-product-url
```
For **Price History Tracking** related:
```
Show me the price history of this product: https://some-product-url
```
```
Search for HWM-10NXA10 and show me the price history of the cheapest one
```

## Build
See [build.md](docs/build.md) for more details.

## License
This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
