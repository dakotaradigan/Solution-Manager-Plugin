#!/usr/bin/env python3
"""How long must a rollout run, before you can judge a percentage?

    python3 how_long.py <baseline %> <target %> <users per week> [<% of users who get it first>]
    python3 how_long.py 8 11 410 50

It answers for a real change of that size, which you then see in 8 of 10 cases. With 100% there
is no group without the feature, so you compare with the weeks before.
"""

import math
import sys

MIN_WEEKS = 4
Z = 1.645 + 0.842  # a change by chance passes in 1 of 20 cases, a real one is missed in 2 of 10


def users_needed(baseline, target):
    """Users in each group, by the normal approximation for two percentages."""
    p, q = baseline / 100, target / 100
    return math.ceil(Z ** 2 * (p * (1 - p) + q * (1 - q)) / (p - q) ** 2)


def main(argv):
    try:
        baseline, target, users, share = [float(a.rstrip("%")) for a in (*argv, "50")[:4]]
        if not (0 <= baseline <= 100 and 0 <= target <= 100 and baseline != target and users > 0 and 0 < share <= 100):
            raise ValueError
    except ValueError:
        sys.exit(__doc__.strip())
    need = users_needed(baseline, target)
    smallest = users * (1 if share == 100 else min(share, 100 - share) / 100)
    weeks = max(MIN_WEEKS, math.ceil(need / smallest))
    print(f"{weeks} weeks. To see {baseline:g}% become {target:g}%, you need about {need:,} users with the feature and {need:,} without it. "
          f"The smaller group gets {smallest:g} a week. Do not judge before {MIN_WEEKS} weeks.")


if __name__ == "__main__":
    main(sys.argv[1:])
