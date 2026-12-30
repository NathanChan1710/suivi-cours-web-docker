"""Import the supplied course totals via the running API. Existing other fields are preserved."""
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("--api", default="http://localhost:8001")
args = parser.parse_args()
base = args.api.rstrip("/")

def request(path, method="GET", data=None):
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Content-Type": "application/json"} if body else {}
    with urlopen(Request(base + path, data=body, headers=headers, method=method)) as response:
        return json.load(response)

courses = request("/api/courses")
by_title = {course["title"].strip().casefold(): course for course in courses}
rows = json.loads((Path(__file__).resolve().parents[1] / "data/courses.json").read_text())
for row in rows:
    existing = by_title.get(row["title"].strip().casefold())
    if existing:
        request(f"/api/courses/{existing['id']}", "PATCH", {
            key: row[key] for key in ("completed_lessons", "total_lessons")
        })
        print("Mis à jour", row["title"])
    else:
        request("/api/courses", "POST", row)
        print("Créé", row["title"])
