import asyncio
import sys
import time
from pathlib import Path

TESTS_AI_DIR = Path(__file__).resolve().parent
if str(TESTS_AI_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_AI_DIR))

from run_eval import run_evaluation as run_day3_eval
from run_day4_eval import run_day4_eval
from run_day5_eval import run_day5_eval
from run_day6_eval import run_day6_eval


async def main():
    t0 = time.perf_counter()
    print("=== DAY 3: Requirement Gathering & Classification Eval ===")
    await run_day3_eval()
    print("\n=== DAY 4: Autonomous Bug Investigation & Fix Eval ===")
    await run_day4_eval()
    print("\n=== DAY 5: Product Management & Conflict Eval ===")
    await run_day5_eval()
    print("\n=== DAY 6: Knowledge Ingestion & Grounded RAG Eval ===")
    await run_day6_eval()
    total_ms = int((time.perf_counter() - t0) * 1000)
    print(f"\n=== ALL EVALUATIONS COMPLETE in {total_ms} ms ===")


if __name__ == "__main__":
    asyncio.run(main())
