# Scoring an idea (0 to 12). Fixed before any test.

| Question | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| **Cause** - why would people do it again? | no reason | folklore, or only seen in other markets | clear reason, thin evidence | clear reason plus published crypto evidence |
| **Timing** - is the trigger visible before buying? | no | partly | yes, but date is estimated | yes, on a closed candle or fixed calendar |
| **History** - separate event days in research data | under 20 | 20-99 | 100-299 | 300+ |
| **Room** - typical move divided by round-trip cost | under 1.5x | 1.5-3x | 3-6x | 6x+ |

The Lead and the red team score separately. The **lower total wins**. Under 9, the idea is buried without a test.
History and Room come from `python -m backtest.lab facts`, which reports the size of moves but never their direction.
