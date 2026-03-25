import asyncio
import asyncpg

async def create_reasoning_table():
    conn = await asyncpg.connect("postgresql://postgres:yourStrongPasswordHere@localhost:5432/AI_SRE")
    
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS reasoning_output (
            id SERIAL PRIMARY KEY,
            service_name VARCHAR(255),
            severity VARCHAR(50),
            diagnosis TEXT,
            recommended_actions TEXT,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    
    await conn.close()
    print("reasoning_output table created successfully!")

asyncio.run(create_reasoning_table())
