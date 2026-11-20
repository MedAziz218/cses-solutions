# Two Sets — how I split the numbers

[Problem statement](statement.md)

The total is `n(n + 1) / 2`. Both sets need half of that, so a split is only
possible when the total is even: `n % 4` must be `0` or `3`.

## 1. Pair the endpoints, or fill one set greedily

In my [first approach](endpoint_pairs_and_greedy.cpp), I split the problem by
parity. For even `n`, pair the smallest number with the largest and work inward.
Every pair sums to `n + 1`. Since `n` is divisible by four, we can alternate
pairs between the two sets and give each the same number of pairs.

| `n = 8` | First pair | Second pair | Sum |
| --- | --- | --- | ---: |
| A | `1 + 8` | `3 + 6` | 18 |
| B | `2 + 7` | `4 + 5` | 18 |

For odd `n`, I switched to a greedy fill: take the largest remaining numbers
until the next one would overshoot half the total. Whatever is still needed is
smaller than that next number, so it's available among the unused numbers.

```text
n = 11, target = 33
remaining: 33 ──take 11──▶ 22 ──take 10──▶ 12 ──take 9──▶ 3
Next is 8, which is too big. Take 3 instead, then give B everything unused.
```

If the remainder is already zero, nothing needs adding. The current version
misses that edge case for inputs like `119` and prints an extra `0`.

## 2. Split into groups of four

In the [refined approach](groups_of_four.cpp), I noticed that four consecutive
numbers split evenly on their own: the outer two sum to the same value as the
inner two. That lets us take groups from the top without a separate greedy pass.

| `n = 11` | A: outer pair | B: inner pair | Sum per set |
| --- | --- | --- | ---: |
| `8 9 10 11` | `8 + 11` | `9 + 10` | 19 |
| `4 5 6 7` | `4 + 7` | `5 + 6` | 11 |
| `1 2 3` | `3` | `1 + 2` | 3 |

When `n % 4 == 0`, the groups cover everything. When `n % 4 == 3`, the only
leftovers are `1, 2, 3`, and `3 = 1 + 2`. Each part balances on its own, so the
whole split balances too. This is the default solution. Both versions take
**O(n)** time and use **O(n)** space to store the sets.
