#!/usr/bin/env python3
"""Validate attendees and Codex credit links, then create review artifacts.

This script deliberately has no email integration. Email drafting and sending are
performed by Codex through an authorized connector after human review.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit


DEFAULT_SUBJECT = "Your Codex credits are ready"
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
CREDIT_PATH_RE = re.compile(r"^/codex/p/[A-Za-z0-9]+/?$")
TRUE_VALUES = {"1", "true", "yes", "y"}
URL_COLUMNS = ("assigned_code_or_url", "credit_url", "url", "link")
OUTPUT_FILES = ("allocation.csv", "draft-previews.json", "summary.json")


class ValidationError(ValueError):
    """Raised when inputs cannot be safely allocated."""


@dataclass(frozen=True)
class Attendee:
    name: str
    first_name: str
    email: str


@dataclass(frozen=True)
class Assignment:
    attendee: Attendee
    credit_url: str


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.is_file():
        raise ValidationError(f"CSV file not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValidationError(f"CSV has no header row: {path}")
        headers = [str(header).strip().lower() for header in reader.fieldnames]
        if len(headers) != len(set(headers)):
            raise ValidationError(f"CSV contains duplicate headers: {path}")
        rows: list[dict[str, str]] = []
        for raw in reader:
            row = {
                str(key).strip().lower(): str(value or "").strip()
                for key, value in raw.items()
                if key is not None
            }
            if any(row.values()):
                rows.append(row)
    return headers, rows


def load_attendees(path: Path) -> list[Attendee]:
    headers, rows = _read_csv(path)
    missing = {"name", "email"} - set(headers)
    if missing:
        raise ValidationError(
            f"Attendee CSV is missing required column(s): {', '.join(sorted(missing))}"
        )
    if not rows:
        raise ValidationError("Attendee CSV contains no data rows")

    attendees: list[Attendee] = []
    seen: set[str] = set()
    for index, row in enumerate(rows, start=2):
        name = row.get("name", "").strip()
        email = row.get("email", "").strip().lower()
        first_name = row.get("first_name", "").strip() or (name.split()[0] if name else "")
        if not name:
            raise ValidationError(f"Attendee row {index} has a blank name")
        if not first_name:
            raise ValidationError(f"Attendee row {index} has a blank first name")
        if not EMAIL_RE.fullmatch(email):
            raise ValidationError(f"Attendee row {index} has an invalid email address")
        if email in seen:
            raise ValidationError(f"Duplicate attendee email: {email}")
        seen.add(email)
        attendees.append(Attendee(name=name, first_name=first_name, email=email))
    return attendees


def normalize_credit_url(value: str) -> str:
    candidate = value.strip()
    if not candidate:
        raise ValidationError("Credit URL is blank")
    if "://" not in candidate:
        candidate = f"https://{candidate}"
    parsed = urlsplit(candidate)
    if parsed.scheme.lower() != "https" or parsed.netloc.lower() != "chatgpt.com":
        raise ValidationError("Credit URLs must use https://chatgpt.com")
    if not CREDIT_PATH_RE.fullmatch(parsed.path):
        raise ValidationError("Credit URL must use the /codex/p/<token> path")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValidationError("Credit URL contains an invalid port") from exc
    if parsed.query or parsed.fragment or parsed.username or parsed.password or port:
        raise ValidationError("Credit URL must not contain credentials, query text, or fragments")
    path = parsed.path.rstrip("/")
    return urlunsplit(("https", "chatgpt.com", path, "", ""))


def load_credit_urls(path: Path) -> list[str]:
    headers, rows = _read_csv(path)
    url_column = next((column for column in URL_COLUMNS if column in headers), None)
    if not url_column:
        raise ValidationError(
            "Credit CSV needs one URL column: " + ", ".join(URL_COLUMNS)
        )
    if not rows:
        raise ValidationError("Credit CSV contains no data rows")

    urls: list[str] = []
    seen: set[str] = set()
    for index, row in enumerate(rows, start=2):
        if "newly_allocated" in headers:
            allocated = row.get("newly_allocated", "").strip().lower()
            if allocated not in TRUE_VALUES:
                continue
        try:
            url = normalize_credit_url(row.get(url_column, ""))
        except ValidationError as exc:
            raise ValidationError(f"Credit row {index}: {exc}") from exc
        if url in seen:
            raise ValidationError(f"Duplicate credit URL on row {index}")
        seen.add(url)
        urls.append(url)
    if not urls:
        raise ValidationError("Credit CSV contains no usable newly allocated URLs")
    return urls


def normalize_website(value: str) -> str:
    candidate = value.strip()
    if not candidate:
        return ""
    if "://" not in candidate:
        candidate = f"https://{candidate}"
    parsed = urlsplit(candidate)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValidationError("Sender website must be a valid HTTPS URL")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValidationError("Sender website contains an invalid port") from exc
    if parsed.username or parsed.password or parsed.query or parsed.fragment or port:
        raise ValidationError(
            "Sender website must not contain credentials, a port, query text, or fragments"
        )
    return urlunsplit(("https", parsed.netloc.lower(), parsed.path.rstrip("/"), "", ""))


def build_body(
    first_name: str,
    event_name: str,
    credit_url: str,
    sender_name: str,
    sender_website: str,
) -> str:
    event = event_name.strip().rstrip(".")
    signature = sender_name.strip()
    if sender_website:
        signature += f"\n{sender_website}"
    return (
        f"Hi {first_name},\n\n"
        f"Thank you for joining us at the {event}.\n\n"
        "Here is your individual link to claim your Codex credits:\n\n"
        f"{credit_url}\n\n"
        "This link has been allocated specifically to you, so please don’t share or forward it.\n\n"
        "If you have any trouble accessing it, please reply to this email.\n\n"
        f"Best,\n{signature}"
    )


def calculate_batch_id(
    assignments: Iterable[Assignment],
    event_name: str,
    sender_name: str,
    sender_website: str,
    subject: str,
) -> str:
    payload = {
        "event_name": event_name,
        "sender_name": sender_name,
        "sender_website": sender_website,
        "subject": subject,
        "assignments": [
            {"email": item.attendee.email, "credit_url": item.credit_url}
            for item in assignments
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def _check_output_paths(output_dir: Path, overwrite: bool) -> None:
    collisions = [name for name in OUTPUT_FILES if (output_dir / name).exists()]
    if collisions and not overwrite:
        raise ValidationError(
            "Output already exists; use a new directory or --overwrite: "
            + ", ".join(collisions)
        )


def prepare_distribution(
    attendees_path: Path,
    credits_path: Path,
    output_dir: Path,
    event_name: str,
    sender_name: str,
    sender_website: str = "",
    subject: str = DEFAULT_SUBJECT,
    overwrite: bool = False,
) -> dict[str, object]:
    event_name = event_name.strip()
    sender_name = sender_name.strip()
    subject = subject.strip()
    if not event_name:
        raise ValidationError("Event name cannot be blank")
    if not sender_name:
        raise ValidationError("Sender name cannot be blank")
    if not subject:
        raise ValidationError("Subject cannot be blank")
    if "\r" in subject or "\n" in subject:
        raise ValidationError("Subject must be a single line")
    sender_website = normalize_website(sender_website)

    attendees = load_attendees(attendees_path)
    credit_urls = load_credit_urls(credits_path)
    if len(credit_urls) < len(attendees):
        raise ValidationError(
            f"Not enough credit URLs: {len(attendees)} attendees, {len(credit_urls)} usable URLs"
        )

    assignments = [
        Assignment(attendee=attendee, credit_url=credit_urls[index])
        for index, attendee in enumerate(attendees)
    ]
    batch_id = calculate_batch_id(
        assignments, event_name, sender_name, sender_website, subject
    )

    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    _check_output_paths(output_dir, overwrite)

    allocation_path = output_dir / "allocation.csv"
    with allocation_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=(
                "batch_id",
                "name",
                "first_name",
                "email",
                "credit_url",
                "status",
            ),
        )
        writer.writeheader()
        for item in assignments:
            writer.writerow(
                {
                    "batch_id": batch_id,
                    "name": item.attendee.name,
                    "first_name": item.attendee.first_name,
                    "email": item.attendee.email,
                    "credit_url": item.credit_url,
                    "status": "prepared",
                }
            )

    previews = [
        {
            "batch_id": batch_id,
            "to": item.attendee.email,
            "subject": subject,
            "body": build_body(
                item.attendee.first_name,
                event_name,
                item.credit_url,
                sender_name,
                sender_website,
            ),
            "credit_url": item.credit_url,
        }
        for item in assignments
    ]
    preview_path = output_dir / "draft-previews.json"
    preview_path.write_text(
        json.dumps(previews, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    summary: dict[str, object] = {
        "batch_id": batch_id,
        "event_name": event_name,
        "subject": subject,
        "attendee_count": len(attendees),
        "allocated_count": len(assignments),
        "unused_credit_count": len(credit_urls) - len(assignments),
        "email_action": "none",
        "output_files": [str(output_dir / name) for name in OUTPUT_FILES],
    }
    summary_path = output_dir / "summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate and map Codex event credits. This command creates local review "
            "files only and never drafts or sends email."
        )
    )
    parser.add_argument("--attendees", type=Path, required=True)
    parser.add_argument("--credits", type=Path, required=True)
    parser.add_argument("--event-name", required=True)
    parser.add_argument("--sender-name", required=True)
    parser.add_argument("--sender-website", default="")
    parser.add_argument("--subject", default=DEFAULT_SUBJECT)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        summary = prepare_distribution(
            attendees_path=args.attendees,
            credits_path=args.credits,
            output_dir=args.output_dir,
            event_name=args.event_name,
            sender_name=args.sender_name,
            sender_website=args.sender_website,
            subject=args.subject,
            overwrite=args.overwrite,
        )
    except ValidationError as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
