"""DocPathCheck regression tests by vbqu."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from docpathcheck import scan


class TestLinks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'docs').mkdir()
        (self.root / 'docs' / 'A B(2).png').touch()
        self.doc = self.root / 'README.md'

    def check(self, text):
        self.doc.write_text(text, encoding='utf-8')
        return scan(self.root)

    def test_valid(self):
        result = self.check('![picture](docs/A%20B(2).png)\n[x](<docs/A B(2).png>)\n'
                            '[ref]: docs/A%20B(2).png "title"\n<a href="docs/">Docs</a>')
        self.assertEqual(result['checked'], 4)
        self.assertFalse(result['issues'])

    def test_case(self):
        issue = self.check('Hi\n![image](Docs/a%20b(2).PNG)')['issues'][0]
        self.assertEqual(issue['suggestion'], 'docs/A B(2).png')
        self.assertEqual(issue['line'], 2)

    def test_skip(self):
        result = self.check('```md\n[x](absent)\n```\n`[x](absent)`\n'
                            '<!-- [x](bad) --> [web](https://example.org) [here](#ok)')
        self.assertEqual(result['checked'], 0)

    def test_parent(self):
        self.doc.write_text('ok')
        self.doc = self.root / 'docs' / 'guide.md'
        result = self.check('[ok](../README.md#foo) [oops](../../x) [root](/README.md)')
        self.assertEqual(result['checked'], 3)
        self.assertEqual([x['reason'] for x in result['issues']], ['outside root'])

    def test_cli(self):
        for text, expected in [('[missing](absent)', 1), ('ok', 0)]:
            self.check(text)
            p = subprocess.run([sys.executable, str(Path(__file__).with_name('docpathcheck.py')),
                                str(self.root), '--json'], capture_output=True, text=True)
            self.assertEqual(p.returncode, expected)
            self.assertEqual(len(json.loads(p.stdout)['issues']), expected)


if __name__ == '__main__':
    unittest.main()
