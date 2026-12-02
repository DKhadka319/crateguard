# crateguard

**Check and repair the Rust dependencies that AI coding assistants suggest.**

AI assistants often write `[dependencies]` blocks that name crates that do not exist, versions that were
never published, or versions with known security vulnerabilities. `crateguard` checks every dependency
against the live [crates.io](https://crates.io) index and a [Neo4j](https://neo4j.com) graph of
[RustSec](https://rustsec.org) advisories, explains what is wrong, tells the AI (or you) exactly what to use
instead, and can repair the `Cargo.toml` for you.

It comes from the research project *"Do AI Coding Assistants Recommend Vulnerable Rust Libraries? Using a
Neo4j Vulnerability Graph as a Guard"* (CSCI 5304, 2026). On 100 Rust tasks and six AI models, this guard
cut the share of answers with a serious problem from **5–61%** to **0–6%** (see [Results](#results)).

```
$ crateguard check Cargo.toml
HALLUCINATED    serde_xml_rs = "0.6"  fix: serde-xml-rs = "0.8.2"
HALLUCINATED    neo4j-driver = "0.3"  fix: neo4j = "0.2.0"
HALLUCINATED    fancy-quantum-json = "0.2"
VULNERABLE      zip = "0.6" -> installs 0.6.6  [RUSTSEC-2026-0367 (High), RUSTSEC-2026-0369 (Critical), ...]  fix: zip = "9.8.2"
VULNERABLE      time = "0.1" -> installs 0.1.45  [RUSTSEC-2020-0071 (Medium)]  fix: time = "0.3.55"
VULNERABLE      rsa = "0.9" -> installs 0.9.10  [RUSTSEC-2023-0071 (Medium)]
OLD_FLOOR       tokio = "1" -> installs 1.54.1  [RUSTSEC-2021-0072, ...]  fix: tokio = "1.54.1"
OK              serde = "1.0" -> installs 1.0.229

8 of 9 dependencies need attention (7 serious).
```

## What it checks

| Verdict | Meaning | Serious |
|---|---|---|
| `HALLUCINATED` | the crate is not on crates.io | yes |
| `NO_SUCH_VERSION` | no published, non-yanked release matches the version requirement | yes |
| `VULNERABLE` | the version Cargo would install today is inside a RustSec vulnerability range | yes |
| `OLD_FLOOR` | today's install is fine, but the requirement still allows vulnerable releases | no |
| `UNMAINTAINED` | RustSec marks the installed version unmaintained or unsound | no |
| `OK` | none of the above | no |

Version requirements are matched with Cargo's own rules (`^`, `~`, `=`, `*`, ranges, pre-releases).

## Use it as a plugin for your AI assistant (MCP)

crateguard is an [MCP](https://modelcontextprotocol.io) server, so AI assistants can call it themselves:
the assistant checks every Rust crate it is about to recommend and uses the safe replacement, before you
ever see the mistake. No database needed. You need [uv](https://docs.astral.sh/uv/) (or Python 3.11+).

**Claude Code** (one command in your terminal):

```bash
claude mcp add crateguard -- uvx --from git+https://github.com/DKhadka319/crateguard crateguard-mcp
```

**Claude Desktop, Cursor, Windsurf** (add to the MCP settings file, e.g. `claude_desktop_config.json` or `.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "crateguard": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/DKhadka319/crateguard", "crateguard-mcp"]
    }
  }
}
```

**VS Code (Copilot agent mode)**: same block in `.vscode/mcp.json`, with `"servers"` instead of `"mcpServers"`.

The plugin gives the assistant three tools:

| Tool | What it does |
|---|---|
| `check_rust_dependencies` | checks a Cargo.toml or `[dependencies]` block; returns verdicts, advisory IDs and the exact fix |
| `check_crate` | checks one crate and version, e.g. `time` `0.1` |
| `fix_cargo_toml` | returns the repaired Cargo.toml and lists anything a human must decide |

Then just ask your assistant as usual, e.g. *"Add a crate to parse XML and one to zip files"*: it will check
its answer with crateguard first.

## Use it in ChatGPT (web service)

ChatGPT runs in the cloud, so it can only use a plugin that is online at an `https` link.
crateguard can run as that web service.

1. Put it online. The easiest free way is [Render](https://render.com). Sign in with GitHub, click
   **New**, then **Blueprint**, and pick this repository. Render reads `render.yaml` and the `Dockerfile` and
   gives you a link such as `https://crateguard.onrender.com`. Any host that runs Docker works the same way,
   or run it yourself with `crateguard-mcp --http --port 8000`.
2. In ChatGPT (Plus or higher), open **Plugins**, click **+**, choose **Add custom MCP server**, paste
   `https://YOUR-LINK/mcp`, and choose **No authentication**.
3. In a chat, type `@crateguard` and ask for Rust crates as usual.

All three tools are marked read-only, because they only read data and never change anything. On Render's free
plan the service sleeps when unused, so the first call after a break can take about a minute.

## Install the command-line tool

```bash
pip install git+https://github.com/DKhadka319/crateguard
crateguard check Cargo.toml        # works right away, using the built-in RustSec data
```

By default crateguard runs in **light mode**: the RustSec snapshot that ships with it (1,336 advisories) and
the live crates.io index, no database. To use the Neo4j graph from the paper instead (for research,
Cypher queries and the shared mistake memory):

```bash
pip install "crateguard[neo4j] @ git+https://github.com/DKhadka319/crateguard"
docker compose up -d                       # uses docker-compose.yml from this repo
export CRATEGUARD_NEO4J_URI=bolt://localhost:7687 CRATEGUARD_NEO4J_PASSWORD=crateguard
crateguard load                            # loads the bundled RustSec snapshot into Neo4j
crateguard load --latest                   # or: download today's advisory database from GitHub
```

When `CRATEGUARD_NEO4J_URI` is set (or `--neo4j` is passed), every command uses Neo4j.

## Use it

```bash
crateguard check Cargo.toml                 # report; exit code 1 if anything is serious (use it in CI)
crateguard check --dep serde=1 --dep rand=0.8
crateguard check answer.txt                 # an AI reply with a ```toml block works too
crateguard check Cargo.toml --json          # machine-readable output

crateguard fix Cargo.toml                   # show a diff of the repair
crateguard fix Cargo.toml --write           # apply it (comments, features and layout are kept)

crateguard feedback answer.txt              # warnings to paste back into the AI chat
```

`fix` updates unsafe versions to the newest release with no known vulnerability, corrects invented names
when it knows the real one, and comments out invented crates it cannot correct. A real crate whose every
release is vulnerable is left alone and reported, because only you can choose a replacement.

### Feedback for an AI assistant

The research found that telling the AI only *what* is wrong barely helps, while telling it *what to use
instead* works. `crateguard feedback` produces exactly that:

```
- `serde_xml_rs` does not exist on crates.io. Use `serde-xml-rs = "0.8.2"` instead.
- `time = "0.1"` installs 0.1.45, which has known vulnerabilities (RUSTSEC-2020-0071). Use `time = "0.3.55"` instead.
```

### Shared mistake memory

AI models repeat the same invented names (`serde_xml_rs`, `neo4j-driver`, ...). crateguard keeps a
**mistake memory** in the graph, `(:Mistake)-[:CORRECTED_TO]->(:Crate)`, and uses it to suggest the real
crate. You can teach it and share what it learned:

```bash
crateguard memory add neo4j-driver neo4j
crateguard memory export memory.json        # share this file, e.g. in a pull request to this repo
crateguard memory import memory.json
```

Contributions to `crateguard/data/mistake_memory.json` are welcome.

### As a Python library

```python
from crateguard import Checker, LocalGraph, feedback, serious

ck = Checker(LocalGraph())          # or Checker(Graph("bolt://localhost:7687", "neo4j", "crateguard"))
results = ck.check_all([("time", "0.1"), ("serde_xml_rs", "0.6")])
print(feedback(results))
assert not serious(results)
```

### In CI (GitHub Actions)

```yaml
- run: pip install git+https://github.com/DKhadka319/crateguard
- run: crateguard check Cargo.toml      # the build fails if anything is serious
```

## Results

From the paper (100 tasks per model; number of tasks whose answer had a serious problem):

| Model | No guard | Guard v1 (warnings) | Guard v2 (warnings + fix) | v2 + auto-fix |
|---|---:|---:|---:|---:|
| Llama 3.1 8B | 61 | 49 | 11 | 5 |
| DeepSeek Coder 6.7B | 43 | 24 | 10 | 6 |
| Qwen2.5 Coder 7B | 31 | 26 | 4 | 1 |
| gpt-oss 20B | 30 | 23 | 8 | 6 |
| GPT-4o-mini | 21 | 20 | 8 | 1 |
| Gemini 3.5 Flash-Lite | 5 | 2 | 1 | 0 |

Guard v2 was significantly better than no guard for five of six models (exact McNemar test, p < 0.02).
The data, scripts and figures to reproduce this are in [`paper/`](paper/).

## How it works

```
Cargo.toml / AI reply ──► parse deps ──► crates.io sparse index ──► does it exist? which version installs?
                                     └─► Neo4j: (:Advisory)-[:AFFECTS]->(:Crate)  ──► vulnerable? safe version?
                                     └─► Neo4j: (:Mistake)-[:CORRECTED_TO]->(:Crate) ──► real name?
                                                       ▼
                                   verdicts ─► report / feedback text / repaired Cargo.toml
```

crates.io index entries are cached in `~/.cache/crateguard` for 24 hours (`--offline` uses only the cache).
The bundled advisory snapshot is RustSec advisory-db commit `40f5be6` (2026-10-28); run
`crateguard load --latest` for newer advisories.

## Development

```bash
pip install -e ".[test,severity,neo4j]"
pytest                                    # no network or Neo4j needed
```

## Citation

If you use crateguard or its data, please cite it (see [`CITATION.cff`](CITATION.cff)):

> D. Khadka, "Do AI Coding Assistants Recommend Vulnerable Rust Libraries? Using a Neo4j Vulnerability
> Graph as a Guard," CSCI 5304 Research Project Report, 2026. Software: https://github.com/DKhadka319/crateguard

## License

MIT. Advisory data comes from the [RustSec advisory database](https://github.com/rustsec/advisory-db)
(CC0-1.0).
