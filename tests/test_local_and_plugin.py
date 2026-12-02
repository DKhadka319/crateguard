"""Light mode (no Neo4j) and the AI plugin tools, with a fake crates.io index (no network)."""
import pytest
from crateguard import index, local, mcp_server

RELEASES = {"time": ["0.1.45", "0.2.27", "0.3.36"], "serde": ["1.0.200"], "serde-xml-rs": ["0.8.1"]}


@pytest.fixture(autouse=True)
def fake_index(monkeypatch, tmp_path):
    monkeypatch.setattr(index, "releases", lambda n, offline=False:
                        [{"num": v, "yanked": False} for v in RELEASES[n]] if n in RELEASES else None)
    monkeypatch.setattr(mcp_server, "_checker", None)
    monkeypatch.setattr(local, "USER_MEMORY", str(tmp_path / "mem.json"))
    monkeypatch.delenv("CRATEGUARD_NEO4J_URI", raising=False)


def test_light_mode_has_bundled_advisories():
    g = local.LocalGraph(memory_path=None)
    assert any(a["id"] == "RUSTSEC-2020-0071" for a in g.advisories("time"))
    assert g.memory()["neo4j-driver"] == "neo4j"
    assert isinstance(local.open_backend(), local.LocalGraph)


def test_memory_is_saved(tmp_path):
    p = tmp_path / "m.json"
    local.LocalGraph(memory_path=str(p)).remember({"made_up": "serde"})
    assert local.LocalGraph(memory_path=str(p)).memory()["made_up"] == "serde"


def test_plugin_check_and_fix():
    toml = '[dependencies]\ntime = "0.1"\nserde = "1"\nserde_xml_rs = "0.6"\nnot-a-real-crate = "1"\n'
    out = mcp_server.check_rust_dependencies(toml)
    assert not out["safe"] and out["serious_count"] == 3
    safe = next(r for r in out["results"] if r["crate"] == "time")["fix"]["req"]
    assert safe in ("0.2.27", "0.3.36") and f'Use `time = "{safe}"`' in out["feedback"]
    fx = mcp_server.fix_cargo_toml(toml)
    assert f'time = "{safe}"' in fx["fixed_cargo_toml"] and 'serde-xml-rs = "0.8.1"' in fx["fixed_cargo_toml"]
    assert "# crateguard: removed" in fx["fixed_cargo_toml"] and fx["needs_human_decision"]
    assert mcp_server.check_crate("serde", "1")["safe"]
