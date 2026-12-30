"""Check repository-local Markdown links without network access. By vbqu."""
import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

SKIP = {'.git', '.venv', '.tox', 'node_modules', 'vendor', '__pycache__'}
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})')
TOKEN = re.compile(
    r'(?<!\\)\]\(\s*(?P<inline><[^>]+>|(?:\\.|[^()\s]|\([^()]*\))+)' 
    r'|^ {0,3}\[[^\]]+\]:\s*(?P<ref><[^>]+>|\S+)'
    r'|<(?:img|a|source)\b[^>]*?\s(?:src|href)\s*=\s*["\x27](?P<html>[^"\x27]+)',
    re.I,
)


@dataclass(frozen=True)
class Finding:
    file: str
    line: int
    target: str
    reason: str
    suggestion: str = ''


def links(text):
    """Yield visible single-line destinations and preserve source line numbers."""
    fence = ''
    comment = False
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            if re.fullmatch(r' {0,3}' + fence[0] + '{' + str(len(fence)) + r',}\s*', line):
                fence = ''
            continue
        match = FENCE.match(line)
        if match and not comment:
            fence = match[1]
            continue
        if comment:
            _, sep, line = line.partition('-->')
            if not sep:
                continue
            comment = False
        line = re.sub(r'(`+).*?\1', '', line)
        line = re.sub(r'<!--.*?-->', '', line)
        if '<!--' in line:
            line = line.partition('<!--')[0]
            comment = True
        for match in TOKEN.finditer(line):
            target = match[match.lastgroup]
            if target.startswith('<') and target.endswith('>'):
                target = target[1:-1]
            yield number, re.sub(r'\\([() ])', r'\1', target)


def inventory(root):
    """Build a case-sensitive path index even on case-insensitive hosts."""
    paths, docs, failures = set(), [], []
    def report(error):
        failures.append(Finding(str(error.filename), 0, '', 'unreadable directory'))
    for directory, dirs, files in os.walk(root, onerror=report):
        base = Path(directory)
        dirs[:] = sorted(n for n in dirs if n not in SKIP and not (base / n).is_symlink())
        for name in dirs + sorted(files):
            path = base / name
            if path.is_symlink():
                continue
            rel = path.relative_to(root).as_posix()
            paths.add(rel)
            if path.suffix.lower() in {'.md', '.markdown'} and path.is_file():
                docs.append(path)
    return paths, docs, failures


def local_path(source, target):
    try:
        split = urlsplit(target)
    except ValueError:
        return None
    if split.scheme or split.netloc or not split.path:
        return None
    path = unquote(split.path)
    parts = [] if path.startswith('/') else source.split('/')[:-1]
    for part in path.split('/'):
        if part in ('', '.'):
            continue
        if part == '..':
            if not parts:
                return '..'
            parts.pop()
        else:
            parts.append(part)
    return '/'.join(parts) or '.'


def scan(root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Choose an existing repository directory.')
    paths, docs, issues = inventory(root)
    paths.add('.')
    folded = {}
    for path in paths:
        folded.setdefault(path.casefold(), []).append(path)
    checked = 0
    for doc in docs:
        source = doc.relative_to(root).as_posix()
        try:
            raw = doc.read_text(encoding='utf-8-sig')
        except (OSError, UnicodeError):
            issues.append(Finding(source, 0, '', 'unreadable Markdown'))
            continue
        for number, target in links(raw):
            path = local_path(source, target)
            if path is None:
                continue
            checked += 1
            if path in paths:
                continue
            matches = folded.get(path.casefold(), [])
            if path == '..':
                reason = 'outside root'
            elif matches:
                reason = 'case mismatch'
            else:
                reason = 'missing'
            suggestion = matches[0] if len(matches) == 1 else ''
            issues.append(Finding(source, number, target, reason, suggestion))
    return {'documents': len(docs), 'checked': checked,
            'issues': [asdict(item) for item in issues]}


def printable(text):
    return ''.join(c if c.isprintable() else repr(c)[1:-1] for c in text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', default='.', help='repository directory')
    parser.add_argument('--json', action='store_true', help='emit machine-readable JSON')
    args = parser.parse_args(argv)
    try:
        result = scan(args.root)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for item in result['issues']:
            line = '{file}:{line}  {reason}  {target}'.format(**item)
            if item['suggestion']:
                line += '  ->  ' + item['suggestion']
            print(printable(line))
        print('{documents} documents | {checked} local links |'.format(**result),
              len(result['issues']), 'issues')
    return int(bool(result['issues']))


if __name__ == '__main__':
    sys.exit(main())
