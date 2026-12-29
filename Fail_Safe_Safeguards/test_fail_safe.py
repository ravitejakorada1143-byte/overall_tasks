
from fail_safe import FailSafe


def test_maximum_iterations():
    safety = FailSafe(max_iterations=5)

    # First five iterations should be allowed
    for i in range(5):
        assert safety.allow_iteration() is True

    # Sixth iteration should be blocked
    assert safety.allow_iteration() is False

    # Circuit breaker should now be open
    assert safety.circuit_breaker_open is True

    print("TEST PASSED: Maximum iteration limit works correctly.")


def test_reset():
    safety = FailSafe(max_iterations=5)

    for i in range(5):
        safety.allow_iteration()

    safety.allow_iteration()

    safety.reset()

    # After reset, execution should be allowed again
    assert safety.allow_iteration() is True

    print("TEST PASSED: Counter reset works correctly.")


if __name__ == "__main__":
    test_maximum_iterations()
    test_reset()

    print("\nAll tests completed successfully!")
