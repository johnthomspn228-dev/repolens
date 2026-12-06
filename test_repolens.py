import json
from pathlib import Path
import tempfile
import unittest
from repolens import audit, main, render_html, REQUIRED


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')

    def test_empty_repo(self):
        self.assertEqual(audit(self.root)['summary']['warnings'], 5)

    def test_complete_documents(self):
        for names in REQUIRED.values():
            self.write(names[0], 'Useful content')
        self.assertEqual(audit(self.root)['findings'], [])

    def test_empty_document(self):
        self.write('README.md', '')
        self.assertEqual(audit(self.root)['summary']['documents_present'], 0)

    def test_missing_link(self):
        self.write('README.md', '[guide](docs/missing.md)')
        self.assertEqual(audit(self.root)['summary']['errors'], 1)

    def test_nested_encoded_link(self):
        self.write('docs/readme.md', '[file](../hello%20world.txt#anchor)')
        self.write('hello world.txt', 'hello')
        self.assertEqual(audit(self.root)['summary']['errors'], 0)

    def test_outside_link(self):
        self.write('README.md', '[outside](../outside.md)')
        self.assertIn('outside-repository', [f['code'] for f in audit(self.root)['findings']])

    def test_remote_and_anchor_ignored(self):
        self.write('README.md', '[web](https://example.org/a) [email](mailto:a@example.org) [heading](#hello)')
        self.assertEqual(audit(self.root)['summary']['errors'], 0)

    def test_code_and_vendor_ignored(self):
        self.write('README.md', '```md\n[bad](missing)\n```\n`[bad](missing)`')
        self.write('node_modules/vendor.md', '[bad](missing)')
        self.assertEqual(audit(self.root)['summary']['errors'], 0)

    def test_html_escapes_untrusted_text(self):
        report = {'summary': {}, 'findings': [{'level':'error', 'code':'x', 'path':'<script>', 'message':'<img onerror=alert(1)>'}]}
        rendered = render_html(report)
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;img', rendered)

    def test_cli_json_and_strict(self):
        out = self.root / 'result.json'
        self.assertEqual(main([str(self.root), '--format', 'json', '--output', str(out), '--strict']), 1)
        self.assertEqual(json.loads(out.read_text())['schema_version'], 1)

    def test_invalid_directory(self):
        self.assertEqual(main([str(self.root / 'absent')]), 2)

    def test_invalid_encoding(self):
        (self.root / 'README.md').write_bytes(b'\xff')
        self.assertIn('encoding', [f['code'] for f in audit(self.root)['findings']])


if __name__ == '__main__':
    unittest.main()
