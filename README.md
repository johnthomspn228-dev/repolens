# RepoLens

An offline Python CLI that helps first-time open-source maintainers find missing community documents and broken local documentation links. Built during Global Hack Week: Open Source Week, December 2026, with assistance from OpenAI Codex.

## Why

A repository can run perfectly and still be difficult to contribute to. RepoLens turns common onboarding gaps into an actionable report without sending your source code to a service.

## Quick start

Requires Python 3.10 or newer. No packages or installation needed.

```sh
python repolens.py .
python repolens.py . --strict
python repolens.py . --format html --output report.html
python repolens.py . --format json --output report.json
python -m unittest -v
```

Open `report.html` in any browser. JSON output has a versioned schema, summary counters, and a list of findings containing `code`, `level`, `path`, and `message`. Exit codes: 0 means supported checks passed (or warnings without strict mode); 1 means findings failed the selected policy; 2 means invalid input or a filesystem error.

## Checks

- Non-empty README, license, contribution guide, code of conduct, and security policy.
- Basic inline Markdown links and images pointing at missing local files.
- Links escaping the repository, including through resolved symlinks.
- Invalid UTF-8 Markdown and oversized Markdown files.
- HTML escaping of report content.

The scanner skips symlink files/directories and common dependency/build folders. It ignores external URLs, fragment-only links, fenced code, and inline code. It reads UTF-8 Markdown up to 1 MB per file. It never fetches URLs or executes repository code.

## Limitations

This is a lightweight heuristic, not a complete Markdown parser. Reference-style links, nested parentheses, HTML links, and anchor existence are not checked. A document's presence does not prove legal adequacy or security. Reports contain relative paths and link text: review before sharing. Permission failures stop the scan with exit code 2. No tool can guarantee hackathon acceptance or sponsor eligibility.

## Demo

Run against `examples/incomplete` to see actionable findings. Scanning this entire repository also reports that deliberately broken fixture link. A generated sample HTML report is included in `demo-report.html`.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md). Licensed under [MIT](LICENSE).
