from dataclasses import dataclass
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import re
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int


class ContributionPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.labels = {}
        self.heading = ""
        self.capture = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "td" and "data-date" in fields:
            key = fields["id"]
            if key in self.cells:
                raise ValueError("Duplicate calendar cell")
            self.cells[key] = (
                date.fromisoformat(fields["data-date"]),
                int(fields["data-level"]),
            )
        elif tag == "tool-tip" and "for" in fields:
            self.capture = fields["for"]
        elif tag == "h2" and fields.get("id") == "js-contribution-activity-description":
            self.capture = "heading"

    def handle_data(self, text):
        if self.capture == "heading":
            self.heading += text
        elif self.capture:
            self.labels[self.capture] = self.labels.get(self.capture, "") + text

    def handle_endtag(self, tag):
        if tag in ("tool-tip", "h2"):
            self.capture = None

    def calendar(self):
        days = []
        for key, (day, level) in self.cells.items():
            count = parse_count(self.labels.get(key, ""))
            days.append(Day(day, count, level))
        days.sort(key=lambda entry: entry.date)
        return days, parse_count(self.heading)


def parse_count(text):
    match = re.match(r"(No|[0-9][0-9,]*)\s+contributions?\b", text.strip(), re.I)
    if not match:
        raise ValueError("Missing or unrecognized GitHub contribution count")
    value = match[1].lower().replace(",", "")
    return 0 if value == "no" else int(value)


def validate_calendar(days, total, today):
    if not 365 <= len(days) <= 371 or days[0].date.weekday() != 6:
        raise ValueError("Expected a full calendar starting on Sunday")
    if abs((today - days[-1].date).days) > 1:
        raise ValueError("Calendar is out of date")
    for index, entry in enumerate(days):
        if (entry.date - days[0].date).days != index:
            raise ValueError("Missing or repeated calendar day")
        if (
            not 0 <= entry.level <= 4
            or entry.count < 0
            or bool(entry.count) != bool(entry.level)
        ):
            raise ValueError("Count and contribution level disagree")
    if sum(entry.count for entry in days) != total:
        raise ValueError("Daily counts do not match GitHub’s displayed total")


def fetch_calendar():
    request = Request(
        "https://github.com/users/KoishiID/contributions",
        headers={
            "User-Agent": "Pudding-Express/1.0",
            "Accept-Language": "en-US",
        },
    )
    with urlopen(request, timeout=30) as response:
        html = response.read().decode("utf-8")
    page = ContributionPage()
    page.feed(html)
    page.close()
    days, total = page.calendar()
    # Keep the last good images if the calendar is incomplete.
    validate_calendar(days, total, datetime.now(timezone.utc).date())
    print(f"Public calendar: {days[0].date} to {days[-1].date}, {total} contributions")
    return days
