import unittest
from unittest.mock import patch, Mock
import requests
from agent.reference import ReferenceSearchProvider, ResilientLLMProvider

class PublicProviderBudgetTests(unittest.TestCase):
    def test_llm_timeout_returns_no_analysis(self):
        provider=ResilientLLMProvider()
        provider.api_key="test-key"
        with patch("agent.providers.requests.post", side_effect=requests.Timeout) as post:
            self.assertIsNone(provider.complete("test"))
            self.assertEqual(post.call_args.kwargs["timeout"], (3, 9))

    def test_reference_search_has_bounded_timeout(self):
        provider=ReferenceSearchProvider()
        provider.api_key=""
        with patch("agent.reference.requests.get", side_effect=requests.Timeout) as get:
            self.assertEqual(provider.search('"Microsoft" company overview products services'), [])
            self.assertEqual(get.call_args.kwargs["timeout"], (3, 5))

    def test_serper_error_falls_back_to_reference(self):
        provider=ReferenceSearchProvider()
        provider.api_key="test-key"
        with patch("agent.providers.requests.post", side_effect=requests.Timeout), patch("agent.reference.requests.get", side_effect=requests.Timeout) as get:
            self.assertEqual(provider.search('"Microsoft" company overview products services'), [])
            self.assertTrue(get.called)

if __name__ == "__main__":
    unittest.main()
