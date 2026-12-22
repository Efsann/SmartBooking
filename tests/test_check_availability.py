import io
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from scripts.check_availability import check, main


class AvailabilityTests(unittest.TestCase):
    @patch("scripts.check_availability.urlopen")
    def test_ready(self, open_url):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"status":"ready"}'
        open_url.return_value.__enter__.return_value = response
        ok, status, _, _ = check("https://example.org", "/api/ready", 2)
        self.assertTrue(ok)
        self.assertEqual(status, 200)
        self.assertEqual(open_url.call_args.args[0].get_method(), "GET")

    @patch("scripts.check_availability.urlopen")
    def test_invalid_ready(self, open_url):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"status":"ok"}'
        open_url.return_value.__enter__.return_value = response
        self.assertFalse(check("https://example.org", "/api/ready", 2)[0])
        response.read.return_value = b"invalid"
        self.assertFalse(check("https://example.org", "/api/ready", 2)[0])

    @patch("scripts.check_availability.urlopen")
    def test_errors(self, open_url):
        open_url.side_effect = HTTPError("https://example.org", 503, "Unavailable", {}, None)
        self.assertEqual(check("https://example.org", "/api/ready", 2)[:2], (False, 503))
        open_url.side_effect = URLError("timeout")
        self.assertFalse(check("https://example.org", "/", 2)[0])

    @patch("scripts.check_availability.check")
    def test_exit_code(self, mocked):
        mocked.return_value = (False, 503, 1, "")
        with patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(main([]), 1)
        mocked.return_value = (True, 200, 1, "")
        with patch("sys.stdout", new_callable=io.StringIO):
            self.assertEqual(main([]), 0)


if __name__ == "__main__":
    unittest.main()
