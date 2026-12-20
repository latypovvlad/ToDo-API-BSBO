import unittest
from datetime import date, timedelta
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from database import get_async_session
from deadlines import deadline_values, moscow_today
from main import app
from models import Base, Task, User, UserRole
from auth_utils import access_token
import os, secrets


class TestDeadlineRules(unittest.TestCase):
    def test_boundary(self):
        today = date(2026, 12, 14)
        for offset, urgent, quadrant in ((-1, True, "Q1"), (0, True, "Q1"),
                                         (3, True, "Q1"), (4, False, "Q2")):
            with self.subTest(offset=offset):
                self.assertEqual(deadline_values(today + timedelta(days=offset), True, today),
                                 (offset, urgent, quadrant))

    def test_low_importance(self):
        today = date(2026, 12, 14)
        self.assertEqual(deadline_values(today + timedelta(days=3), False, today), (3, True, "Q3"))
        self.assertEqual(deadline_values(today + timedelta(days=4), False, today), (4, False, "Q4"))

    def test_legacy_missing_date(self):
        self.assertEqual(deadline_values(None, True, date(2026, 12, 14)), (None, False, "Q2"))


class TestAPI(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        env = patch.dict(os.environ, {"SECRET_KEY":secrets.token_hex(32)})
        env.start()
        self.addCleanup(env.stop)
        # Тестовая БД SQLite, не облачная БД пользователя.
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:",
            poolclass=StaticPool, execution_options={"schema_translate_map":{"public":None}})
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False)
        self.today = moscow_today()
        async with self.factory() as db:
            first = User(nickname="student",email="first@example.com",hashed_password="unused")
            second = User(nickname="teacher",email="second@example.com",hashed_password="unused",
                          role=UserRole.ADMIN)
            db.add_all([first, second])
            await db.flush()
            db.add(Task(user_id=first.id, title="Alpha legacy task", description=None, is_important=True,
                quadrant_at_write="Q1", deadline_at=None, completed=False))
            await db.commit()
        async def override():
            async with self.factory() as db:
                yield db
        app.dependency_overrides[get_async_session] = override
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.client.headers["Authorization"] = "Bearer " + access_token(first)
        self.admin = {"Authorization": "Bearer " + access_token(second)}

    async def asyncTearDown(self):
        app.dependency_overrides.clear()
        await self.client.aclose()
        await self.engine.dispose()

    def payload(self, offset=3, important=True):
        return {"title":"Alpha deadline task", "description":"Test",
                "is_important": important, "deadline_at":str(self.today + timedelta(days=offset))}

    async def create(self, offset=3, important=True):
        response = await self.client.post("/api/v2/tasks", json=self.payload(offset, important))
        self.assertEqual(response.status_code, 201)
        return response.json()

    async def test_root_and_health(self):
        response = await self.client.get("/")
        self.assertEqual(response.json()["version"], "2.2.0")
        with patch("main.get_engine", return_value=self.engine):
            response = await self.client.get("/health")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["database"], "connected")
        with patch("main.get_engine", side_effect=OSError):
            self.assertEqual((await self.client.get("/health")).status_code, 503)

    async def test_get_list_legacy(self):
        response = await self.client.get("/api/v2/tasks")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIsNone(data[0]["deadline_at"])
        self.assertIsNone(data[0]["days_until_deadline"])
        self.assertEqual(data[0]["quadrant"], "Q2")

    async def test_create_boundaries(self):
        for off, imp, quadrant in ((-1, False, "Q3"),(0, True, "Q1"),
                                   (3, True, "Q1"),(4, True, "Q2"),(7, False, "Q4")):
            with self.subTest(offset=off):
                data = await self.create(off, imp)
                self.assertEqual(data["days_until_deadline"], off)
                self.assertEqual(data["quadrant"], quadrant)

    async def test_get_by_id(self):
        task = await self.create()
        self.assertEqual((await self.client.get(f"/api/v2/tasks/{task['id']}")).json()["id"], task["id"])
        self.assertEqual((await self.client.get("/api/v2/tasks/999")).status_code, 404)

    async def test_post_validation(self):
        for body in (
                     {**self.payload(),"deadline_at":"invalid"},
                     {**self.payload(),"is_urgent":True},
):
            with self.subTest(body=body):
                self.assertEqual((await self.client.post("/api/v2/tasks",json=body)).status_code, 422)

    async def test_quadrant_filter_matches_dynamic(self):
        for off, imp in ((3,True),(4,True),(0,False),(7,False)):
            await self.create(off,imp)
        for quadrant in ("Q1","Q2","Q3","Q4"):
            rows = (await self.client.get(f"/api/v2/tasks/quadrant/{quadrant}")).json()
            self.assertTrue(rows)
            self.assertTrue(all(t["quadrant"] == quadrant for t in rows))
        self.assertEqual((await self.client.get("/api/v2/tasks/quadrant/Q7")).status_code,400)

    async def test_search(self):
        await self.create()
        response = await self.client.get("/api/v2/tasks/search", params={"q":"ALPHA"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()),2)
        self.assertEqual((await self.client.get("/api/v2/tasks/search",params={"q":"a"})).status_code,422)
        self.assertEqual((await self.client.get("/api/v2/tasks/search",params={"q":"zzzxyz"})).status_code,404)

    async def test_put_recalculates(self):
        task = await self.create(3,True)
        response = await self.client.put(f"/api/v2/tasks/{task['id']}",
            json={"deadline_at":str(self.today+timedelta(days=7)),"is_important":False})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["quadrant"],"Q4")
        self.assertEqual(response.json()["days_until_deadline"],7)
        self.assertEqual((await self.client.put(f"/api/v2/tasks/{task['id']}",json={"deadline_at":None})).status_code,200)
        self.assertEqual((await self.client.put("/api/v2/tasks/999",json={"title":"New title"})).status_code,404)

    async def test_patch_and_deadline_stats(self):
        task = await self.create(-1,False)
        rows = (await self.client.get("/api/v2/stats/deadlines")).json()
        self.assertTrue(any(t["days_until_deadline"]==-1 for t in rows))
        response = await self.client.patch(f"/api/v2/tasks/{task['id']}/complete")
        self.assertEqual(response.status_code,200)
        self.assertIsNotNone(response.json()["completed_at"])
        rows = (await self.client.get("/api/v2/stats/deadlines")).json()
        self.assertFalse(any(t["title"]=="Alpha deadline task" for t in rows))
        self.assertEqual((await self.client.patch("/api/v2/tasks/999/complete")).status_code,404)

    async def test_status_and_delete_stats(self):
        task = await self.create()
        response = await self.client.get("/api/v2/tasks/status/pending")
        self.assertEqual(len(response.json()),2)
        self.assertEqual((await self.client.get("/api/v2/tasks/status/unknown")).status_code,404)
        stats = (await self.client.get("/api/v2/stats")).json()
        self.assertEqual(stats["total_tasks"],2)
        self.assertEqual(sum(stats["by_quadrant"].values()),2)
        response = await self.client.delete(f"/api/v2/tasks/{task['id']}")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["id"],task["id"])
        self.assertEqual((await self.client.delete(f"/api/v2/tasks/{task['id']}")).status_code,404)
        self.assertEqual((await self.client.get("/api/v2/stats")).json()["total_tasks"],1)


    async def test_timing(self):
        for d in [0, 5, -1, -2]:
            task = await self.create(d)
            if d in (5, -2):
                await self.client.patch(f"/api/v2/tasks/{task['id']}/complete")
        self.assertEqual(len((await self.client.get("/api/v2/tasks/today")).json()), 1)
        counts = (await self.client.get("/api/v2/stats/timing")).json()
        self.assertEqual(sorted(counts.values()), [1, 1, 1, 1])

    async def test_recalc(self):
        from scheduler import update_task_urgency
        self.assertEqual(await update_task_urgency(self.factory), 1)
        self.assertEqual(await update_task_urgency(self.factory), 0)


    async def test_access(self):
        t = "/api/v2/tasks"
        adm = "/api/v2/admin/users"
        self.assertEqual((await self.client.get(adm)).status_code, 403)
        rows = (await self.client.get(adm, headers=self.admin)).json()
        self.assertEqual([r["task_count"] for r in rows], [1, 0])
        self.assertNotIn("hashed_password", rows[0])
        self.assertEqual((await self.client.delete(t+"/1", headers=self.admin)).status_code,404)
        item = (await self.client.post(t,json=self.payload(0),headers=self.admin)).json()
        self.assertEqual((await self.client.get(f"{t}/{item['id']}")).status_code,404)
        self.assertEqual((await self.client.get(t+"/today")).json(), [])
        self.assertEqual(len((await self.client.get(t+"/today",headers=self.admin)).json()),1)
        for headers, count in [({},1),(self.admin,2)]:
            data = (await self.client.get("/api/v2/stats", headers=headers)).json()
            self.assertEqual(data["total_tasks"], count)
        self.client.headers.clear()
        self.assertEqual((await self.client.get(t)).status_code,401)

    async def test_change_password(self):
        path="/api/v2/auth/"
        password = secrets.token_urlsafe(16)
        new = secrets.token_urlsafe(16)
        body = {"nickname":"tester","email":"tester@example.com","password":password}
        self.assertEqual((await self.client.post(path+"register",json=body)).status_code,201)
        self.assertEqual((await self.client.post(path+"register",json=body)).status_code,400)
        form = {"username":body["email"],"password":password}
        jwt = (await self.client.post(path+"login",data=form)).json()["access_token"]
        self.client.headers["Authorization"] = "Bearer "+jwt
        for old,code in [("wrong",400),(password,200)]:
            result=await self.client.patch(path+"change-password",
                json={"old_password":old,"new_password":new})
            self.assertEqual(result.status_code,code)
        self.assertEqual((await self.client.get(path+"me")).status_code,401)
        self.assertEqual((await self.client.post(path+"login",data=form)).status_code,401)
        form["password"]=new
        self.assertEqual((await self.client.post(path+"login",data=form)).status_code,200)


if __name__ == "__main__":
    unittest.main()
