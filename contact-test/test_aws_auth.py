import json
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from aws_handler import contacts
from local import Memory


class GatewayContext(unittest.TestCase):
    def test_verified_group_contract(self):
        fixture = {"name": "Test Demo", "phone": "+1 202 555 0100", "email": "Demo@EXAMPLE.TEST"}
        mock = Memory()
        claims = {"token_use": "access", "iss": "https://fixture.example", "client_id": "sandbox"}
        request = {"rawPath": "/api/test-contacts", "headers": {"Origin": "http://localhost:8766"},
                   "requestContext": {"http": {"method": "POST"}, "authorizer": {"jwt": {"claims": claims}}},
                   "body": json.dumps(fixture)}
        with patch.dict(os.environ, FIXTURE_ALLOWED_ORIGINS="http://localhost:8766",
                        FIXTURE_ISSUER=claims["iss"], FIXTURE_CLIENT_ID="sandbox"), \
                patch.dict(sys.modules, mysql_store=SimpleNamespace(MySQL=lambda: mock)):
            claims["cognito:groups"] = "[test-contact-reader]"
            self.assertEqual(contacts(request, None)["statusCode"], 403)
            claims["cognito:groups"] = "[test-contact-writer]"
            self.assertEqual(contacts(request, None)["statusCode"], 201)
            request["requestContext"]["http"]["method"] = "GET"
            self.assertEqual(contacts(request, None)["statusCode"], 403)
            claims["cognito:groups"] = ["test-contact-reader"]
            result = contacts(request, None)
            self.assertEqual(result["statusCode"], 200)
            self.assertEqual(json.loads(result["body"])["contacts"][0]["email"], "Demo@example.test")
            claims["client_id"] = "other-client"
            self.assertEqual(contacts(request, None)["statusCode"], 401)
