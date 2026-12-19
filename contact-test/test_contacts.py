import json
import os
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import aws_handler
from local import make_server


class Contacts(unittest.TestCase):
    def setUp(self):
        self.server = make_server(0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = "http://127.0.0.1:%d/api/test-contacts" % self.server.server_port
        self.fixture = dict(name="Demo Rider", phone="+1 202 555 0148", email="rider@example.test")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def call(self, method="GET", token=None, body=None, origin="http://127.0.0.1:8766", host=None):
        headers = {"Origin": origin, "Content-Type": "application/json"}
        if host:
            headers["Host"] = host
        if token:
            headers["Authorization"] = "Bearer " + token
        request = Request(self.url, data=json.dumps(body).encode() if body else None, headers=headers, method=method)
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else {}, response.headers

    def test_round_trip(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        code, out, _ = self.call("POST", "local-fixture-writer", self.fixture)
        self.assertEqual(code, 201)
        code, rows, headers = self.call(token="local-fixture-reader")
        self.assertEqual(code, 200)
        self.assertEqual(headers["Access-Control-Allow-Origin"], "http://127.0.0.1:8766")
        self.assertEqual(rows["contacts"][0]["id"], out["id"])
        self.assertEqual(rows["contacts"][0]["phone"], self.fixture["phone"])
        self.assertIn("createdAt", rows["contacts"][0])

    def test_rejections(self):
        self.assertEqual(self.call()[0], 401)
        self.assertEqual(self.call(token="local-fixture-reader", host="not-loopback.example")[0], 403)
        self.assertEqual(self.call(token="local-fixture-writer")[0], 403)
        self.assertEqual(self.call("POST", "local-fixture-reader", self.fixture)[0], 403)
        self.assertEqual(self.call("POST", "local-fixture-writer", dict(self.fixture, phone="+1 202 555 0200"))[0], 400)
        self.assertEqual(self.call("POST", "local-fixture-writer", dict(self.fixture, email="real@invalid.test"))[0], 400)
        self.assertEqual(self.call(token="local-fixture-reader", origin="https://bad.example")[0], 403)
        self.assertEqual(self.call("OPTIONS")[0], 204)

    def test_aws_rejects_mock_tokens_and_non_access_claims(self):
        evt = {"rawPath": "/api/test-contacts", "headers": {"Authorization": "Bearer local-fixture-reader"},
               "requestContext": {"http": {"method": "GET"}, "authorizer": {"jwt": {"claims": {
                   "token_use": "id", "iss": "https://fixture.example", "client_id": "fixture",
                   "cognito:groups": "test-contact-reader"}}}}}
        with patch.dict(os.environ, FIXTURE_ALLOWED_ORIGINS="http://127.0.0.1:8766",
                        FIXTURE_ISSUER="https://fixture.example", FIXTURE_CLIENT_ID="fixture"):
            self.assertEqual(aws_handler.contacts(evt, None)["statusCode"], 401)
            evt["requestContext"]["authorizer"]["jwt"]["claims"] = {}
            self.assertEqual(aws_handler.contacts(evt, None)["statusCode"], 401)


if __name__ == "__main__":
    unittest.main()
