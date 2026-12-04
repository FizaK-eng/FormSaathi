"""FormSaathi local scholarship preparation workspace. Run python formsaathi.py --help."""
import argparse
import json
import sqlite3
from pathlib import Path

# Program references describe the cited workflow. Intake and current dates need
# confirmation from the provider before preparing a live application.
PROGRAMS = {
    "hec": ("HEC Need-Based Scholarship", "Pakistan", "https://www.hec.gov.pk/english/scholarshipsgrants/NBS/Pages/How-To-Apply.aspx",
            ["Get the current form from the university financial aid office.", "Prepare the form and supporting documents for the university office."]),
    "mext-ug": ("MEXT Undergraduate", "Japan", "https://www.pk.emb-japan.go.jp/itpr_en/MEXT_Undergrad_Scholarship.html",
                ["Check the intake and download its undergraduate forms and guidelines."]),
    "mext-research": ("MEXT Research", "Japan", "https://www.pk.emb-japan.go.jp/itpr_en/MEXT_Research_Scholarship.html",
                      ["Check the research intake and download its application materials."]),
    "erasmus": ("Erasmus Mundus Joint Masters", "Europe", "https://erasmus-plus.ec.europa.eu/opportunities/individuals/students/erasmus-mundus-joint-masters",
               ["Choose a specific master's programme.", "Check the consortium's application instructions."]),
    "hungary": ("Stipendium Hungaricum", "Hungary", "https://www.hec.gov.pk/english/scholarshipsgrants/lao/shsp/Pages/How-to-Apply.aspx",
               ["Confirm the Pakistan call for your intake.", "Check the HEC portal.", "Check the Hungarian portal."]),
    "daad": ("DAAD EPOS", "Germany", "https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database?detail=50076777",
             ["Choose an EPOS course.", "Check that course's submission route and required documents."]),
    "mitacs": ("Mitacs Globalink Research Internship", "Canada", "https://www.mitacs.ca/our-programs/globalink-research-internship-students/",
               ["Check the cohort's Pakistan-specific eligibility and internship application instructions."]),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path.home() / ".formsaathi.sqlite3")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    profile = commands.add_parser("profile")
    for field in ("name", "university", "degree"):
        profile.add_argument("--" + field, required=True)
    draft = commands.add_parser("prepare")
    draft.add_argument("program", choices=PROGRAMS)
    draft.add_argument("--intake", required=True)
    args = parser.parse_args()
    if args.command == "list":
        for key, (title, region, _, _) in PROGRAMS.items():
            print(f"{key:15} {title} ({region})")
        return
    with sqlite3.connect(args.db) as db:
        db.execute("CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, name TEXT, university TEXT, degree TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS drafts (program TEXT, intake TEXT, payload TEXT, PRIMARY KEY(program, intake))")
        if args.command == "profile":
            db.execute("INSERT OR REPLACE INTO profile VALUES (1, ?, ?, ?)", (args.name, args.university, args.degree))
            print("Student profile saved locally.")
            return
        student = db.execute("SELECT name, university, degree FROM profile WHERE id = 1").fetchone()
        if student is None:
            parser.error("Save a profile first using the profile command.")
        title, region, source, tasks = PROGRAMS[args.program]
        payload = json.dumps(dict(program=title, region=region, requested_intake=args.intake,
                                  status="Confirm intake with provider", official_source=source,
                                  student=dict(zip(("name", "university", "degree"), student)),
                                  preparation_steps=tasks), indent=2, ensure_ascii=False)
        db.execute("INSERT OR REPLACE INTO drafts VALUES (?, ?, ?)", (args.program, args.intake, payload))
        print(payload)

if __name__ == "__main__":
    main()

