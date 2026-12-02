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

## Quick start (step by step)

You type commands in a **terminal**, the window where you type commands to your computer.
On **Windows**, press the Windows key, type `PowerShell` and press Enter.
On **Mac**, press Cmd+Space, type `Terminal` and press Enter.

**Before you start**, install [Python 3.11 or newer](https://www.python.org/downloads/) and
[Git](https://git-scm.com/downloads). On Windows, tick "Add python.exe to PATH" on the first screen of the
Python installer.

The commands are the same on both systems except for one word. Windows uses `python` and Mac uses `python3`.

### Part 1. Install crateguard (in the terminal)

**Step 1. Install it.** Paste this and press Enter.

| Windows (PowerShell) | Mac (Terminal) |
|---|---|
| `python -m pip install git+https://github.com/DKhadka319/crateguard` | `python3 -m pip install git+https://github.com/DKhadka319/crateguard` |

**Step 2. Check the version.**

| Windows | Mac |
|---|---|
| `python -m pip show crateguard` | `python3 -m pip show crateguard` |

It must say **Version 0.2.0** or newer.

### Part 2. Add the AI plugin (Claude Desktop app)

**Step 1.** Open the Claude app, then **Settings**, then **Developer**, then **Edit Config**. A folder opens.
Open the file `claude_desktop_config.json` with a text editor (Windows, right-click it and choose Open with,
then Notepad. Mac, right-click it and choose Open With, then TextEdit).

**Step 2.** Click just after the very first `{` in the file, press Enter to make a new line, and paste the
line for your system there. Do not put it above the `{`.

Windows
```json
  "mcpServers": { "crateguard": { "command": "python", "args": ["-m", "crateguard.mcp_server"] } },
```

Mac. The Claude app on Mac does not always find `python3` by itself, so give it the full path. In Terminal run
`python3 -c "import sys; print(sys.executable)"`, copy the path it prints, and use it in place of
`PATH-YOU-COPIED` below.
```json
  "mcpServers": { "crateguard": { "command": "PATH-YOU-COPIED", "args": ["-m", "crateguard.mcp_server"] } },
```

When you are done, the top of the file looks like this. Everything that was already in the file stays below
your new line.
```json
{
  "mcpServers": { "crateguard": { "command": "python", "args": ["-m", "crateguard.mcp_server"] } },
  "preferences": {
    ...
  }
}
```
If the file only had `{}` in it, remove the comma at the end of your line.

**Step 3.** Save the file (Ctrl+S on Windows, Cmd+S on Mac).

**Step 4.** Fully quit Claude and open it again. On Windows, right-click the Claude icon near the clock and
choose Quit. On Mac, press Cmd+Q while Claude is open.

**Step 5.** In a new Claude chat, type
*"Which Rust crates should I use to parse XML and dates? Check them with crateguard."*
The first time, Claude asks to allow crateguard. Click **Allow**. The answer takes about 10 to 30 seconds,
because crateguard looks up every crate on crates.io.

Other assistants use the same idea. In **Cursor** or **Windsurf**, add the same `"crateguard"` entry under
`"mcpServers"` in their MCP settings file. In **VS Code (Copilot agent mode)**, add it under `"servers"` in
`.vscode/mcp.json`. In **Claude Code**, run `claude mcp add crateguard -- python -m crateguard.mcp_server`
in the terminal (use `python3` on Mac). ChatGPT needs crateguard online first, see
[Use it in ChatGPT](#use-it-in-chatgpt-web-service).

### Part 3. Use it on the command line (in the terminal)

**Step 1. Quick test**, no file needed.

| Windows | Mac |
|---|---|
| `python -m crateguard.cli check --dep time=0.1 --dep serde_xml_rs=0.6 --dep serde=1` | `python3 -m crateguard.cli check --dep time=0.1 --dep serde_xml_rs=0.6 --dep serde=1` |

You should see `serde_xml_rs` as HALLUCINATED (the real crate is serde-xml-rs 0.8.2), `time` as VULNERABLE
(RUSTSEC-2020-0071, fix 0.3.55) and `serde` as OK.

**Step 2. Check a project.** Go to your Rust project folder (for example `cd my-project`) and run

| Windows | Mac |
|---|---|
| `python -m crateguard.cli check Cargo.toml` | `python3 -m crateguard.cli check Cargo.toml` |

**Step 3. Fix it.** This rewrites Cargo.toml with safe versions and keeps your comments.

| Windows | Mac |
|---|---|
| `python -m crateguard.cli fix Cargo.toml --write` | `python3 -m crateguard.cli fix Cargo.toml --write` |

**Step 4. Check again.** Run the Step 2 command again. It should say "0 of N dependencies need attention".

If your computer already knows the `crateguard` command, `crateguard check Cargo.toml` is a shorter way to
type the same thing. If it says "not recognized", keep using the `python -m` form above.

### Troubleshooting

| What you see | What it means and what to do |
|---|---|
| `crateguard : The term 'crateguard' is not recognized` (Windows) or `command not found` (Mac) | crateguard is installed, but your computer does not know where the short command is. Use the `python -m crateguard.cli ...` form (`python3` on Mac). It always works. |
| `claude : The term 'claude' is not recognized` | That command is for Claude Code, a separate program. If you use the Claude app, skip it and follow Part 2 instead. |
| `python : The term 'python' is not recognized` | Python is not installed, or "Add python.exe to PATH" was not ticked. Install Python again from python.org with that box ticked, then open a new PowerShell. |
| `crateguard: cannot reach Neo4j` | An old copy of crateguard, or an old Neo4j setting, is still on your computer. Run `python -m pip uninstall -y crateguard` until it says "not installed", then install again (Part 1). If it still happens, run `echo $env:CRATEGUARD_NEO4J_URI` on Windows (or `echo $CRATEGUARD_NEO4J_URI` on Mac). If that prints a link, remove the setting and open a new terminal. |
| `pip show` says Version 0.1.0 | You have the old version. Uninstall it as above and install again. |
| `error: externally-managed-environment` (Mac) | Your Python came from Homebrew. Install Python from python.org instead, or add `--user` to the install command. |
| The Claude config file shows a red line, or Claude says the config is invalid | The new line is in the wrong place, usually above the first `{`. Move it to the line right after the `{`. If the file only had `{}`, remove the comma at the end of your line. |
| Claude does not show crateguard, or does not use it | Claude must be fully quit and reopened after saving the file. Check Settings, then Developer, where crateguard should say running. You can also ask "check them with crateguard" in your question. |
| Claude seems stuck the first time | Look for a small box asking to allow crateguard, and click Allow. A normal answer takes 10 to 30 seconds. |
| `cannot find the file 'Cargo.toml'` | You are not in your Rust project folder. Use `cd` to go to the folder that holds Cargo.toml. |
| `crates.io` or network errors | crateguard needs the internet to look up crates. Check your connection and try again. |

### Without installing (uv)

If you have [uv](https://docs.astral.sh/uv/), the AI app can download crateguard from GitHub by itself.
Use `uvx --from git+https://github.com/DKhadka319/crateguard crateguard-mcp` as the command, for example
in the terminal for Claude Code

```bash
claude mcp add crateguard -- uvx --from git+https://github.com/DKhadka319/crateguard crateguard-mcp
```

### The three tools your AI gets

| Tool | What it does |
|---|---|
| `check_rust_dependencies` | checks a Cargo.toml or `[dependencies]` block and returns verdicts, advisory IDs and the exact fix |
| `check_crate` | checks one crate and version, for example `time` `0.1` |
| `fix_cargo_toml` | returns the repaired Cargo.toml and lists anything a human must decide |

## Use it in ChatGPT (web service)

ChatGPT runs in the cloud, so it can only use a plugin that is online at an `https` link.
crateguard can run as that web service.

1. Put it online (in your web browser). The easiest free way is [Render](https://render.com). Sign in with GitHub, click
   **New**, then **Blueprint**, and pick this repository. Render reads `render.yaml` and the `Dockerfile` and
   gives you a link such as `https://crateguard.onrender.com`. Any host that runs Docker works the same way,
   or run it yourself with `crateguard-mcp --http --port 8000`.
2. In ChatGPT in your browser (Plus or higher), open **Plugins**, click **+**, choose **Add custom MCP server**, paste
   `https://YOUR-LINK/mcp`, and choose **No authentication**.
3. In a ChatGPT chat, type `@crateguard` and ask for Rust crates as usual.

All three tools are marked read-only, because they only read data and never change anything. On Render's free
plan the service sleeps when unused, so the first call after a break can take about a minute.

## Install the command-line tool

```bash
python -m pip install git+https://github.com/DKhadka319/crateguard     # python3 on Mac
python -m crateguard.cli check Cargo.toml     # works right away, using the built-in RustSec data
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
