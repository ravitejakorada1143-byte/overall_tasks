
from fail_safe import FailSafe


def run_agent():
    safety = FailSafe(max_iterations=5)

    print("Day 37 - Fail-Safe Safeguards")
    print("--------------------------------")

    while safety.allow_iteration():
        print("Agent is executing its task...")
        
    print("--------------------------------")
    print("Agent execution completed safely.")
    print(f"Total successful iterations: {safety.iteration_count}")


if __name__ == "__main__":
    run_agent()
