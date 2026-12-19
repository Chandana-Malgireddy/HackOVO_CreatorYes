from agents.response_classifier import classify_reply


test_cases = [
    (
        "Yes, I accept the $800 offer for one Instagram Reel.",
        "accepted"
    ),
    (
        "Thank you, but I'm not interested in collaborating.",
        "declined"
    ),
    (
        "I'm interested, but my rate for one Reel is $1000.",
        "counteroffer"
    ),
    (
        "When do you need the Reel to be published?",
        "question"
    ),
    (
        "I'm interested if you can send me the product first.",
        "conditional_interest"
    ),
    (
        "Thanks for reaching out.",
        "unclear"
    )
]

passed = 0

for index, (reply, expected) in enumerate(test_cases, 1):

    record = {
        "original_offer": "$800 for one Instagram Reel",
        "reply_body": reply
    }

    result = classify_reply(record)

    actual = result["category"]

    success = actual == expected

    if success:
        passed += 1

    print(f"\nTest {index}")
    print("Reply:", reply)
    print("Expected:", expected)
    print("Predicted:", actual)
    print("Result:", "PASS" if success else "FAIL")

print(f"\nPassed: {passed}/{len(test_cases)}")

print(
    "Test accuracy:",
    f"{passed / len(test_cases) * 100:.2f}%"
)