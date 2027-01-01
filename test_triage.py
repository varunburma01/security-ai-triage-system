import unittest
from fastapi.testclient import TestClient
from triage import app, engine, GUIDANCE
class TriageTests(unittest.TestCase):
    def test_holdout(self):
        self.assertEqual(engine.evaluate()["test_count"],160)
    def test_categories(self):
        self.assertEqual(len(GUIDANCE),8)
    def test_retrieval(self):
        self.assertEqual(len(engine.retrieve("failed login account")),3)
    def test_api(self):
        c=TestClient(app);self.assertEqual(c.get("/health").status_code,200)
        self.assertEqual(c.post("/triage",json={"text":"failed login identity"}).status_code,200)
    def test_validation(self):
        self.assertEqual(TestClient(app).post("/triage",json={"text":""}).status_code,422)
if __name__=="__main__":
    unittest.main()
