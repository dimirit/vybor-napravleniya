import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import recommender as rc


DIRS = [
    {"code": "09.03.03", "title": "Прикладная информатика", "subjects": ["rus", "math", "inf"],
     "min_score": 230, "budget_places": 20, "price": 280000, "form_study": "очная",
     "profile": {"it": 5, "econ": 3, "manage": 3, "math": 3}},
    {"code": "40.03.01", "title": "Юриспруденция", "subjects": ["rus", "soc", "hist"],
     "min_score": 260, "budget_places": 0, "price": 330000, "form_study": "очная",
     "profile": {"law": 5, "human": 4, "comm": 4}},
    {"code": "38.03.05", "title": "Бизнес-информатика", "subjects": ["rus", "math", "inf"],
     "min_score": 235, "budget_places": 0, "price": 300000, "form_study": "очно-заочная",
     "profile": {"it": 4, "econ": 4, "manage": 4}},
]


class RecommenderTest(unittest.TestCase):

    def test_interest_vector_neutral(self):
        vec = rc.interest_vector({})
        self.assertTrue(all(v == 3 for v in vec.values()))

    def test_interest_vector_average(self):
        vec = rc.interest_vector({"q1": 5, "q11": 3})
        self.assertEqual(vec["it"], 4)

    def test_interest_match_bounds(self):
        prof = {"it": 5, "math": 4}
        self.assertEqual(rc.interest_match({"it": 5, "math": 5}, prof), 1.0)
        self.assertEqual(rc.interest_match({"it": 1, "math": 1}, prof), 0.0)

    def test_chance_equal_to_min(self):
        k2, total, missing = rc.admission_chance(
            {"rus": 80, "math": 75, "inf": 75}, ["rus", "math", "inf"], 230)
        self.assertEqual(total, 230)
        self.assertEqual(k2, 0.5)
        self.assertEqual(missing, [])

    def test_chance_missing_subject(self):
        k2, total, missing = rc.admission_chance({"rus": 80}, ["rus", "soc"], 150)
        self.assertEqual(k2, 0)
        self.assertEqual(missing, ["soc"])

    def test_economy(self):
        self.assertEqual(rc.economy_score(10, 300000), 1.0)
        self.assertEqual(rc.economy_score(0, 400000), 0.0)
        self.assertEqual(rc.economy_score(0, 200000, only_budget=True), 0.0)

    def test_it_profile_on_top(self):
        scores = {"rus": 85, "math": 80, "inf": 85}
        answers = {"q1": 5, "q11": 5, "q2": 4, "q6": 1, "q5": 2}
        res = rc.make_recommendation(DIRS, scores, answers)
        self.assertEqual(res[0]["direction"]["code"], "09.03.03")
        # направление без нужных предметов уходит в конец списка
        self.assertEqual(res[-1]["direction"]["code"], "40.03.01")

    def test_filters(self):
        res = rc.make_recommendation(DIRS, {}, {}, only_budget=True)
        self.assertEqual(len(res), 1)
        res = rc.make_recommendation(DIRS, {}, {}, form_study="очно-заочная")
        self.assertEqual([r["direction"]["code"] for r in res], ["38.03.05"])


class AppTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["DATABASE"] = os.path.join(self.tmp, "test.db")
        import importlib
        import app as app_module
        importlib.reload(app_module)
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def test_pages(self):
        for url in ("/", "/survey", "/directions", "/history", "/admin/login"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url)

    def test_admin_requires_login(self):
        r = self.client.get("/admin")
        self.assertEqual(r.status_code, 302)

    def test_survey_post(self):
        data = {"name": "Тест", "form_study": "any",
                "ege_rus": "80", "ege_math": "78", "ege_inf": "82"}
        for i in range(1, 13):
            data["q%d" % i] = "3"
        r = self.client.post("/survey", data=data)
        self.assertEqual(r.status_code, 200)
        self.assertIn("рекомендации", r.get_data(as_text=True))

    def test_survey_bad_score(self):
        r = self.client.post("/survey", data={"ege_rus": "150"})
        self.assertEqual(r.status_code, 302)


if __name__ == "__main__":
    unittest.main()
