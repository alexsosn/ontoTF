# ontoTF agent interface

The optional read-only local stdio MCP server exposes the installed XML catalog. It works alongside, independently of, Context-Fabric MCP. It does not acquire or load corpora, share in-process handles with another server, execute corpus queries or create mapping rows.

Install the prerelease with the MCP extra:

```sh
python -m pip install 'ontotf[mcp]==0.2.0rc1'
ontotf-mcp
```

For development, install from the repository with `python -m pip install '.[mcp]'`.

Configure the client to launch the installed `ontotf-mcp` executable over stdio (use its absolute path if the client's PATH differs). An example generic MCP configuration:

```json
{"mcpServers":{"ontotf":{"command":"ontotf-mcp","args":[]}}}
```

Tool surface:

- `ontotf_list_corpora`: catalog IDs, source names, versions.
- `ontotf_browse_mappings`: inspect native selectors and evidence, including negative dispositions.
- `ontotf_map_native`: one native selector at an explicit TF version.
- `ontotf_find_by_target`: reverse lookup by absolute ontology IRI.
- `ontotf_correspondences`: source and destination mappings via a shared IRI, including relation and scope.

All list results except corpus discovery expose total and next_offset; use the same filters for subsequent pages. Default exact positive lookup excludes approximate and unresolved candidates. Explicit entity mappings yield candidates (`scope=entity-candidate`, `identity_verified=false`), never asserted cross-corpus identity. Their original declared relation to the target IRI is preserved separately. Use Context-Fabric to discover the actual resource ID, load the appropriate corpus and inspect the actual schema. Version selection does not authenticate corpus bytes. Evidence and native conditions must be checked before translating selectors into native searches. See [the agent skill](../skills/ontotf-mapping/SKILL.md) for a concrete BHSA/Syriac example.

The historical v0.1.1 release does not provide this server. Agora distribution requires a verified XML-enabled release or immutable source pin and separate installation/stdio smoke. No client verification is claimed by this document.
