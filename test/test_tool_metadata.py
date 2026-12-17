import pytest

from biggo_mcp_server.lib.server_setup import create_server
from biggo_mcp_server.types.setting import REGION_NAMES, BigGoMCPSetting, Regions


@pytest.mark.asyncio
@pytest.mark.parametrize("region", list(Regions))
async def test_product_search_tells_agents_the_configured_region(region: Regions):
    server = await create_server(BigGoMCPSetting(region=region))

    tools = {tool.name: tool for tool in await server.list_tools()}

    description = tools["product_search"].description or ""
    assert [name for name in REGION_NAMES.values() if name in description] == [
        REGION_NAMES[region]
    ]


@pytest.mark.asyncio
async def test_clients_can_tell_that_no_tool_changes_data():
    server = await create_server(BigGoMCPSetting())

    for tool in await server.list_tools():
        assert tool.annotations and tool.annotations.readOnlyHint, tool.name
