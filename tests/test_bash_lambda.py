"""Regression tests for the Motohaus Bash handler."""
import base64
import json
import unittest
from bash_lambda_fixture import BashLambdaFixture, ID, PERSONAL

class BashLambda(BashLambdaFixture):
    def test_valid_and_sql_safety(self):
        self.intake(self.body(),202 if PERSONAL else 201)
        sql=self.log.read_text()
        self.assertNotIn("O'Example",sql)
        self.assertIn("4f274578616d706c65",sql)
    def test_invalid_inputs(self):
        for payload in (self.body(name=""),self.body(phone="oops"),self.body(name="a\nb"), {"body":"not json"}):
            self.intake(payload,400)
        self.assertFalse(self.log.exists())
    def test_oversize(self):
        self.intake({"body":"x"*4097},400 if PERSONAL else 413)
    def test_db_failure(self):
        self.intake(self.body(),503,DB_FAIL="1")
    def test_wrong_access(self):
        for event in (self.auth(group="other"),self.auth(token="wrong"),self.auth(group="administrators-extra" if PERSONAL else "data-team-extra"),self.auth(group="[administra[tors]]" if PERSONAL else "[data-[team]]")):
            self.read(event,403)
        if PERSONAL: self.read(self.auth(aud="other"),403)
        self.assertFalse(self.log.exists())
    def test_empty_results_and_invalid_cursor(self):
        result=self.read(self.auth(),200)
        self.assertEqual(json.loads(result["body"])["people" if PERSONAL else "leads"],[])
        self.read({**self.auth(),"queryStringParameters":{"cursor" if PERSONAL else "before":"invalid"}},400)
    def test_pagination(self):
        row={"request_id" if PERSONAL else "id":ID,"name":"Demo","phone":"2025550100","created_at":"2026-12-18T00:00:00.000000+00:00"}
        result=self.read(self.auth(),200,MOCK_ROWS="\n".join(json.dumps(row) for _ in range(51)))
        body=json.loads(result["body"])
        self.assertEqual(len(body["people" if PERSONAL else "leads"]),50)
        self.assertIn(ID,body["next_cursor" if PERSONAL else "next"])
    @unittest.skipIf(PERSONAL,"data demo only")
    def test_web_analytics_and_base64(self):
        raw=self.body()["body"]
        self.intake({"body":base64.b64encode(raw.encode()).decode(),"isBase64Encoded":True},201)
        for path in ("/","/data","/app.js","/style.css","/config","/images/database.svg"):
            self.invoke("web",{"rawPath":path},200)
        self.invoke("web",{"rawPath":"/../.env"},404)
        result=self.read({**self.auth(),"routeKey":"GET /api/analytics"},200)
        self.assertEqual(json.loads(result["body"])["total"],2)
    @unittest.skipUnless(PERSONAL,"personal API only")
    def test_personal_route_and_consent(self):
        self.intake(self.body(consent=False),400)
        self.invoke("handle",{"httpMethod":"GET","path":"/random"},404)

if __name__=="__main__": unittest.main()
