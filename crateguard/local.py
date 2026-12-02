"""Light mode: the same answers as the Neo4j graph, read straight from the bundled RustSec snapshot.

No database needed. Used by default by the CLI and the AI plugin (MCP server); Neo4j is used when
CRATEGUARD_NEO4J_URI is set or --neo4j is passed.
"""
import json, os
from importlib import resources

USER_MEMORY = os.environ.get("CRATEGUARD_MEMORY",
                             os.path.join(os.path.expanduser("~"), ".config", "crateguard", "mistake_memory.json"))


def _bundled(name):
    return json.loads(resources.files("crateguard.data").joinpath(name).read_text(encoding="utf-8"))


class LocalGraph:
    """Drop-in replacement for graph.Graph that needs no Neo4j."""

    def __init__(self, advisories=None, memory_path=USER_MEMORY):
        advs = advisories if advisories is not None else _bundled("advisories.json")
        self._by_crate = {}
        for a in advs:
            self._by_crate.setdefault(a["crate"], []).append(a)
        self.memory_path = memory_path
        self._mem = dict(_bundled("mistake_memory.json")["names"])
        if memory_path and os.path.exists(memory_path):
            self._mem.update(json.load(open(memory_path, encoding="utf-8")).get("names", {}))

    def close(self):
        pass

    def advisories(self, crate):
        return self._by_crate.get(crate, [])

    def stats(self):
        return {"Advisory": sum(map(len, self._by_crate.values())), "Crate": len(self._by_crate), "Mistake": len(self._mem)}

    def memory(self):
        return dict(self._mem)

    def remember(self, pairs):
        self._mem.update(pairs)
        if self.memory_path:
            os.makedirs(os.path.dirname(self.memory_path), exist_ok=True)
            mine = {}
            if os.path.exists(self.memory_path):
                mine = json.load(open(self.memory_path, encoding="utf-8")).get("names", {})
            mine.update(pairs)
            json.dump({"names": mine}, open(self.memory_path, "w", encoding="utf-8"), indent=1, sort_keys=True)

    def export_memory(self, path):
        json.dump({"names": self.memory()}, open(path, "w", encoding="utf-8"), indent=1, sort_keys=True)


def open_backend(uri=None, user=None, password=None, database=None, neo4j=False):
    """Neo4j if asked for (uri, --neo4j or CRATEGUARD_NEO4J_URI), otherwise light mode."""
    if neo4j or uri or os.environ.get("CRATEGUARD_NEO4J_URI"):
        from .graph import Graph
        return Graph(uri, user, password, database)
    return LocalGraph()
