import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import json
from apps.collaboration.session_manager import create_session, join_session
from apps.collaboration.locks import lock_element, unlock_element
from apps.collaboration.change_stream import record_change
from apps.collaboration.conflicts import detect_clashes
from apps.collaboration.coordination_report import generate_coordination_report

def run_smoke_workflow(project, revision):
    os.makedirs(os.path.join('projects', project), exist_ok=True)
    session = create_session(project, revision)
    join_session(project, revision, "user1")
    join_session(project, revision, "user2")
    # user1 locks wall
    lock_element("wall1", "user1")
    # user2 tries to lock (should fail)
    lock2 = lock_element("wall1", "user2")
    # user1 unlocks
    unlock_element("wall1")
    # user2 locks
    lock_element("wall1", "user2")
    # user1 edits wall
    record_change("element_update", "wall1", "user1", {"height": 4.0})
    # generate clash
    elements = [
        {"id": "pipe_1", "geometry": "A", "discipline": "netuno"},
        {"id": "wall1", "geometry": "A", "discipline": "vesta"}
    ]
    clashes = detect_clashes(elements)
    # generate coordination report
    report_path = generate_coordination_report(project, clashes, ["vesta", "netuno"], "now")
    # save main report
    main_report = {
        "session": session.to_dict(),
        "clashes": clashes,
        "coordination_report": report_path
    }
    with open(os.path.join('projects', project, 'collaboration_report.json'), 'w') as f:
        json.dump(main_report, f, indent=2)
    return main_report

if __name__ == "__main__":
    run_smoke_workflow("demo_project", "rev1")
