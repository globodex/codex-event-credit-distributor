from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from prepare_distribution import ValidationError, prepare_distribution  # noqa: E402


class PrepareDistributionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_csv(self, name: str, headers: list[str], rows: list[list[str]]) -> Path:
        path = self.root / name
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows)
        return path

    def attendees(self, rows: list[list[str]] | None = None) -> Path:
        return self.write_csv(
            "attendees.csv",
            ["name", "first_name", "email"],
            rows
            or [
                ["Ada Example", "Ada", "ada@example.com"],
                ["Grace Example", "Grace", "grace@example.com"],
            ],
        )

    def credits(self, rows: list[list[str]] | None = None) -> Path:
        return self.write_csv(
            "credits.csv",
            ["assigned_code_or_url", "newly_allocated"],
            rows
            or [
                ["chatgpt.com/codex/p/TESTCREDIT00000001", "true"],
                ["https://chatgpt.com/codex/p/TESTCREDIT00000002", "yes"],
                ["https://chatgpt.com/codex/p/TESTCREDIT00000003", "1"],
            ],
        )

    def prepare(self, output_name: str = "output", **kwargs: object) -> dict[str, object]:
        attendees_path = kwargs.pop("attendees_path", None)
        credits_path = kwargs.pop("credits_path", None)
        if attendees_path is None:
            attendees_path = self.attendees()
        if credits_path is None:
            credits_path = self.credits()
        return prepare_distribution(
            attendees_path=attendees_path,
            credits_path=credits_path,
            output_dir=self.root / output_name,
            event_name="Codex Community test meetup",
            sender_name="Arafat Tehsin",
            sender_website="arafattehsin.com",
            **kwargs,
        )

    def test_happy_path_creates_review_files_without_email(self) -> None:
        summary = self.prepare()
        self.assertEqual(summary["allocated_count"], 2)
        self.assertEqual(summary["unused_credit_count"], 1)
        self.assertEqual(summary["email_action"], "none")

        output = self.root / "output"
        with (output / "allocation.csv").open(encoding="utf-8") as handle:
            allocation = list(csv.DictReader(handle))
        previews = json.loads((output / "draft-previews.json").read_text(encoding="utf-8"))
        self.assertEqual([row["email"] for row in allocation], ["ada@example.com", "grace@example.com"])
        self.assertEqual(len({row["credit_url"] for row in allocation}), 2)
        self.assertIn("Codex Community test meetup", previews[0]["body"])
        self.assertIn("Arafat Tehsin", previews[0]["body"])
        self.assertIn("https://arafattehsin.com", previews[0]["body"])

    def test_duplicate_attendee_email_is_rejected(self) -> None:
        attendees = self.attendees(
            [["Ada", "Ada", "ada@example.com"], ["Ada Again", "Ada", "ADA@example.com"]]
        )
        with self.assertRaisesRegex(ValidationError, "Duplicate attendee email"):
            self.prepare(attendees_path=attendees)

    def test_duplicate_credit_url_is_rejected(self) -> None:
        credits = self.credits(
            [["chatgpt.com/codex/p/DUPLICATECREDIT001", "true"], ["https://chatgpt.com/codex/p/DUPLICATECREDIT001", "true"]]
        )
        with self.assertRaisesRegex(ValidationError, "Duplicate credit URL"):
            self.prepare(credits_path=credits)

    def test_insufficient_credit_urls_is_rejected(self) -> None:
        credits = self.credits([["chatgpt.com/codex/p/ONLYONECREDIT0001", "true"]])
        with self.assertRaisesRegex(ValidationError, "Not enough credit URLs"):
            self.prepare(credits_path=credits)

    def test_invalid_credit_host_is_rejected(self) -> None:
        credits = self.credits([["https://example.com/codex/p/NOTACREDIT000001", "true"]])
        with self.assertRaisesRegex(ValidationError, "https://chatgpt.com"):
            self.prepare(credits_path=credits)

    def test_credit_url_query_is_rejected(self) -> None:
        credits = self.credits(
            [["https://chatgpt.com/codex/p/TESTCREDIT00000001?recipient=ada", "true"]]
        )
        with self.assertRaisesRegex(ValidationError, "query text"):
            self.prepare(credits_path=credits)

    def test_multiline_subject_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValidationError, "single line"):
            self.prepare(subject="Credits ready\nBcc: unintended@example.com")

    def test_inactive_credit_rows_are_skipped(self) -> None:
        credits = self.credits(
            [
                ["chatgpt.com/codex/p/INACTIVECREDIT001", "false"],
                ["chatgpt.com/codex/p/ACTIVECREDIT000001", "true"],
                ["chatgpt.com/codex/p/ACTIVECREDIT000002", "true"],
            ]
        )
        summary = self.prepare(credits_path=credits)
        self.assertEqual(summary["allocated_count"], 2)
        self.assertEqual(summary["unused_credit_count"], 0)

    def test_batch_id_is_deterministic(self) -> None:
        attendees = self.attendees()
        credits = self.credits()
        first = self.prepare("first", attendees_path=attendees, credits_path=credits)
        second = self.prepare("second", attendees_path=attendees, credits_path=credits)
        self.assertEqual(first["batch_id"], second["batch_id"])

    def test_existing_output_requires_explicit_overwrite(self) -> None:
        attendees = self.attendees()
        credits = self.credits()
        self.prepare(attendees_path=attendees, credits_path=credits)
        with self.assertRaisesRegex(ValidationError, "Output already exists"):
            self.prepare(attendees_path=attendees, credits_path=credits)


if __name__ == "__main__":
    unittest.main()
