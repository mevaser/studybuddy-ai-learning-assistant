import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Privacy(unittest.TestCase):
    def test_no_browser_secrets_or_legacy_endpoints(self):
        for path in (ROOT / 'frontend').rglob('*.js'):
            content = path.read_text(encoding='utf8')
            for term in ('clientSecret', 'client_secret', 'execute-api.', 'refresh_token', 'innerHTML'):
                if term in content:
                    self.fail(f'Review {path.name} for {term}')

    def test_no_legacy_event_logging(self):
        for path in (ROOT / 'backend').rglob('*.py'):
            if 'json.dumps(event' in path.read_text(encoding='utf8'):
                self.fail(f'Check event serialization in {path.parent.name}')

    def test_no_bundled_cloud_credentials(self):
        for name in ('*.pem', '*.key', '*.zip', '.env', '*credentials*.json'):
            self.assertFalse(list(ROOT.rglob(name)))
