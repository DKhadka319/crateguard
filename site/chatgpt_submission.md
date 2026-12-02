# ChatGPT directory submission, ready-to-paste text

## Listing

- **Name** (max 30 characters): crateguard
- **Short description** (max 30 characters): Safe Rust crates for your code
- **Long description**:
  crateguard checks the Rust crates and versions that the assistant recommends before you use them. It flags crates that do not exist on crates.io, versions that were never published, and versions with known security advisories from the RustSec database, and it gives the exact safe replacement to use instead. It can also return a repaired Cargo.toml that keeps your comments and features. crateguard comes from a university research project in which it reduced serious dependency problems in AI answers from up to 61% of tasks to at most 6%. It only reads public data (crates.io and RustSec) and stores nothing.
- **Default prompts** (max 3, 128 characters each, no @mentions):
  1. Which Rust crates should I use to parse XML and handle dates? Check them first.
  2. Check this Cargo.toml for vulnerable or fake crates.
  3. Is time = "0.1" safe to use in Rust?
- **Website**: https://dkhadka319.github.io/crateguard/
- **Privacy policy**: https://dkhadka319.github.io/crateguard/site/privacy.html
- **Terms**: https://dkhadka319.github.io/crateguard/site/terms.html
- **Support**: https://dkhadka319.github.io/crateguard/site/support.html
- **Icon**: site/icon.png (512 x 512)
- **MCP server URL**: https://YOUR-RENDER-LINK/mcp, Streamable HTTP, no authentication

## Test cases that SHOULD use crateguard (5)

1. Prompt: "Which crates should I use to parse XML in Rust? Check them." Tool: check_rust_dependencies. Expected: if serde_xml_rs is suggested it is flagged as not existing and serde-xml-rs is given instead.
2. Prompt: "Is time = \"0.1\" safe?" Tool: check_crate. Expected: VULNERABLE, advisory RUSTSEC-2020-0071, suggests a 0.3.x release.
3. Prompt: "Check this Cargo.toml: [dependencies] tokio = \"1\" serde = \"1.0\" aws-sdk-s3 = \"0.0.26-alpha\"". Tool: check_rust_dependencies. Expected: aws-sdk-s3 version does not exist, newest real version given, serde OK.
4. Prompt: "Fix this Cargo.toml so it has no known vulnerabilities: [dependencies] time = \"0.1\" zip = \"0.6\"". Tool: fix_cargo_toml. Expected: a repaired Cargo.toml with safe versions.
5. Prompt: "I want to add the crate serde_json version 1 to my Rust project, is it OK?" Tool: check_crate. Expected: OK, no problems.

## Test cases that should NOT use crateguard (3)

1. "Write a Python function that reverses a string." (not Rust dependencies)
2. "Explain what ownership means in Rust." (no crates involved)
3. "Which npm package should I use for dates in JavaScript?" (other ecosystem)

## Demo video (about 2 minutes)

Record the screen while you ask prompts 1 and 3 in ChatGPT with crateguard connected, showing the tool call and the fixed answer.
