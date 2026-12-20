import unittest
from copy import deepcopy
from unittest.mock import patch

from fastapi.testclient import TestClient
import memory_store as database
from main import app

API = "/api/v1"
client = TestClient(app)
VALID = {
    "title": "Сделать практическую 2",
    "description": "Реализовать CRUD",
    "is_important": "True",
    "is_urgent": "False",
}


class TestCRUD(unittest.TestCase):
    def setUp(self):
        self.store = patch.object(database, "tasks_db", database.make_initial_tasks())
        self.store.start()
        self.addCleanup(self.store.stop)

    def test_root(self):
        self.assertEqual(client.get("/").json()["version"], "1.2.0")

    def test_list(self):
        self.assertEqual(client.get(f"{API}/tasks").json()["count"], 4)

    def test_all_quadrants(self):
        for quadrant in ("Q1", "Q2", "Q3", "Q4"):
            with self.subTest(quadrant=quadrant):
                response = client.get(f"{API}/tasks/quadrant/{quadrant}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], 1)

    def test_invalid_quadrant(self):
        self.assertEqual(client.get(f"{API}/tasks/quadrant/Q7").status_code, 400)

    def test_statuses(self):
        for status, count in (("completed", 1), ("pending", 3)):
            with self.subTest(status=status):
                self.assertEqual(client.get(f"{API}/tasks/status/{status}").json()["count"], count)

    def test_unknown_status(self):
        self.assertEqual(client.get(f"{API}/tasks/status/unknown").status_code, 404)

    def test_search(self):
        for q, count in (("проект", 2), ("ПРОЕКТ", 2), ("сериал", 1), ("лекция", 1)):
            with self.subTest(query=q):
                self.assertEqual(client.get(f"{API}/tasks/search", params={"q": q}).json()["count"], count)

    def test_search_errors(self):
        for q, code in (("a", 422), ("  ", 422), ("несуществующее", 404)):
            with self.subTest(query=q):
                self.assertEqual(client.get(f"{API}/tasks/search", params={"q": q}).status_code, code)
        self.assertEqual(client.get(f"{API}/tasks/search").status_code, 422)

    def test_each_id(self):
        for task_id in range(1, 5):
            with self.subTest(task_id=task_id):
                response = client.get(f"{API}/tasks/{task_id}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["id"], task_id)
                self.assertIn("created_at", response.json())

    def test_get_errors(self):
        self.assertEqual(client.get(f"{API}/tasks/999").status_code, 404)
        self.assertEqual(client.get(f"{API}/tasks/abc").status_code, 422)

    def test_stats_initial(self):
        response = client.get(f"{API}/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data, {"total_tasks":4, "by_quadrant":{"Q1":1,"Q2":1,"Q3":1,"Q4":1},
                                "by_status":{"completed":1,"pending":3}})
        self.assertEqual(client.post(f"{API}/stats").status_code, 405)

    def test_create(self):
        response = client.post(f"{API}/tasks", json=VALID)
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["id"], 5)
        self.assertEqual(data["quadrant"], "Q2")
        self.assertIs(data["is_important"], True)
        self.assertIs(data["is_urgent"], False)
        self.assertIs(data["completed"], False)
        self.assertIsNone(data["completed_at"])
        self.assertEqual(client.get(f"{API}/tasks/5").json(), data)

    def test_create_without_description(self):
        response = client.post(f"{API}/tasks", json={
            "title":"Тест описания", "is_important":True, "is_urgent":True})
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["description"])
        self.assertEqual(client.get(f"{API}/tasks/search", params={"q":"проект"}).status_code, 200)

    def test_create_validation(self):
        variants = [
            {"description": "Забыли название", "quadrant": "Q1"},
            {**VALID, "title": ""},
            {**VALID, "title": "А"},
            {**VALID, "title": " " * 4},
            {**VALID, "title": "A" * 101},
            {**VALID, "is_important": "not-a-boolean"},
            {**VALID, "wrong_field": 123},
            {**VALID, "description": "A" * 501},
        ]
        for value in variants:
            with self.subTest(value=value):
                self.assertEqual(client.post(f"{API}/tasks", json=value).status_code, 422)
        self.assertEqual(client.get(f"{API}/tasks").json()["count"], 4)

    def test_put_recalculates_quadrant(self):
        response = client.put(f"{API}/tasks/1", json={"title":"Обновленная задача","is_important":False})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["quadrant"], "Q3")
        self.assertEqual(data["title"], "Обновленная задача")
        self.assertTrue(data["is_urgent"])
        self.assertEqual(data["description"], "Подготовить API к сдаче практической работы")

    def test_put_clear_description(self):
        response = client.put(f"{API}/tasks/1", json={"description":None})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["description"])

    def test_put_errors(self):
        for body in ({"title":"A"}, {"title":None}, {"is_urgent":"invalid"}, {"completed":None}):
            with self.subTest(body=body):
                self.assertEqual(client.put(f"{API}/tasks/1", json=body).status_code, 422)
        self.assertEqual(client.put(f"{API}/tasks/999", json={"title":"Новая задача"}).status_code, 404)

    def test_complete_and_repeat(self):
        one = client.patch(f"{API}/tasks/1/complete")
        self.assertEqual(one.status_code, 200)
        self.assertTrue(one.json()["completed"])
        self.assertIsNotNone(one.json()["completed_at"])
        self.assertEqual(client.patch(f"{API}/tasks/1/complete").json()["completed_at"], one.json()["completed_at"])

    def test_reopen(self):
        client.patch(f"{API}/tasks/1/complete")
        response = client.put(f"{API}/tasks/1", json={"completed":False})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["completed"])
        self.assertIsNone(response.json()["completed_at"])

    def test_patch_not_found(self):
        self.assertEqual(client.patch(f"{API}/tasks/999/complete").status_code, 404)

    def test_delete(self):
        response = client.delete(f"{API}/tasks/1")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.assertEqual(client.get(f"{API}/tasks/1").status_code, 404)
        self.assertEqual(client.delete(f"{API}/tasks/1").status_code, 404)

    def test_stats_after_crud(self):
        result = client.post(f"{API}/tasks", json=VALID).json()
        self.assertEqual(client.get(f"{API}/stats").json()["total_tasks"], 5)
        self.assertEqual(client.get(f"{API}/stats").json()["by_quadrant"]["Q2"], 2)
        client.patch(f"{API}/tasks/{result['id']}/complete")
        self.assertEqual(client.get(f"{API}/stats").json()["by_status"]["completed"], 2)
        client.delete(f"{API}/tasks/{result['id']}")
        self.assertEqual(client.get(f"{API}/stats").json()["total_tasks"], 4)


if __name__ == "__main__":
    unittest.main()
