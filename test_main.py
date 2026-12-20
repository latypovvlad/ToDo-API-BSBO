import unittest
from copy import deepcopy
from unittest.mock import patch

from fastapi.testclient import TestClient
from main import app
from routers import tasks

INITIAL_TASKS = deepcopy(tasks.tasks_db)
client = TestClient(app)


class TestToDoAPI(unittest.TestCase):
    def setUp(self):
        # Каждый сценарий получает независимое хранилище.
        self.store = patch.object(tasks, "tasks_db", deepcopy(INITIAL_TASKS))
        self.store.start()
        self.addCleanup(self.store.stop)

    def test_root(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["contact"]["name"], "Латыпов Владислав Витальевич")
        self.assertEqual(response.json()["version"], "1.1.0")

    def test_all_tasks(self):
        response = client.get("/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 4)

    def test_each_quadrant(self):
        for quadrant in ("Q1", "Q2", "Q3", "Q4"):
            with self.subTest(quadrant=quadrant):
                response = client.get(f"/tasks/quadrant/{quadrant}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], 1)
                self.assertEqual(response.json()["tasks"][0]["quadrant"], quadrant)

    def test_invalid_quadrant(self):
        self.assertEqual(client.get("/tasks/quadrant/Q7").status_code, 400)

    def test_each_task(self):
        for task_id in (1, 2, 3, 4):
            with self.subTest(task_id=task_id):
                response = client.get(f"/tasks/{task_id}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["id"], task_id)

    def test_task_not_found(self):
        self.assertEqual(client.get("/tasks/999").status_code, 404)

    def test_stats(self):
        response = client.get("/tasks/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total_tasks"], 4)
        self.assertEqual(data["by_quadrant"], {"Q1": 1, "Q2": 1, "Q3": 1, "Q4": 1})
        self.assertEqual(data["by_status"], {"completed": 1, "pending": 3})
        self.assertEqual(sum(data["by_quadrant"].values()), data["total_tasks"])
        self.assertEqual(sum(data["by_status"].values()), data["total_tasks"])

    def test_statuses(self):
        for status, count in (("completed", 1), ("pending", 3)):
            with self.subTest(status=status):
                response = client.get(f"/tasks/status/{status}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], count)

    def test_unknown_status(self):
        self.assertEqual(client.get("/tasks/status/unknown").status_code, 404)

    def test_search_words(self):
        for query, count in (("проект", 1), ("сериал", 1), ("лекция", 1), ("ПРОЕКТ", 1)):
            with self.subTest(query=query):
                response = client.get("/tasks/search", params={"q": query})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], count)

    def test_short_query(self):
        self.assertEqual(client.get("/tasks/search", params={"q": "a"}).status_code, 422)

    def test_empty_search(self):
        self.assertEqual(client.get("/tasks/search", params={"q": "  "}).status_code, 422)

    def test_no_matching_task(self):
        self.assertEqual(client.get("/tasks/search", params={"q": "несуществующее"}).status_code, 404)

    def test_post_valid_and_stats(self):
        response = client.post("/tasks", json={
            "title": "Новая задача",
            "description": "Подготовить доклад",
            "is_important": True,
            "is_urgent": False
        })
        self.assertEqual(response.status_code, 201)
        task = response.json()
        self.assertEqual(task["id"], 5)
        self.assertEqual(task["quadrant"], "Q2")
        self.assertEqual(task["status"], "pending")
        self.assertEqual(client.get("/tasks/5").json(), task)
        self.assertEqual(client.get("/tasks/stats").json()["total_tasks"], 5)
        self.assertEqual(client.get("/tasks/stats").json()["by_quadrant"]["Q2"], 2)

    def test_post_invalid_from_manual(self):
        response = client.post("/tasks", json={
            "title": "", "is_important": "yes", "wrong_field": 123
        })
        self.assertEqual(response.status_code, 422)
        self.assertEqual(client.get("/tasks").json()["count"], 4)

    def test_post_invalid_type_only(self):
        response = client.post("/tasks", json={
            "title": "Задача", "is_important": "yes", "is_urgent": True
        })
        self.assertEqual(response.status_code, 422)

    def test_post_extra_field(self):
        response = client.post("/tasks", json={
            "title": "Задача", "is_important": True, "is_urgent": True,
            "wrong_field": 123
        })
        self.assertEqual(response.status_code, 422)

    def test_post_missing_required(self):
        response = client.post("/tasks", json={"title": "Задача"})
        self.assertEqual(response.status_code, 422)

    def test_post_too_long_title(self):
        response = client.post("/tasks", json={
            "title": "x" * 121, "is_important": True, "is_urgent": False,
        })
        self.assertEqual(response.status_code, 422)

    def test_post_blank_title(self):
        response = client.post("/tasks", json={
            "title": "   ", "is_important": True, "is_urgent": False,
        })
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
