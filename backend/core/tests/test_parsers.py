from io import BytesIO

from django.test import SimpleTestCase
from rest_framework.exceptions import ParseError

from core.parsers import BODY_MAX_BYTES, BoundedJSONParser, PayloadTooLarge


class BoundedJSONParserTests(SimpleTestCase):
    def parse(self, body):
        # No length declared anywhere: only what is read counts.
        return BoundedJSONParser().parse(BytesIO(body), "application/json", {})

    def test_the_limit_is_of_what_is_read(self):
        fits = b'"' + b"a" * (BODY_MAX_BYTES - 2) + b'"'
        self.assertEqual(len(self.parse(fits)), BODY_MAX_BYTES - 2)
        with self.assertRaises(PayloadTooLarge):
            self.parse(fits + b" ")

    def test_what_is_not_text_that_can_be_stored_is_refused(self):
        for body in (b"[" * 8000, rb'"\ud800"', b"{"):
            with self.subTest(body=body[:10]), self.assertRaises(ParseError):
                self.parse(body)
