"""Who a client is behind a proxy: a header the client writes never resets a limit."""

from django.core.cache import cache
from django.test import TestCase
from django.test.utils import override_settings
from rest_framework.settings import api_settings

HEALTH_URL = "/api/v1/health/"
LIMIT = 60


class ProxyTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def use_up(self, forwarded):
        """The status of one request more than the limit; `forwarded` gives each header."""
        for index in range(LIMIT):
            response = self.client.get(HEALTH_URL, HTTP_X_FORWARDED_FOR=forwarded(index))
            self.assertEqual(response.status_code, 200)
        return self.client.get(HEALTH_URL, HTTP_X_FORWARDED_FOR=forwarded(LIMIT)).status_code

    def test_without_proxies_the_header_is_ignored(self):
        self.assertEqual(api_settings.NUM_PROXIES, 0)
        self.assertEqual(self.use_up(lambda index: f"203.0.113.{index}"), 429)

    def test_with_one_proxy_only_the_address_it_wrote_counts(self):
        with override_settings(REST_FRAMEWORK=self.with_proxies(1)):
            self.assertEqual(self.use_up(lambda index: f"203.0.113.{index}, 198.51.100.7"), 429)
            other = self.client.get(HEALTH_URL, HTTP_X_FORWARDED_FOR="203.0.113.1, 198.51.100.8")
            self.assertEqual(other.status_code, 200)

    def with_proxies(self, count):
        from django.conf import settings

        return {**settings.REST_FRAMEWORK, "NUM_PROXIES": count}
