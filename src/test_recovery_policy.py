
from recovery_policy import evaluate_recovery


print("\n========== TEST 1: FIVE NORMAL READINGS ==========")

result = evaluate_recovery(
    [5.0, 5.1, 5.2, 5.3, 5.4],
    [20, 20, 20, 20]
)

print(result)
assert result.recovery_confirmed is True


print("\n========== TEST 2: ONLY FOUR NORMAL READINGS ==========")

result = evaluate_recovery(
    [5.0, 5.1, 5.2, 5.3],
    [20, 20, 20]
)

print(result)
assert result.recovery_confirmed is False


print("\n========== TEST 3: LOW DO INTERRUPTS RECOVERY ==========")

result = evaluate_recovery(
    [5.0, 5.1, 3.5, 5.2, 5.3, 5.4],
    [20, 20, 20, 20, 20]
)

print(result)
assert result.recovery_confirmed is False


print("\n========== TEST 4: INVALID GAP ==========")

result = evaluate_recovery(
    [5.0, 5.1, 5.2, 5.3, 5.4],
    [20, 20, 75, 20]
)

print(result)
assert result.recovery_confirmed is False


print("\n========== ALL RECOVERY TESTS PASSED ==========")
