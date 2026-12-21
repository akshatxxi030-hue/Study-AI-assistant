import asyncio
from CORE.graph import app

async def main():

    result = await app.ainvoke(
        {
            "topic": "Explain the latest news related to cancer foundings."
        },
        config={
            "configurable": {
                "thread_id": "test-001"
            }
        }
    )

    print("\n========== FINAL ANSWER ==========\n")
    print(result.get("final_answer"))

if __name__ == "__main__":
    asyncio.run(main())