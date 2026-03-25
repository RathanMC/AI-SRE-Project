"""
fix_and_run.py
--------------
1. Seeds reasoning_output table with a test row for service='api'
2. Checks OPA health and prints instructions if OPA is down
3. Verifies the /policy/allow endpoint works
"""

import asyncio
import json
import subprocess
import sys
import os
import psycopg2
import httpx
from datetime import datetime, timezone

sys.stdout.reconfigure(encoding="utf-8")

DATABASE_URL = "postgresql://postgres:root@localhost:5432/AI_SRE"
POLICY_URL   = "http://127.0.0.1:8004"
OPA_URL      = "http://127.0.0.1:8181"
OPA_REGO     = os.path.join(os.path.dirname(__file__), "services", "policy", "reco.rego")

# ── 1. Seed DB ────────────────────────────────────────────────────────────────
def seed_db():
    print("\n[1] Seeding reasoning_output for service='api' ...")
    conn = psycopg2.connect(DATABASE_URL)
    cur  = conn.cursor()

    # Ensure table exists
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reasoning_output (
            id SERIAL PRIMARY KEY,
            service_name VARCHAR(255) NOT NULL,
            severity     VARCHAR(50),
            diagnosis    TEXT,
            recommended_actions TEXT,
            created_at   TIMESTAMP DEFAULT NOW()
        )
    """)

    # Insert a sample row (upsert-style: only if none exists)
    cur.execute("SELECT COUNT(*) FROM reasoning_output WHERE service_name='api'")
    count = cur.fetchone()[0]
    if count == 0:
        cur.execute("""
            INSERT INTO reasoning_output
                (service_name, severity, diagnosis, recommended_actions, created_at)
            VALUES (%s, %s, %s, %s, NOW())
        """, (
            "api",
            "HIGH",
            "High CPU utilization detected. Latency is elevated due to resource exhaustion.",
            json.dumps([
                "Scale out the api service horizontally",
                "Check for memory leaks in recent deployments",
                "Review slow query logs"
            ])
        ))
        conn.commit()
        print("   [OK] Inserted sample reasoning row for service='api'")
    else:
        print(f"   [OK] Already has {count} row(s) for service='api' -- skipping insert")

    cur.close()
    conn.close()


# ── 2. Check / start OPA ─────────────────────────────────────────────────────
def check_opa():
    print("\n[2] Checking OPA ...")
    try:
        r = httpx.get(f"{OPA_URL}/health", timeout=3)
        if r.status_code == 200:
            print("   [OK] OPA is already running")
            return True
    except Exception:
        pass

    print("   [!!] OPA is NOT running. Attempting to start ...")
    try:
        proc = subprocess.Popen(
            ["opa", "run", "--server", "--addr", "0.0.0.0:8181", OPA_REGO],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        import time; time.sleep(2)
        r = httpx.get(f"{OPA_URL}/health", timeout=3)
        if r.status_code == 200:
            print(f"   [OK] OPA started (pid={proc.pid})")
            return True
    except FileNotFoundError:
        print("""
   [!!] 'opa' binary not found in PATH.
     Download OPA from https://www.openpolicyagent.org/docs/latest/#running-opa
     Then run manually:
       opa run --server --addr 0.0.0.0:8181 services/policy/reco.rego
""")
    except Exception as e:
        print(f"   [!!] Could not start OPA: {e}")
    return False


# ── 3. Verify /policy/allow ───────────────────────────────────────────────────
async def verify_policy():
    print("\n[3] Calling POST /policy/allow ...")
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            r = await client.post(
                f"{POLICY_URL}/policy/allow",
                json={"service_name": "api", "env": "dev"}
            )
            print(f"   Status : {r.status_code}")
            print(f"   Body   : {json.dumps(r.json(), indent=2)}")
            if r.status_code == 200:
                print("\n   [OK] SUCCESS -- /policy/allow is working!\n")
            else:
                print("\n   [!!] Still failing -- see body above\n")
        except Exception as e:
            print(f"   [!!] Could not reach policy service: {e}")
            print(f"     Make sure it is running:  cd services/policy && uvicorn main:app --port 8004\n")


# ── main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    try:
        seed_db()
    except Exception as e:
        print(f"   [!!] DB seed failed: {e}")
        print("     Check DATABASE_URL and that PostgreSQL is running.\n")
        sys.exit(1)

    check_opa()
    asyncio.run(verify_policy())
