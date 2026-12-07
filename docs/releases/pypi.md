# ontoTF

ontoTF lets Text-Fabric and Context-Fabric researchers look up reviewed correspondences between native corpus features and ontology categories. It ships an XML mapping catalog with source evidence and explicit mapping relations. You can also use exact selectors to query nodes in a compatible, already-loaded corpus.

```python
from ontotf import find_correspondences

for match in find_correspondences(
    "bhsa", "syriac", node="word", feature="sp", value="nmpr",
    source_version="2021", target_version="0.92",
):
    print(match.target, match.destination.feature, match.destination.value, match.relation)
```

The results identify category correspondences. Corpus files are obtained separately and retain their upstream licenses.

ontoTF requires Python 3.12 or newer. The authored code and mapping metadata are MIT-licensed. The bundled OLiA ontology is distributed with CC BY 3.0 attribution.

See the [repository documentation](https://github.com/alexsosn/ontoTF#readme) for reverse lookup, querying loaded corpora, source constraints, and the optional MCP server.
