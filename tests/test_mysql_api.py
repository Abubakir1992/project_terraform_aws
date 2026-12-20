import importlib.util
import json
import os
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1]/"personal-api"))
spec=importlib.util.spec_from_file_location("moto",Path(__file__).parents[1]/"personal-api"/"handler.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class Contact(unittest.TestCase):
    def test_insert(self):
        body={"name":"O'Example","phone":"2025550100","interest":"Sport","consent":True,
              "requestId":"12345678-1234-4234-8234-123456789012"}
        with patch.object(m,"data_sql") as db:
            result=m.handle_bash({"httpMethod":"POST","path":"/api/contact","body":json.dumps(body)},None)
        self.assertEqual(result["statusCode"],202)
        self.assertNotIn(body["name"],db.call_args.args[0])
        self.assertIn(body["name"],db.call_args.args[1])
    def test_denied(self):
        with patch.object(m,"data_sql") as db:
            self.assertEqual(m.handle_bash({"httpMethod":"GET","path":"/api/people"},None)["statusCode"],403)
        db.assert_not_called()
    def test_view(self):
        event={"httpMethod":"GET","path":"/api/people","requestContext":{"authorizer":{"claims":{
            "token_use":"id","aud":"client","cognito:groups":"[administrators]"}}}}
        with patch.dict(os.environ,{"CLIENT_ID":"client"}), patch.object(m,"data_sql",return_value=[]) as db:
            r=m.handle_bash(event,None)
        self.assertEqual(r["statusCode"],200)
        self.assertEqual(json.loads(r["body"]),{"people":[],"next_cursor":""})
        self.assertNotIn("email",db.call_args.args[0])

    def test_wrong_group_and_forged_token_fail_closed(self):
        for group, token, client in (("viewer", "id", "client"), ("administrators", "access", "client"), ("administrators", "id", "other")):
            event = {"httpMethod": "GET", "path": "/api/people", "requestContext": {"authorizer": {"claims": {
                "token_use": token, "aud": client, "cognito:groups": group}}}}
            with patch.dict(os.environ, {"CLIENT_ID": "client"}), patch.object(m, "data_sql") as db:
                self.assertEqual(m.handle_bash(event, None)["statusCode"], 403)
                db.assert_not_called()

    def test_unknown_route_does_not_touch_database(self):
        with patch.object(m, "data_sql") as db:
            self.assertEqual(m.handle_bash({"httpMethod": "GET", "path": "/random"}, None)["statusCode"], 404)
            db.assert_not_called()


    def test_bash_rejects_invalid_contacts_before_sql(self):
        fixture = {"name": "Demo Rider", "phone": "+1 202 555 0148", "interest": "Sport",
                   "consent": True, "requestId": "12345678-1234-4234-8234-123456789012"}
        for update in ({"consent": False}, {"phone": "123-45"}, {"interest": "Other"},
                       {"requestId": "12345678-1234-4234-8234-12345678901A"}, {"name": " "},
                       {"name": "Test\u0000 Rider"}):
            with self.subTest(update=update), patch.object(m, "data_sql") as db:
                result = m.handle_bash({"httpMethod": "POST", "path": "/api/contact",
                                        "body": json.dumps(fixture | update)}, None)
                self.assertEqual(result["statusCode"], 400)
                db.assert_not_called()

    def test_bash_failure_blocks_writes(self):
        fixture = {"name": "Demo Rider", "phone": "+1 202 555 0148", "interest": "Sport",
                   "consent": True, "requestId": "12345678-1234-4234-8234-123456789012"}
        with patch("contact_bridge.subprocess.run", side_effect=OSError), patch.object(m, "data_sql") as db:
            result = m.handle_bash({"httpMethod": "POST", "path": "/api/contact",
                                    "body": json.dumps(fixture)}, None)
        self.assertEqual(result["statusCode"], 503)
        db.assert_not_called()
