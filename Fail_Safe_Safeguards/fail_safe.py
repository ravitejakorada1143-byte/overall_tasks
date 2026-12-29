
class FailSafe:
    def __init__(self, max_iterations=5):
        self.max_iterations = max_iterations
        self.iteration_count = 0
        self.circuit_breaker_open = False

    def allow_iteration(self):
        if self.circuit_breaker_open:
            print("CIRCUIT BREAKER: Execution is already stopped.")
            return False

        if self.iteration_count >= self.max_iterations:
            self.circuit_breaker_open = True
            print("FAIL-SAFE TRIGGERED: Maximum of 5 iterations reached.")
            print("CIRCUIT BREAKER OPEN: Further execution blocked.")
            return False

        self.iteration_count += 1
        print(f"Iteration {self.iteration_count} allowed.")
        return True

    def reset(self):
        self.iteration_count = 0
        self.circuit_breaker_open = False
        print("Fail-safe counter reset.")
