"""Offline, dependency-free open-source repository readiness auditor."""
from __future__ import annotations
import argparse
from dataclasses import asdict, dataclass
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


@dataclass
class Finding:
    code: str
    level: str
    path: str
    message: str


IGNORED = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', 'dist', 'build'}
REQUIRED = {
    'README': ('README.md', 'README.rst', 'README.txt'),
    'LICENSE': ('LICENSE', 'LICENSE.md', 'LICENSE.txt', 'COPYING'),
    'CONTRIBUTING': ('CONTRIBUTING.md', '.github/CONTRIBUTING.md'),
    'CODE_OF_CONDUCT': ('CODE_OF_CONDUCT.md', '.github/CODE_OF_CONDUCT.md'),
    'SECURITY': ('SECURITY.md', '.github/SECURITY.md'),
}


def audit(root: Path) -> dict:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError('Repository path must be an existing directory')
    findings: list[Finding] = []
    checked = 0
    passed = 0
    for name, options in REQUIRED.items():
        candidates = [root / option for option in options]
        present = any(p.is_file() and not p.is_symlink() and p.stat().st_size > 0 for p in candidates)
        passed += present
        if not present:
            findings.append(Finding('missing-document', 'warning', options[0], f'Add a non-empty {name} document.'))
    stack = [root]
    while stack:
        current = stack.pop()
        for path in sorted(current.iterdir()):
            if path.is_symlink() or path.name in IGNORED:
                continue
            if path.is_dir():
                stack.append(path)
                continue
            if path.suffix.lower() != '.md':
                continue
            relative = path.relative_to(root).as_posix()
            if path.stat().st_size > 1_000_000:
                findings.append(Finding('large-markdown', 'warning', relative, 'Skipped Markdown larger than 1 MB.'))
                continue
            checked += 1
            try:
                content = path.read_text(encoding='utf-8')
            except UnicodeError:
                findings.append(Finding('encoding', 'warning', relative, 'Markdown is not UTF-8.'))
                continue
            # Strip code fences and inline code before inspecting ordinary Markdown links.
            content = re.sub(r'```.*?```|~~~.*?~~~', '', content, flags=re.S)
            content = re.sub(r'`[^`\n]*`', '', content)
            for link in re.findall(r'!?\[[^\]]*\]\(([^\s)]+)(?:\s+[^)]*)?\)', content):
                link = link.strip('<>')
                try:
                    parsed = urlsplit(link)
                except ValueError:
                    findings.append(Finding('invalid-link', 'error', relative, f'Invalid link: {link}'))
                    continue
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                destination = (path.parent / unquote(parsed.path)).resolve()
                if not destination.is_relative_to(root):
                    findings.append(Finding('outside-repository', 'error', relative, f'Link leaves repository: {link}'))
                elif not destination.exists():
                    findings.append(Finding('broken-link', 'error', relative, f'Missing local target: {link}'))
    return {'schema_version': 1, 'summary': {'documents_present': passed, 'documents_expected': len(REQUIRED),
            'markdown_files_checked': checked, 'errors': sum(f.level == 'error' for f in findings),
            'warnings': sum(f.level == 'warning' for f in findings)}, 'findings': [asdict(f) for f in findings]}


def render_html(report: dict) -> str:
    esc = lambda value: html.escape(str(value))
    cards = ''.join(f'<article><strong>{esc(v)}</strong><span>{esc(k.replace("_", " "))}</span></article>' for k, v in report['summary'].items())
    rows = ''.join('<tr>' + ''.join(f'<td>{esc(f[k])}</td>' for k in ('level', 'code', 'path', 'message')) + '</tr>' for f in report['findings'])
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RepoLens report</title><style>body{font:16px system-ui;max-width:1100px;margin:50px auto;padding:24px;background:#101827;color:#e9efff}h1{font-size:48px}section{display:flex;flex-wrap:wrap;gap:16px}article{background:#20304b;padding:20px;border-radius:12px;flex:1}strong{display:block;font-size:32px;color:#7ee3cb}span{display:block}table{width:100%;border-collapse:collapse;margin-top:30px}td,th{text-align:left;padding:12px;border-bottom:1px solid #42516b;overflow-wrap:anywhere}p{color:#bccbe4}</style>
<h1>RepoLens</h1><p>Open-source readiness, checked locally. No uploads. No dependencies.</p><section>''' + cards + '</section><table><tr><th>Level</th><th>Check</th><th>File</th><th>Action</th></tr>' + (rows or '<tr><td colspan="4">All supported checks passed.</td></tr>') + '</table><p>This report checks document presence and basic local Markdown links. It does not certify security, legal compliance, or hackathon eligibility.</p></html>'


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('--format', choices=('text', 'json', 'html'), default='text')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--strict', action='store_true', help='Fail on warnings as well as errors')
    args = parser.parse_args(argv)
    try:
        report = audit(args.repository)
        if args.format == 'json':
            result = json.dumps(report, indent=2, ensure_ascii=False)
        elif args.format == 'html':
            result = render_html(report)
        else:
            result = 'RepoLens: ' + json.dumps(report['summary']) + '\n' + '\n'.join(f"{f['level'].upper()} {f['path']}: {f['message']}" for f in report['findings'])
        if args.output:
            args.output.write_text(result + '\n', encoding='utf-8')
        else:
            print(result)
        return int(report['summary']['errors'] > 0 or (args.strict and report['summary']['warnings'] > 0))
    except (ValueError, OSError) as error:
        print(f'RepoLens: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
