import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AgentActivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "web/index.html").read_text(encoding="utf-8")
        cls.app = (ROOT / "web/app.js").read_text(encoding="utf-8")
        cls.fixture = json.loads(
            (ROOT / "data/preview.synthetic.json").read_text(encoding="utf-8")
        )

    def test_activity_section_and_project_filter(self):
        for marker in ('id="activity-title"', 'id="activity-project"',
                       'id="activity"', "Atividade dos agentes e handoffs"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)

    def test_handoff_fixture_has_explicit_contract(self):
        handoffs = [event for event in self.fixture["events"] if event["kind"] == "handoff"]
        self.assertGreaterEqual(len(handoffs), 1)
        for event in handoffs:
            for field in ("from_role", "to_role", "handoff_state", "work_item"):
                self.assertTrue(event[field])

    def test_activity_is_sorted_filtered_and_read_only(self):
        for marker in ("function activity(data, project", "event.from_role",
                       "event.to_role", "event.handoff_state", "event.work_item",
                       "Date.parse(b.at) - Date.parse(a.at)"):
            self.assertIn(marker, self.app)
        self.assertIn("activity(data, e.target.value)", self.app)
        for marker in ('event.kind !== "event" && event.kind !== "handoff"',
                       "Number.isFinite(Date.parse(event.at))",
                       'typeof event[field] !== "string"'):
            self.assertIn(marker, self.app)
        self.assertNotIn("innerHTML", self.app)
        self.assertNotIn("insertAdjacentHTML", self.app)
        self.assertNotRegex(self.app, r"https?://")

    def test_fixture_events_reference_known_projects(self):
        projects = {project["name"] for project in self.fixture["projects"]}
        self.assertTrue(self.fixture["events"])
        for event in self.fixture["events"]:
            self.assertIn(event["project"], projects)
            self.assertTrue(event["id"])
            self.assertTrue(event["at"])
