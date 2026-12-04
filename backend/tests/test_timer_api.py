import tempfile
import unittest
from pathlib import Path

from app import create_app


class TimerApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app(Path(self.temp_dir.name) / "api.db")
        self.app.config.update(TESTING=True)
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_timer(self, name="API timer", seconds=60):
        response = self.client.post(
            "/api/timers",
            json={"name": name, "duration_seconds": seconds},
        )
        self.assertEqual(response.status_code, 201)
        return response.get_json()["timer"]

    def test_control_endpoints_and_live_list(self):
        first = self.create_timer("First")
        second = self.create_timer("Second")

        started = self.client.post(f"/api/timers/{first['id']}/start")
        self.assertEqual(started.status_code, 200)
        self.assertEqual(started.get_json()["timer"]["status"], "Running")

        self.client.post(f"/api/timers/{second['id']}/start")
        running = self.client.get("/api/timers?status=Running")
        self.assertEqual(len(running.get_json()), 2)

        paused = self.client.post(f"/api/timers/{first['id']}/pause")
        self.assertEqual(paused.status_code, 200)
        self.assertEqual(paused.get_json()["timer"]["status"], "Paused")

        resumed = self.client.post(f"/api/timers/{first['id']}/resume")
        self.assertEqual(resumed.status_code, 200)
        reset = self.client.post(f"/api/timers/{first['id']}/reset")
        self.assertEqual(reset.status_code, 200)
        self.assertEqual(reset.get_json()["timer"]["status"], "Ready")
        self.assertEqual(reset.get_json()["timer"]["remaining_seconds"], 60)

    def test_edit_validation_and_running_duration_conflict(self):
        timer = self.create_timer()
        self.client.post(f"/api/timers/{timer['id']}/start")

        rename = self.client.patch(
            f"/api/timers/{timer['id']}", json={"name": "Renamed"}
        )
        self.assertEqual(rename.status_code, 200)
        self.assertEqual(rename.get_json()["timer"]["name"], "Renamed")

        duration_conflict = self.client.patch(
            f"/api/timers/{timer['id']}",
            json={"duration_seconds": 30},
        )
        self.assertEqual(duration_conflict.status_code, 409)

        empty_update = self.client.patch(
            f"/api/timers/{timer['id']}", json={}
        )
        self.assertEqual(empty_update.status_code, 400)

        invalid_name = self.client.patch(
            f"/api/timers/{timer['id']}", json={"name": "  "}
        )
        self.assertEqual(invalid_name.status_code, 400)

        missing = self.client.patch("/api/timers/999", json={"name": "Missing"})
        self.assertEqual(missing.status_code, 404)

    def test_invalid_status_filter_and_wrong_control_state(self):
        timer = self.create_timer()
        invalid_filter = self.client.get("/api/timers?status=Unknown")
        self.assertEqual(invalid_filter.status_code, 400)

        pause_ready = self.client.post(f"/api/timers/{timer['id']}/pause")
        self.assertEqual(pause_ready.status_code, 409)

        missing = self.client.post("/api/timers/999/start")
        self.assertEqual(missing.status_code, 404)

    def test_category_defaults_custom_category_and_length_limit(self):
        default = self.create_timer()
        self.assertEqual(default["category"], "General")
        self.client.post("/api/categories", json={"name": "Reading"})

        created = self.client.post(
            "/api/timers",
            json={"name": "Custom", "duration_seconds": 60, "category": "Reading"},
        )
        self.assertEqual(created.status_code, 201)
        timer = created.get_json()["timer"]
        self.assertEqual(timer["category"], "Reading")

        invalid = self.client.post(
            "/api/timers",
            json={"name": "Too long", "duration_seconds": 60, "category": "x" * 31},
        )
        self.assertEqual(invalid.status_code, 400)

        self.client.post("/api/categories", json={"name": "Reading group"})
        edited = self.client.patch(
            f"/api/timers/{timer['id']}", json={"category": "Reading group"}
        )
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.get_json()["timer"]["category"], "Reading group")

        bad_edit = self.client.patch(
            f"/api/timers/{timer['id']}", json={"category": " "}
        )
        self.assertEqual(bad_edit.status_code, 400)

        listed = self.client.get("/api/timers").get_json()
        self.assertEqual([t["category"] for t in listed], ["General", "Reading group"])

    def test_create_and_delete_category_also_deletes_its_timers(self):
        created_category = self.client.post(
            "/api/categories", json={"name": "Revision"}
        )
        self.assertEqual(created_category.status_code, 201)
        category = created_category.get_json()["category"]
        self.assertTrue(category["color"])

        timer_response = self.client.post(
            "/api/timers",
            json={
                "name": "Revision timer",
                "duration_seconds": 60,
                "category": "Revision",
            },
        )
        self.assertEqual(timer_response.status_code, 201)
        timer = timer_response.get_json()["timer"]
        deleted = self.client.delete(
            "/api/categories", json={"name": "Revision"}
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get("/api/timers").get_json(), [])
        self.assertNotIn(
            "Revision",
            [category["name"] for category in self.client.get("/api/categories").get_json()],
        )
        self.assertTrue(timer["category_color"])

        protected = self.client.delete(
            "/api/categories", json={"name": "General"}
        )
        self.assertEqual(protected.status_code, 400)
        deleted_default = self.client.delete(
            "/api/categories", json={"name": "Homework"}
        )
        self.assertEqual(deleted_default.status_code, 200)
        self.assertNotIn(
            "Homework",
            [item["name"] for item in self.client.get("/api/categories").get_json()],
        )

    def test_create_timer_validates_name_and_duration(self):
        invalid_name = self.client.post(
            "/api/timers",
            json={"name": "  ", "duration_seconds": 60},
        )
        self.assertEqual(invalid_name.status_code, 400)

        invalid_duration = self.client.post(
            "/api/timers",
            json={"name": "Timer", "duration_seconds": True},
        )
        self.assertEqual(invalid_duration.status_code, 400)

    def test_delete_timer_and_return_not_found_for_missing_timer(self):
        timer = self.create_timer()

        deleted = self.client.delete(f"/api/timers/{timer['id']}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(
            deleted.get_json()["message"],
            "Timer deleted.",
        )
        self.assertEqual(self.client.get("/api/timers").get_json(), [])

        missing = self.client.delete("/api/timers/999")
        self.assertEqual(missing.status_code, 404)


if __name__ == "__main__":
    unittest.main()
