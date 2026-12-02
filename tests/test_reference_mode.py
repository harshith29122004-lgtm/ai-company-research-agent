import unittest
from unittest.mock import patch, Mock
import requests
from web import reference_report

class ReferenceModeTests(unittest.TestCase):
    def test_reference_report_uses_one_request_and_no_ai(self):
        response=Mock()
        response.json.return_value={"query":{"pages":[{"title":"Example Corp","extract":"Public excerpt","fullurl":"https://example.org/reference","index":1}]}}
        with patch("web.requests.get",return_value=response) as get:
            report=reference_report("Example Corp")
        self.assertEqual(report["mode"],"reference_research")
        self.assertEqual(len(report["sources"]),1)
        get.assert_called_once()

    def test_reference_failure_is_explicit(self):
        with patch("web.requests.get",side_effect=requests.Timeout):
            report=reference_report("Example")
        self.assertEqual(report["mode"],"demo")
        self.assertEqual(report["sources"],[])
