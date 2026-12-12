import asyncio
import json
import time

from app.services.ai.gemini_client import GeminiClient
from app.services.product_management.product_agent import ProductAgent


async def run_day5_eval():
    client = GeminiClient()
    if not client.is_configured:
        print("GEMINI_API_KEY not configured; skipping live Day 5 evaluation.")
        return

    agent = ProductAgent(client)
    t0 = time.perf_counter()

    ba = await agent.analyze_business_problem(
        title="Improve Agent Productivity",
        business_problem="We need AI to improve agent productivity.",
    )
    chal = await agent.challenge_solution(
        business_problem="Agents spend too much time manually updating customer records after calls.",
        proposed_solution="Build a customer-facing AI chatbot.",
    )
    conflict = await agent.analyze_conflict(
        requirement_a="Agents should be able to download customer reports.",
        stakeholder_a="Business Team",
        requirement_b="Customer reports must not be downloadable because of data protection requirements.",
        stakeholder_b="Compliance Team",
    )
    metrics = await agent.generate_success_metrics(
        business_problem="Reduce manual post-call updates for support agents.",
        goals=["Reduce manual wrap-up time"],
    )

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    pending_ok = all(
        m.baseline_value == "pending_input" and m.target_value == "pending_input"
        for m in metrics.parsed.metrics
    )
    report = {
        "business_analysis_ready": ba.parsed.ready_for_prd,
        "missing_info_detected": len(ba.parsed.missing_information),
        "alternatives_generated": len(chal.parsed.alternatives),
        "conflict_detected": conflict.parsed.conflict_detected,
        "conflict_options": len(conflict.parsed.resolution_options),
        "metrics_pending_input_preserved": pending_ok,
        "total_latency_ms": elapsed_ms,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    asyncio.run(run_day5_eval())
