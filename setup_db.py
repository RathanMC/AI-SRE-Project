import asyncio
import asyncpg

async def setup_tables():
    conn = await asyncpg.connect("postgresql://postgres:yourStrongPasswordHere@localhost:5432/AI_SRE")
    
    # Create incidents table
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id SERIAL PRIMARY KEY,
            service VARCHAR(255) NOT NULL,
            severity VARCHAR(50) NOT NULL,
            status VARCHAR(50) NOT NULL,
            cpu FLOAT,
            error_rate FLOAT,
            latency_ms FLOAT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create slo_evaluations table
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS slo_evaluations (
            id SERIAL PRIMARY KEY,
            service_name VARCHAR(255) NOT NULL,
            slo_status VARCHAR(50) NOT NULL,
            severity VARCHAR(50) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create indexes
    await conn.execute("CREATE INDEX IF NOT EXISTS idx_incidents_service_created ON incidents(service, created_at)")
    await conn.execute("CREATE INDEX IF NOT EXISTS idx_slo_eval_service_created ON slo_evaluations(service_name, created_at)")
    
    await conn.close()
    print("Tables created successfully!")

asyncio.run(setup_tables())
