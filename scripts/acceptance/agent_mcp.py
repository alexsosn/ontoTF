"""Protocol-level smoke against the actual installed optional MCP executable."""
import asyncio
from pathlib import Path
import sys
import sysconfig

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def call(session, name, arguments):
    result = await session.call_tool(name, arguments=arguments)
    assert not result.is_error, result
    assert isinstance(result.structured_content, dict), result
    return result.structured_content


async def run():
    executable = Path(sysconfig.get_path("scripts")) / (
        "ontotf-mcp.exe" if sys.platform == "win32" else "ontotf-mcp")
    params = StdioServerParameters(command=str(executable), args=[])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = {tool.name for tool in (await session.list_tools()).tools}
            assert tools == {
                "ontotf_list_corpora", "ontotf_browse_mappings",
                "ontotf_map_native", "ontotf_find_by_target",
                "ontotf_correspondences",
            }, tools
            discovery = await call(session, "ontotf_list_corpora", {})
            assert any(row["corpus"] == "bhsa" and "2021" in row["versions"]
                       for row in discovery["corpora"]), discovery
            reverse = await call(session, "ontotf_find_by_target", {
                "target": "http://purl.org/olia/olia.owl#Noun", "corpus": "extrabiblical",
                "corpus_version": "0.2", "limit": 1,
            })
            assert reverse["total"] >= 2 and reverse["next_offset"] == 1, reverse
            arguments = dict(source_corpus="bhsa", source_version="2021",
                             target_corpus="syriac", target_version="0.9",
                             node="word", feature="sp", value="subs")
            cross = await call(session, "ontotf_correspondences", arguments)
            assert cross["total"] == 1, cross
            match = cross["matches"][0]
            assert match["scope"] == "category" and match["relation"] == "exact", match
            assert match["destination"]["value"] == "subs", match
            assert "bb0eaa7" in match["destination"]["evidence"], match
            negative = await call(session, "ontotf_correspondences", {
                **arguments, "source_corpus": "syriac", "source_version": "0.9",
                "target_corpus": "bhsa", "target_version": "2021",
                "feature": "ls", "value": "focp",
            })
            assert negative["total"] == 0, negative
            assert negative["source_mappings"][0]["relation"] == "native-only", negative
            invalid = await session.call_tool("ontotf_correspondences", arguments={
                **arguments, "source_version": "2099",
            })
            assert invalid.is_error, invalid
            print("Installed MCP stdio smoke: discovery, reverse lookup, correspondence, "
                  "native-only disposition and wrong-version rejection passed.")


if __name__ == "__main__":
    async def bounded():
        async with asyncio.timeout(90):
            await run()
    asyncio.run(bounded())
