from datetime import date, datetime, timedelta, timezone
import sqlite3
import unittest

from sampheas_ai.assistant import InterviewAssistant, load_assistant
from sampheas_ai.feedback import normalize
from sampheas_ai.verified_examples import worked_examples


class VerifiedExampleTests(unittest.TestCase):
    def setUp(self):
        self.examples = worked_examples()

    def test_confirmed_and_ambiguous_date_examples(self):
        date_examples = {
            "date_normalize": [("07/24/2024", "%m/%d/%Y"), ("24/07/2024", "%d/%m/%Y")],
            "date_ambiguous": [("05/11/2024", "%m/%d/%Y"), ("05/11/2024", "%d/%m/%Y")],
        }
        for topic, inputs in date_examples.items():
            answer = self.examples[topic].answer
            for raw, convention in inputs:
                self.assertIn(datetime.strptime(raw, convention).date().isoformat(), answer)
        self.assertEqual(date.fromisoformat("2028-02-29").day, 29)
        with self.assertRaises(ValueError):
            date.fromisoformat("2027-02-29")
        answer = self.examples["date_validate"].answer
        self.assertIn("2028-02-29", answer)
        self.assertIn("2027-02-29", answer)

        source = datetime.fromisoformat("2026-09-15T20:10:00+00:00")
        local = source.astimezone(timezone(timedelta(hours=7)))
        self.assertEqual(local.isoformat(), "2026-09-16T03:10:00+07:00")
        khmer = normalize(self.examples["date_timezone"].answer)
        self.assertIn(local.strftime("%H:%M"), khmer)
        self.assertIn(f"ថ្ងៃទី {local.day}", khmer)

    def test_worked_calculations(self):
        calculations = {
            "combined_rate": f"{(8 + 7) / (10 + 40):.0%}",
            "observation_window": f"{3 / 20:.0%}",
            "unit_conversion": f"{750 / 1000:g} L",
            "schedule_capacity": f"{4 * 17 + 3 * 3} នាទី",
        }
        for topic, expected in calculations.items():
            with self.subTest(topic=topic):
                self.assertIn(expected.casefold(), normalize(self.examples[topic].answer))
        available = 70 - 6 - 4
        self.assertLessEqual(3 * 17 + 2 * 3, available)
        self.assertGreater(4 * 17 + 3 * 3, available)

    def test_sql_example_includes_zero_and_excludes_next_month(self):
        query = self.examples["sql_zero_count"].answer.split("```sql\n")[1].split("```")[0]
        with sqlite3.connect(":memory:") as connection:
            connection.executescript("""
                CREATE TABLE departments (department_id INTEGER);
                CREATE TABLE tickets (ticket_id INTEGER, department_id INTEGER, created_at TEXT);
                INSERT INTO departments VALUES (1), (2), (3);
                INSERT INTO tickets VALUES (11, 1, '2025-01-01'), (12, 1, '2025-01-31'),
                    (13, 1, '2025-02-01'), (14, 2, '2024-12-31');
            """)
            self.assertEqual(connection.execute(query).fetchall(), [(1, 2), (2, 0), (3, 0)])

    def test_assistant_includes_one_worked_example_for_the_actual_task(self):
        references = load_assistant("legacy").references
        normal = InterviewAssistant(references, retrieval="legacy")
        augmented = InterviewAssistant(references, retrieval="legacy", verified_examples=True)
        question = "តើបម្លែង 02/17/2028 ទៅ ISO ដូចម្តេច បើវាជា MM/DD/YYYY?"
        original = normal.prepare(question, "junior_data_analyst")
        revised = augmented.prepare(question, "junior_data_analyst")
        self.assertEqual(revised.context[:-1], original.context)
        self.assertEqual(revised.context[-1].id, "VX-001")
        self.assertEqual(
            revised.messages[1]["content"].partition("User's question\n")[2],
            original.messages[1]["content"].partition("User's question\n")[2],
        )
        unrelated = "តើអ្នកអាចប្រាប់អំពីបទពិសោធន៍ការងាររបស់អ្នកទេ?"
        self.assertEqual(augmented.prepare(unrelated), normal.prepare(unrelated))
