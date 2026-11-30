#!/usr/bin/env python3
"""Create the Example: Electric Bike project in a branch-demo preview for docs captures.

    python3 ebike_fixture.py https://pr-1234.api.preview.theeng.co

Previews seed only the Electric Vehicle project, so this rebuilds the parts of the
Example: Electric Bike template the screenshots show, from
references/ebike-reference-project.md, through the customer API as the seeded test
user. Owners are the test users, so no colleague names reach a screenshot. Running it
again reuses an existing project of the same name and adds nothing. Writes the ids it
created to fixture.json beside this file.
"""
import json
import pathlib
import sys
import time
import urllib.request

API = sys.argv[1].rstrip("/")
HEADERS = {"Authorization": "Bearer fake-test-token", "customer": "demo", "Content-Type": "application/json"}
PROJECT = "Example: Electric Bike"
OUT = pathlib.Path(__file__).with_name("fixture.json")


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, headers=HEADERS,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req) as res:
            raw = res.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {path} -> {e.code}: {e.read().decode()[:600]}")
    return json.loads(raw) if raw else None


def rich(text):
    return [{"type": "p", "children": [{"text": text}]}]


def tags(*pairs):
    return [{"name": n, "colour": c} for n, c in pairs]


# Categories: id -> (name, folder/item, (icon, colour), fields). The app's own endpoint
# takes readable ids and icons, which the customer API does not.
CATEGORIES = {
    "system": ("System", "folder", ("BoxIcon", "amber"), []),
    "requirementGroup": ("Requirement Group", "folder", ("FolderCheckIcon", "sky"), []),
    "requirement": ("Requirement", "item", ("BookCheckIcon", "blue"), [
        {"key": "stage", "name": "Stage", "type": "tag", "tags": tags(("Draft", "sky"), ("In Review", "yellow"), ("Released", "emerald"))},
        {"key": "value", "name": "Target Value", "type": "number"},
        {"key": "unit", "name": "Unit", "type": "text"},
        {"key": "latestResult", "name": "Latest Result", "type": "number"},
        {"key": "verification", "name": "Verification", "type": "verificationResult"},
    ]),
    "interface": ("Interface", "item", ("PlugIcon", "gray"), [
        {"key": "status", "name": "Status", "type": "tag", "tags": tags(("Draft", "sky"), ("Agreed", "yellow"), ("Released", "emerald"))},
        {"key": "interfaceType", "name": "Interface Type", "type": "tag", "tags": tags(("Electrical", "amber"), ("Data", "violet"), ("Mechanical", "gray"))},
    ]),
    "testPlan": ("Test Plan", "folder", ("FolderCheckIcon", "lime"), []),
    "test": ("Test", "item", ("FlaskConicalIcon", "emerald"), [
        {"key": "measuredValue", "name": "Measured Value", "type": "number"},
        {"key": "resultsStatus", "name": "Results Status", "type": "tag", "tags": tags(("Passed", "emerald"), ("Failed", "red"), ("Not Run", "gray"))},
        {"key": "testDate", "name": "Test Date", "type": "date"},
    ]),
    "document": ("Document", "item", ("FileIcon", "black"), []),
    "risk": ("Risk", "item", ("FlagTriangleLeftIcon", "red"), [
        {"key": "severity", "name": "Severity", "type": "tag", "tags": tags(("Low", "gray"), ("Medium", "yellow"), ("High", "red"))},
    ]),
}

# Items: (ref, category, name, parent ref, values). Owner "a" is test@, "b" is test2@.
ITEMS = [
    ("bike", "system", "Electric Bike", None, {"owner": "a", "description": "A Class 3 pedal-assist electric bicycle for commuting, errands, and light cargo. Assist modes: Eco, Tour, Sport, and Turbo."}),
    ("drive", "system", "Electric Drive System", "bike", {"owner": "b", "description": "Mid-drive motor, motor controller, torque and cadence sensor, and speed sensor."}),
    ("ess", "system", "Energy Storage System", "bike", {"owner": "a", "description": "Stores and delivers energy for assist, and manages charging."}),
    ("pack", "system", "Battery Pack", "ess", {"owner": "a", "description": "Lithium-ion pack with the cells, enclosure, and charge port."}),
    ("bms", "system", "Battery Management System", "ess", {"owner": "b", "description": "Monitors cells, enforces charge and discharge limits, and runs the battery firmware."}),
    ("hmi", "system", "Rider Interface & Controls", "bike", {"owner": "b", "description": "Display unit, mode switch, and walk-assist."}),
    ("lighting", "system", "Lighting", "bike", {"owner": "b"}),
    ("mech", "system", "Mechanical Systems", "bike", {"owner": "a", "description": "Frame and structure, drivetrain, wheels and tires, steering and suspension, braking, and cargo."}),
    ("external", "system", "External Systems", None, {"description": "Outside the product boundary."}),
    ("rider", "system", "Rider", "external", {}),
    ("charger", "system", "AC Charger", "external", {}),
    ("service", "system", "Service & Diagnostic Tools", "external", {}),

    ("range", "requirement", "Range in Eco, Ideal Conditions", "bike", {"owner": "a", "stage": "Released", "value": 60, "unit": "mi", "description": "The bike shall travel at least 60 miles in Eco mode under ideal conditions on a full charge."}),
    ("capacity", "requirement", "Battery Usable Capacity", "pack", {"owner": "a", "stage": "Released", "value": 720, "unit": "Wh", "description": "The battery pack shall provide at least 720 Wh of usable energy (between low-cutoff SOC and full SOC) at 20 °C ambient."}),
    ("efficiency", "requirement", "Drive Efficiency, Eco Mode", "drive", {"owner": "b", "stage": "In Review", "value": 85, "unit": "%", "description": "The drive system shall convert at least 85% of battery energy to wheel power in Eco mode."}),
    ("class3", "requirement", "Class 3 Speed Compliance", "bike", {"owner": "a", "stage": "Released", "value": 28, "unit": "mph", "description": "Motor assistance shall cut off at or below 28 mph."}),
    ("topspeed", "requirement", "Top Assisted Speed", "drive", {"owner": "b", "stage": "Released", "value": 28, "unit": "mph", "description": "The drive system shall provide assistance up to 28 mph."}),
    ("power", "requirement", "Continuous Motor Power", "drive", {"owner": "b", "stage": "Draft", "value": 250, "unit": "W", "description": "The motor shall deliver at least 250 W continuous power at the rear wheel."}),
    ("hill", "requirement", "Hill-Climb Capability", "bike", {"owner": "a", "stage": "In Review", "value": 10, "unit": "mph", "latestResult": 10.3, "description": "The bike shall hold at least 10 mph on a 6% grade at gross vehicle weight in Turbo."}),
    ("stopping", "requirement", "Stopping Distance, Dry", "mech", {"owner": "a", "stage": "Released", "value": 25, "unit": "ft", "description": "The bike shall stop within 25 ft from 28 mph at gross vehicle weight on dry pavement."}),
    ("cargo", "requirement", "Maximum Cargo Load", "mech", {"owner": "a", "stage": "Draft", "value": 200, "unit": "lb", "description": "The bike shall carry 200 lb of cargo and passenger."}),
    ("cycle", "requirement", "Battery Cycle Life", "pack", {"owner": "a", "stage": "In Review", "value": 800, "unit": "cycles", "description": "The battery pack shall retain at least 80% of its capacity after 800 cycles."}),
    ("thermal", "requirement", "Battery Thermal Limits", "bms", {"owner": "a", "stage": "Released", "description": "The BMS shall allow charging only between 0 °C and 45 °C and discharging only between −20 °C and 60 °C cell temperature."}),
    ("mass", "requirement", "Electric Bike Mass", "bike", {"owner": "a", "stage": "In Review", "value": 28, "unit": "kg", "description": "The bike shall stay within its 28 kg total mass budget."}),
    ("chargetime", "requirement", "Charge Time", "ess", {"owner": "b", "stage": "Draft", "value": 5, "unit": "h", "description": "The battery shall charge from empty to full in 5 hours or less with the supplied AC Charger."}),
    ("cpsc", "requirementGroup", "CPSC 1512 Compliance", None, {"owner": "a"}),
    ("brakes", "requirement", "CPSC 1512 Braking", "cpsc", {"owner": "a", "stage": "Released", "description": "The braking system shall meet 16 CFR 1512.5."}),
    ("reflectors", "requirement", "CPSC 1512 Reflectors", "cpsc", {"owner": "b", "stage": "Released", "description": "The bike shall carry the reflectors required by 16 CFR 1512.16."}),
    ("ul", "requirementGroup", "UL 2849 Battery System Compliance", None, {"owner": "a"}),
    ("ulpack", "requirement", "UL 2849 Battery System Certification", "ul", {"owner": "a", "stage": "In Review", "description": "The electrical system, battery, and charger combination shall be certified to UL 2849."}),

    ("ifPower", "interface", "Charger DC Power", "charger", {"owner": "a", "status": "Agreed", "interfaceType": "Electrical", "description": "42 VDC from the AC Charger into the charge port."}),
    ("ifHandshake", "interface", "Charger Handshake", "bms", {"owner": "b", "status": "Draft", "interfaceType": "Data", "description": "Charger-to-BMS authorization before charging starts."}),
    ("ifTorque", "interface", "Rider Pedal Torque Input", "rider", {"owner": "b", "status": "Released", "interfaceType": "Mechanical", "description": "Crank torque from the rider, per ISO 4210."}),
    ("ifService", "interface", "Diagnostic Service Port", "service", {"owner": "b", "status": "Draft", "interfaceType": "Data", "description": "Firmware update, fault codes, and calibration."}),

    ("tpDrive", "testPlan", "Drive Performance", None, {"owner": "b"}),
    ("tpBrake", "testPlan", "Braking Performance", None, {"owner": "a"}),
    ("tpBattery", "testPlan", "Battery Safety & Durability", None, {"owner": "a"}),
    ("tHill", "test", "Hill-Climb at 6% Grade, GVW, Turbo", "tpDrive", {"owner": "b", "resultsStatus": "Passed", "measuredValue": 10.3, "testDate": "2026-11-12", "description": "Climb a 6% grade at gross vehicle weight in Turbo and record the sustained speed."}),
    ("tHill1", "test", "Hill-Climb, Prototype Build 1", "tHill", {"owner": "b", "resultsStatus": "Failed", "measuredValue": 8.6, "testDate": "2026-08-20"}),
    ("tHill2", "test", "Hill-Climb, Prototype Build 2", "tHill", {"owner": "b", "resultsStatus": "Failed", "measuredValue": 9.4, "testDate": "2026-10-01"}),
    ("tHill3", "test", "Hill-Climb, Prototype Build 3", "tHill", {"owner": "b", "resultsStatus": "Passed", "measuredValue": 10.3, "testDate": "2026-11-12"}),
    ("tTop", "test", "Top Assisted Speed Verification", "tpDrive", {"owner": "b", "resultsStatus": "Passed", "measuredValue": 27.8, "testDate": "2026-10-14"}),
    ("tCutoff", "test", "Class 3 Speed Cutoff Verification", "tpDrive", {"owner": "b", "resultsStatus": "Not Run"}),
    ("tStop", "test", "Dry Stopping Distance Test", "tpBrake", {"owner": "a", "resultsStatus": "Passed", "measuredValue": 23.5, "testDate": "2026-09-30"}),
    ("tCapacity", "test", "Usable Capacity Discharge Test", "tpBattery", {"owner": "a", "resultsStatus": "Passed", "measuredValue": 731, "testDate": "2026-10-22"}),
    ("tThermal", "test", "Charge Temperature Window Test", "tpBattery", {"owner": "a", "resultsStatus": "Not Run"}),

    ("docSpec", "document", "Battery Pack Specification", "pack", {"owner": "a"}),
    ("docIcd", "document", "AC Charger Interface Control Document", "charger", {"owner": "b"}),
    ("riskThermal", "risk", "Charging Outside the Thermal Window", "bms", {"owner": "a", "severity": "High", "description": "Firmware allows charging below 0 °C, which plates lithium and shortens cycle life."}),
    ("riskMass", "risk", "Mass Budget Overrun", "bike", {"owner": "a", "severity": "Medium", "description": "A larger battery pushes the bike past its 28 kg budget."}),
]

# Traceability beyond the tree: (source, destination).
LINKS = [
    ("range", "capacity"), ("range", "efficiency"),
    ("hill", "tHill"), ("topspeed", "tTop"), ("class3", "tCutoff"), ("stopping", "tStop"),
    ("capacity", "tCapacity"), ("thermal", "tThermal"), ("thermal", "riskThermal"),
    ("capacity", "chargetime"), ("capacity", "mass"), ("mass", "riskMass"),
    ("pack", "ifPower"), ("bms", "ifService"), ("drive", "ifTorque"), ("charger", "ifHandshake"),
    ("capacity", "docSpec"), ("ifPower", "docIcd"), ("ifHandshake", "docIcd"),
]

# The template's saved views: (name, root category, [(parent, child, direction)], columns).
VIEWS = [
    ("Systems", "system", [("system", "system", "downstream"), ("system", "requirement", "both"),
                           ("requirement", "requirement", "downstream"), ("system", "interface", "both")],
     ["name", "description", "stage", "value", "unit", "owner"]),
    ("Requirements", "requirementGroup", [("requirementGroup", "requirement", "both"),
                                          ("requirement", "requirement", "downstream")],
     ["name", "description", "stage", "value", "unit", "verification", "owner"]),
    ("Testing", "testPlan", [("testPlan", "test", "downstream"), ("test", "test", "downstream")],
     ["name", "resultsStatus", "measuredValue", "testDate", "owner"]),
    ("Full Traceability", "system", [("system", "system", "downstream"), ("system", "requirement", "both"),
                                     ("requirement", "requirement", "downstream"), ("requirement", "test", "downstream")],
     ["name", "stage", "value", "unit", "resultsStatus", "owner"]),
    ("Risks", "risk", [], ["name", "description", "severity", "owner"]),
    ("Documents", "document", [], ["name", "description", "owner"]),
]


def main():
    existing = [p for p in call("GET", "/project") if p["name"] == PROJECT]
    if existing:
        print(f"{PROJECT} already exists: {existing[0]['id']}")
        return
    users = {u["email"]: u["id"] for u in call("GET", "/users")}
    owners = {"a": users["test@example.com"], "b": users["test2@example.com"]}
    project = call("POST", "/project", {"name": PROJECT})
    pid = project["id"]
    print("project", pid, project.get("slug"))

    cats = {}
    for key, (name, kind, (icon, colour), fields) in CATEGORIES.items():
        c = call("POST", f"/project/{pid}/categories", {"id": key, "name": name, "group": kind == "folder",
                                                         "icon": {"icon": icon, "colour": colour}, "fields": fields})
        cats[key] = c["id"]
    print("categories", len(cats))

    # Base starts protected; open it for the seed and protect it again at the end.
    base = "master"
    call("POST", f"/project/{pid}/branch/{base}/unprotect")
    time.sleep(5)

    created = call("POST", f"/project/{pid}/entities/batch",
                   {"entities": [{"entityType": cats[c], "name": n} for _, c, n, _, _ in ITEMS]})
    created = created if isinstance(created, list) else created.get("entities") or created.get("items")
    ids = {ref: e["id"] for (ref, *_), e in zip(ITEMS, created)}
    print("items", len(ids))

    updates = []
    for ref, _, _, _, values in ITEMS:
        for k, v in values.items():
            if k == "owner":
                v = owners[v]
            elif k == "description":
                v = rich(v)
            updates.append({"entityId": ids[ref], "key": k, "value": v})
    call("PUT", f"/project/{pid}/entities/values/batch", {"updates": updates})

    # Top-level items hang off the project's virtual root.
    ids["root"] = "root"
    links = [(p or "root", ref) for ref, _, _, p, _ in ITEMS] + LINKS
    call("POST", f"/project/{pid}/entities/links/batch",
         {"links": [{"sourceId": ids[s], "destinationId": ids[d]} for s, d in links]})
    # Creating an item places it at the root too; keep only the top-level items there.
    call("POST", f"/project/{pid}/entities/links/remove/batch",
         {"links": [{"sourceId": "root", "destinationId": ids[ref]} for ref, _, _, p, _ in ITEMS if p]})
    del ids["root"]
    print("links", len(links))

    call("POST", f"/project/{pid}/branch/{base}/protect")

    eu = call("POST", f"/project/{pid}/branch", {"name": "EU Config", "parent_id": base, "is_variant": True,
                                                  "description": "The EU-market configuration."})
    created_eu = call("POST", f"/project/{pid}/entities/batch", {"branchId": eu["id"], "entities": [
        {"entityType": cats["requirement"], "name": "EU Pedal-Assist Limit"}]})
    created_eu = created_eu if isinstance(created_eu, list) else created_eu.get("entities") or created_eu.get("items")
    eu_req = created_eu[0]["id"]
    call("PUT", f"/project/{pid}/entities/values/batch", {"branchId": eu["id"], "updates": [
        {"entityId": eu_req, "key": "owner", "value": owners["b"]},
        {"entityId": eu_req, "key": "stage", "value": "Draft"},
        {"entityId": eu_req, "key": "value", "value": 25},
        {"entityId": eu_req, "key": "unit", "value": "km/h"},
        {"entityId": eu_req, "key": "description", "value": rich("Motor assistance shall cut off at 25 km/h, with a maximum continuous rated power of 250 W.")},
        {"entityId": ids["class3"], "key": "value", "value": 15.5},
    ]})
    call("POST", f"/project/{pid}/entities/links/batch", {"branchId": eu["id"], "links": [
        {"sourceId": ids["drive"], "destinationId": eu_req}]})

    trade = call("POST", f"/project/{pid}/branch", {"name": "Battery capacity trade study", "parent_id": base})
    call("PUT", f"/project/{pid}/entities/values/batch", {"branchId": trade["id"], "updates": [
        {"entityId": ids["capacity"], "key": "value", "value": 840},
        {"entityId": ids["capacity"], "key": "description", "value": rich("The battery pack shall provide at least 840 Wh of usable energy (between low-cutoff SOC and full SOC) at 20 °C ambient.")},
    ]})
    bmsb = call("POST", f"/project/{pid}/branch", {"name": "BMS improvements", "parent_id": base})
    call("PUT", f"/project/{pid}/entities/values/batch", {"branchId": bmsb["id"], "updates": [
        {"entityId": ids["thermal"], "key": "description", "value": rich("The BMS shall allow charging only between 5 °C and 45 °C and derate charge current above 40 °C cell temperature.")},
    ]})
    for name in ("Supplier Review - Battery Spec", "RCA - BMS Thermal De-rate Response"):
        call("POST", f"/project/{pid}/branch", {"name": name, "parent_id": base})

    for name, root, rels, columns in VIEWS:
        call("POST", f"/project/{pid}/views/saved", {
            "name": name, "rootType": cats[root],
            "relationships": [{"parentType": cats[a], "childType": cats[b], "direction": d} for a, b, d in rels],
            "columns": [{"key": k} for k in columns]})
    print("views", len(VIEWS))

    OUT.write_text(json.dumps({"api": API, "project": pid, "slug": project.get("slug"), "base": base,
                               "categories": cats, "items": ids,
                               "branches": {"eu": eu["id"], "trade": trade["id"], "bms": bmsb["id"]}}, indent=2))
    print("wrote", OUT)


main()
