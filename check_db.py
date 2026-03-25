import asyncio
import asyncpg

async def check_data():
    conn = await asyncpg.connect("postgresql://postgres:yourStrongPasswordHere@localhost:5432/AI_SRE")
    
    print("=== INCIDENTS ===")
    incidents = await conn.fetch("SELECT * FROM incidents ORDER BY created_at DESC LIMIT 10")
    for row in incidents:
        print(dict(row))
    
    print(f"\nTotal incidents: {await conn.fetchval('SELECT COUNT(*) FROM incidents')}")
    
    print("\n=== SLO EVALUATIONS ===")
    evals = await conn.fetch("SELECT * FROM slo_evaluations ORDER BY created_at DESC LIMIT 10")
    for row in evals:
        print(dict(row))
    
    print(f"\nTotal evaluations: {await conn.fetchval('SELECT COUNT(*) FROM slo_evaluations')}")
    
    await conn.close()

asyncio.run(check_data())
