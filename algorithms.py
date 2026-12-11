"""Day 3 - Algorithms.

1. merge_sort  : ranks unpaid bills (defaulters) by amount.
                 Time O(n log n) in every case, extra space O(n), stable.
2. calculate_slab_amount : telescoping slab tariff.
                 Time O(k) where k = number of slabs, space O(1).
"""


def merge_sort(items, key=lambda x: x, reverse=False):
    items = list(items)
    if len(items) <= 1:
        return items
    mid = len(items) // 2
    left = merge_sort(items[:mid], key, reverse)
    right = merge_sort(items[mid:], key, reverse)
    return _merge(left, right, key, reverse)


def _merge(left, right, key, reverse):
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        a, b = key(left[i]), key(right[j])
        take_left = a >= b if reverse else a <= b   # '=' keeps the sort stable
        if take_left:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def calculate_slab_amount(units, slabs):
    """slabs: list of (min_units, max_units, rate) sorted by min_units.
    Example: 250 units, slabs 0-100 @3, 100-200 @4.5, 200-500 @6
             -> 100*3 + 100*4.5 + 50*6 = 1050.00
    """
    total = 0.0
    for low, high, rate in slabs:
        if units <= low:
            break
        top = units if high is None else min(units, high)
        total += (top - low) * rate
    return round(total, 2)
