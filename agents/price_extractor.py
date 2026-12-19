import re
from decimal import Decimal

# Supports:
# $800
# $1,500
# $850.50
# $1,250.50
# Prices followed by punctuation

PRICE_PATTERN = (
    r"\$\s*"
    r"(\d{1,3}(?:,\d{3})+|\d+)"
    r"(?:\.(\d{1,2}))?"
    r"(?!\d|,\d|\.\d)"
)


PRICE_REGEX = re.compile(PRICE_PATTERN)


def normalize_text(text):

    return (
        text.replace("’", "'")
        .replace("‘", "'")
        .strip()
        .lower()
    )


# --------------------------------------------------
# 1. Extract dollar amounts
# --------------------------------------------------

def extract_all_amounts(text):

    amounts = []

    for match in PRICE_REGEX.finditer(text):

        integer_part = match.group(1).replace(",", "")

        decimal_part = match.group(2)

        if decimal_part is not None:

            value = Decimal(
                f"{integer_part}.{decimal_part}"
            )

        else:

            value = Decimal(integer_part)

        amounts.append({
            "amount": value,
            "start": match.start(),
            "end": match.end(),
            "text": match.group(0)
        })

    return amounts


def extract_original_amount(text):

    amounts = extract_all_amounts(text)

    text = normalize_text(text)

    values = {
        item["amount"]
        for item in amounts
    }

    if len(values) != 1:

        return None

    # Avoid treating a price range as a fixed offer

    if re.search(
        r"\b(?:between|ranges?|starting from|up to)\b",
        text
    ):

        return None

    return float(values.pop())


# --------------------------------------------------
# 2. Detect ambiguous prices
# --------------------------------------------------

def has_ambiguous_price(text):

    text = normalize_text(text)

    price_token = r"\$\s*[\d,.]+"

    # Examples:
    # My rate ranges from $1000 to $1500
    # Between $1000 and $1500

    range_patterns = [

        r"\branges?\s+from\b",

        r"\bprice range\b",

        r"\brate range\b",

        rf"\bbetween\s+{price_token}\s+and\b",

        rf"{price_token}\s*(?:-|–|—|to)\s*\$?\d",

        r"\bstarting from\b",

        r"\bup to\s+\$"
    ]

    if any(
        re.search(pattern, text)
        for pattern in range_patterns
    ):

        return True

    # Alternative packages:
    # $1000 for a Reel or $500 for a Story

    amounts = extract_all_amounts(text)

    if (
        len({
            item["amount"]
            for item in amounts
        }) > 1
        and re.search(r"\b(?:or|alternatively)\b", text)
    ):

        return True

    return False


# --------------------------------------------------
# 3. Identify an explicitly proposed price
# --------------------------------------------------

PROPOSAL_PATTERNS = [

    r"\b(?:my|our)\s+(?:rate|fee|price)"
    r"\s+(?:is|would be|will be|of)\s*",

    r"\bi\s+(?:charge|would charge|would need)\s*",

    r"\bi can do (?:it|this) for\s*",

    r"\b(?:propose|suggest|offer|prefer)\s*",

    r"\b(?:compensation|payment|budget)\s+"
    r"(?:of|to|at)\s*",

    r"\bhow about\s*",

    r"\b(?:settle|agree|meet)\s+at\s*",

    r"\b(?:consider|pay|accept)\s*",

    r"\b(?:increase|raise|adjust|revise)\b"
    r"[^$!?]{0,60}\bto\s*",

    r"\b(?:closer to|counter with)\s*"
]


def find_proposed_amounts(text):

    candidates = []

    for proposal_pattern in PROPOSAL_PATTERNS:

        pattern = (
            proposal_pattern
            + PRICE_PATTERN
        )

        for match in re.finditer(
            pattern,
            text,
            re.IGNORECASE
        ):

            amounts = extract_all_amounts(
                match.group(0)
            )

            if len(amounts) == 1:

                candidates.append(
                    amounts[0]["amount"]
                )

    return set(candidates)


# --------------------------------------------------
# 4. Extract a requested counteroffer amount
# --------------------------------------------------

def extract_requested_amount(
    reply,
    original_amount=None
):

    text = normalize_text(reply)

    amounts = extract_all_amounts(text)

    if not amounts:

        return None

    # Never guess from a price range or alternative package

    if has_ambiguous_price(text):

        return None

    # Detect explicit discounted or revised offers.
    #
    # Example:
    # My normal rate is $1500, but I can offer $1200.

    revised_parts = re.split(
        r"\b(?:but|however|although)\b",
        text
    )

    if len(revised_parts) > 1:

        final_clause = revised_parts[-1]

        if not re.search(
            r"\b(?:can't|cannot|won't|not willing)\b",
            final_clause
        ):

            revised_candidates = (
                find_proposed_amounts(final_clause)
            )

            if len(revised_candidates) == 1:

                return float(
                    revised_candidates.pop()
                )

    # Identify amounts connected to proposal language

    proposed_amounts = find_proposed_amounts(text)

    if len(proposed_amounts) == 1:

        return float(
            proposed_amounts.pop()
        )

    # Handle original price followed by explicit counteroffer
    #
    # Example:
    # Instead of $800, my rate is $1000.

    if (
        original_amount is not None
        and len(proposed_amounts) > 1
        and re.search(
            r"\b(?:instead of|rather than|counter)\b",
            text
        )
    ):

        remaining = proposed_amounts - {
            Decimal(str(original_amount))
        }

        if len(remaining) == 1:

            return float(remaining.pop())

    # Multiple unresolved proposals require human review

    return None


# --------------------------------------------------
# 5. Numerical counteroffer analysis
# --------------------------------------------------

def analyze_prices(
    original_offer,
    reply,
    category
):

    original_amount = extract_original_amount(
        original_offer
    )

    requested_amount = None

    difference = None

    percentage_change = None

    if category == "counteroffer":

        requested_amount = extract_requested_amount(
            reply,
            original_amount
        )

    if (
        original_amount is not None
        and requested_amount is not None
    ):

        original = Decimal(
            str(original_amount)
        )

        requested = Decimal(
            str(requested_amount)
        )

        difference = float(
            round(requested - original, 2)
        )

        if original > 0:

            percentage_change = float(
                round(
                    (requested - original)
                    / original
                    * 100,
                    2
                )
            )

    return {

        "original_amount": original_amount,

        "requested_amount": requested_amount,

        "amount_difference": difference,

        "percentage_change": percentage_change,

        "ambiguous_price": has_ambiguous_price(reply)
    }