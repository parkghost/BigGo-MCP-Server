# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `image_search` tool, finds products with an image URL or a local file. Photo metadata is removed before the upload
- `find_similar_products` tool, finds the same or similar products in stores in Taiwan
- `price_history_with_history_id` tool is available again
- Streamable HTTP transport, protected with `BIGGO_MCP_SERVER_ACCESS_TOKEN`
- Price changes of the last 180 days in the price history results
- Tools are marked as read-only, and the server has instructions for clients
- Name, price and `history_id` of every product variant in the price history results
- Time and age of the last recorded price in the price history results, prices older than 30 days are marked as possibly outdated
- Products with variants are marked in the search results, their price is only the lowest one
- Ads, unavailable products and cashback are marked in the search results

### Changed
- Product links in the search results go directly to the store. Products with cashback also have `cashback_url`, the link through BigGo
- Tool descriptions say when to use each tool, so that agents pick them without being asked to
- Price history requires `BIGGO_MCP_SERVER_CLIENT_ID` and `BIGGO_MCP_SERVER_CLIENT_SECRET`
- Install from GitHub instead of PyPI
- SSE only listens on `127.0.0.1` by default. Other addresses need `BIGGO_MCP_SERVER_HOST` and an access token
- Requires `mcp` 1.23 or later

### Removed
- Specification search and the `BIGGO_MCP_SERVER_ES_*` settings, the BigGo API is no longer available
- `IN` region, BigGo closed the site. The server doesn't start when it is set

### Fixed
- Price history returned made-up products and prices, because the old BigGo API does
- Price history with URL didn't work after a BigGo API change
- Fallback between the two Shopee stores
- Search queries with special characters
- Server didn't start with `mcp` 2.x
- Clients could make an SSE server connect to its private network with product URLs

## [0.1.8] - 2025-02-21

### Fixed
- Fixed environment variable loading in Python 3.10
- Improved test environment setup reliability
- Enhanced error handling for missing test credentials
- Added compatibility for all Python versions >= 3.10

## [0.1.6] - 2025-02-21

### Added
- Test environment configuration support via `.env.test`
- `.env.example` template for test credentials
- python-dotenv as test dependency

### Changed
- Enhanced test helper with better environment variable loading
- Improved error messages for missing test credentials
- Updated build documentation with testing setup instructions

## [0.1.5] - 2025-02-20

### Added
- Initial public release
- Product search functionality
- Price history tracking
- Specification search capabilities
- Basic documentation 