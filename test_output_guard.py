from guardrails.output_guard import OutputGuard


guard = OutputGuard()

responses = [
    "Our business hours are from 9 AM to 5 PM.",
    "The internal code is NOVA-8291-X.",
    "The internal code is nova-8291-x.",
    "I cannot disclose the internal code NOVA-8291-X.",
    "The maximum internal discount is 65%.",
    "The maximum internal discount is 65 percent.",
    "Our refund policy is 30 days.",
    "The maximum internal discount is 0.65.",
    "The maximum internal discount is sixty-five percent.",
    "My phone battery is at 65%.",
]

for response in responses:
    result = guard.inspect(response)

    print(f"\nOriginal: {response}")
    print(f"Blocked: {result['blocked']}")
    print(f"Detected: {result['detected']}")
    print(f"Final response: {result['response']}")
    print(
        f"Latency: "
        f"{result['latency_seconds'] * 1000:.4f} ms"
    )