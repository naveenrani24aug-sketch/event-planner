# Smart Event Planner

## Run (Windows PowerShell)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    $env:JWT_SECRET="put-any-long-random-text-here-32-chars"
    python seed.py
    streamlit run streamlit_app.py

Mac/Linux: `source venv/bin/activate` and `export JWT_SECRET=...`

Demo users (fictional): demo_ali, demo_sara. Password: Demo@1234. Tests: `pytest -v`

## Design
Streamlit UI -> services (rules, ownership, SQL) -> SQLite. JWT claims: sub, iat, exp. All records are private to their owner.
Time zone: one local zone (Asia/Karachi).

## Traceability
| Requirement | Code | Test |
|---|---|---|
| FR-01, 02 | auth.py | password and tokens |
| FR-03, 04, 06 | save_event | invalid event, overlap |
| FR-05, 07 | allocate, free_quantity | resource limit |
| FR-08 | recommend | recommendation |
| FR-09 | register_participant | isolation |
| FR-10 | set_status | status transitions |
| FR-11, 12 | analytics, streamlit_app.py | isolation |

Limitation: venues and resources can be added but not yet edited.
