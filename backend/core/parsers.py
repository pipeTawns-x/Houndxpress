"""How the API reads a JSON body."""

import json
from io import BytesIO

from rest_framework.exceptions import APIException, ParseError
from rest_framework.parsers import JSONParser

# The longest one is a message of 500 characters written as JSON escapes.
BODY_MAX_BYTES = 8 * 1024


class PayloadTooLarge(APIException):
    status_code = 413
    default_detail = "El mensaje es demasiado grande."
    default_code = "payload_too_large"


class BoundedJSONParser(JSONParser):
    """JSON of up to `BODY_MAX_BYTES`, counted as it is read and not as the client declares it."""

    def parse(self, stream, media_type=None, parser_context=None):
        body = stream.read(BODY_MAX_BYTES + 1)
        if len(body) > BODY_MAX_BYTES:
            raise PayloadTooLarge
        try:
            data = super().parse(BytesIO(body), media_type, parser_context)
            # Half of a surrogate pair is valid JSON, but no text that can be stored or hashed.
            json.dumps(data, ensure_ascii=False).encode()
        except (RecursionError, UnicodeEncodeError):
            raise ParseError from None
        return data
