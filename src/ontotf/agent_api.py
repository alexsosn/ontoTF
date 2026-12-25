"""Read-only agent-facing views over the authoritative installed XML catalog.

No corpus acquisition, network calls, query execution or new semantic inference.
Version selection checks reviewed declarations, not the bytes of a loaded corpus.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any, Literal

from .xml_mappings import MappingCatalog, MappingError

Kind = Literal["node", "feature", "value", "edge", "entity"]
_FIELDS = {
    "node": ({"node"}, {"feature"}),
    "feature": ({"feature"}, {"node"}),
    "value": ({"node", "feature", "value"}, set()),
    "edge": ({"feature"}, {"from_node", "to_node", "value"}),
    "entity": ({"node", "feature", "value"}, set()),
}


def _mapping(row: Any) -> dict[str, Any]:
    data = asdict(row)
    data["scope"] = "entity-candidate" if row.kind == "entity" else "category"
    if row.kind == "entity":
        # Preserve the declared relation to the IRI, but never let a direct
        # exact row be mistaken for verified cross-corpus individual identity.
        data["identity_verified"] = False
    return data


def _page(rows: tuple, key: str, offset: int, limit: int, encode=_mapping) -> dict[str, Any]:
    if type(offset) is not int or offset < 0:
        raise ValueError("offset must be a nonnegative integer")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be an integer between 1 and 200")
    return {
        key: [encode(row) for row in rows[offset:offset + limit]],
        "total": len(rows),
        "next_offset": offset + limit if offset + limit < len(rows) else None,
    }


def _version_rows(catalog: MappingCatalog, corpus: str, version: str | None) -> tuple:
    rows = catalog.load(corpus)
    if version is None:
        return rows
    if not isinstance(version, str) or not version.strip():
        raise ValueError("corpus version must be nonempty")
    filtered = tuple(row for row in rows if row.corpus_version in (None, version))
    if not filtered:
        raise MappingError(f"{corpus}: no reviewed mappings for version {version}")
    return filtered


def _selector(kind: Kind, node: str | None, feature: str | None, value: str | None,
              from_node: str | None, to_node: str | None) -> dict[str, Any]:
    if kind not in _FIELDS:
        raise ValueError(f"unknown mapping kind: {kind!r}")
    fields = dict(node=node, feature=feature, value=value,
                  from_node=from_node, to_node=to_node)
    provided = {key for key, val in fields.items() if val is not None}
    required, optional = _FIELDS[kind]
    if not required <= provided or provided - (required | optional):
        raise ValueError(f"invalid {kind} selector; required={sorted(required)}, "
                         f"optional={sorted(optional)}")
    if any(not isinstance(fields[key], str) or not fields[key].strip() for key in provided):
        raise ValueError("selector fields must be nonempty strings")
    return dict(kind=kind, **fields)


def list_corpora() -> dict[str, Any]:
    """Discover installed mapping corpora, source names and reviewed TF versions.

    These are catalog IDs, not Context-Fabric resource IDs or loaded corpora.
    """
    catalog = MappingCatalog()
    result = []
    for corpus in catalog.list_corpora():
        rows = catalog.load(corpus)
        result.append({
            "corpus": corpus,
            "sources": sorted({row.source for row in rows}),
            "versions": sorted({row.corpus_version for row in rows
                                if row.corpus_version is not None}),
            "has_unversioned_mappings": any(row.corpus_version is None for row in rows),
        })
    return {"corpora": result}


def browse_mappings(corpus: str, *, corpus_version: str | None = None,
                    kind: Kind | None = None, node: str | None = None,
                    feature: str | None = None, offset: int = 0,
                    limit: int = 50) -> dict[str, Any]:
    """Browse actual declarations, including ambiguous and native-only rows.

    Filter by version, kind, node type or feature; continue with next_offset.
    Without a version, rows may describe different versions of the corpus.
    """
    if kind is not None and kind not in _FIELDS:
        raise ValueError(f"unknown mapping kind: {kind!r}")
    catalog = MappingCatalog()
    rows = _version_rows(catalog, corpus, corpus_version)
    rows = tuple(row for row in rows if (kind is None or row.kind == kind)
                 and (node is None or row.node == node)
                 and (feature is None or row.feature == feature))
    return _page(rows, "mappings", offset, limit)


def map_native(corpus: str, corpus_version: str, *, kind: Kind = "value",
               node: str | None = None, feature: str | None = None,
               value: str | None = None, from_node: str | None = None,
               to_node: str | None = None, offset: int = 0,
               limit: int = 50) -> dict[str, Any]:
    """Map one native TF selector; supply the observed TF dataset version.

    Empty mappings means no declaration, not a proof of semantic absence.
    A native-only/ambiguous/unsupported row is an explicit disposition.
    """
    if not isinstance(corpus_version, str) or not corpus_version.strip():
        raise ValueError("corpus_version is required")
    selector = _selector(kind, node, feature, value, from_node, to_node)
    catalog = MappingCatalog()
    _version_rows(catalog, corpus, corpus_version)
    rows = catalog.map_native(corpus, corpus_version=corpus_version, **selector)
    return _page(rows, "mappings", offset, limit)


def find_by_target(target: str, *, corpus: str | None = None,
                   corpus_version: str | None = None, kind: Kind | None = None,
                   include_approximate: bool = False, offset: int = 0,
                   limit: int = 50) -> dict[str, Any]:
    """Find reviewed native mappings for an absolute ontology IRI.

    Defaults to exact node/value categories. Other kinds require an explicit
    filter; entity results are candidates, not verified cross-corpus identity.
    Specify corpus and version to restrict the result to one dataset version.
    """
    catalog = MappingCatalog()
    if corpus_version is not None:
        if corpus is None:
            raise ValueError("corpus_version requires corpus")
        _version_rows(catalog, corpus, corpus_version)
    rows = catalog.find_by_target(target, corpus=corpus, kind=kind,
                                  include_approximate=include_approximate)
    if corpus_version is not None:
        rows = tuple(row for row in rows if row.corpus_version in (None, corpus_version))
    return _page(rows, "mappings", offset, limit)


def _correspondence(row: Any) -> dict[str, Any]:
    return {"source": _mapping(row.source), "destination": _mapping(row.destination),
            "target": row.target, "scope": row.scope, "relation": row.relation}


def correspondences(source_corpus: str, source_version: str, *,
                    target_corpus: str | None = None, target_version: str | None = None,
                    kind: Kind = "value", node: str | None = None,
                    feature: str | None = None, value: str | None = None,
                    from_node: str | None = None, to_node: str | None = None,
                    include_approximate: bool = False, offset: int = 0,
                    limit: int = 50) -> dict[str, Any]:
    """Find shared ontology mappings from one native selector to another corpus.

    With no target corpus, search all other catalog corpora. Each match carries
    source and destination selectors, evidence, versions, relation and scope.
    Source declarations remain visible even if there are no matches. Entity
    candidates are unverified, and category matches never align individual tokens.
    """
    if not isinstance(source_version, str) or not source_version.strip():
        raise ValueError("source_version is required")
    if target_version is not None and target_corpus is None:
        raise ValueError("target_version requires target_corpus")
    selector = _selector(kind, node, feature, value, from_node, to_node)
    catalog = MappingCatalog()
    _version_rows(catalog, source_corpus, source_version)
    origins = catalog.map_native(source_corpus, corpus_version=source_version, **selector)
    if target_corpus is None:
        matches = catalog.find_across_corpora(
            source_corpus, source_version=source_version,
            include_approximate=include_approximate, **selector)
    else:
        _version_rows(catalog, target_corpus, target_version)
        matches = catalog.find_correspondences(
            source_corpus, target_corpus, source_version=source_version,
            target_version=target_version, include_approximate=include_approximate, **selector)
    return {"source_mappings": [_mapping(row) for row in origins],
            **_page(matches, "matches", offset, limit, _correspondence)}
