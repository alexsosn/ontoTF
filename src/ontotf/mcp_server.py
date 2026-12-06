"""Optional local stdio MCP transport for the XML catalog."""
from . import agent_api


def build_server():
    try:
        from mcp.server import MCPServer
    except ImportError as exc:
        raise RuntimeError("Install ontoTF with its MCP extra: pip install 'ontotf[mcp]'") from exc

    server = MCPServer(
        "ontotf",
        description="Reviewed corpus-to-ontology mappings for Text-Fabric.",
        instructions=(
            "Use ontotf_list_corpora to discover catalog IDs and reviewed versions. "
            "Use Context-Fabric separately to discover/load the actual corpus and inspect "
            "its source revision, dataset version and native schema. Catalog IDs are not "
            "Context-Fabric resource IDs. Only apply a selector to a compatible observed "
            "dataset. No corpus bytes are authenticated by these tools. "
            "Use ontotf_browse_mappings, ontotf_map_native, ontotf_find_by_target and "
            "ontotf_correspondences to discover evidence-bearing native selectors. "
            "Preserve evidence, source/version, scope and relation; do not treat a shared "
            "category as individual node identity or an entity candidate as proven identity. "
            "Approximate results require opt-in. Empty results do not prove absence. "
            "Query the loaded corpus with Context-Fabric, not with this server."
        ),
    )
    for function in (
        agent_api.list_corpora, agent_api.browse_mappings, agent_api.map_native,
        agent_api.find_by_target, agent_api.correspondences,
    ):
        server.tool(name=f"ontotf_{function.__name__}", structured_output=True)(function)
    return server


def main() -> None:
    build_server().run()


if __name__ == "__main__":
    main()
