# Graveyard

A dead idea never comes back under a new name or with new settings.

# Refused by the halal gate, never tested

- **funding_carry** (Hold spot, short the perpetual, collect funding): instrument 'perpetual' is not spot; side 'short' means selling something you do not own; uses funding_income
- **unlock_short** (Short a coin before new supply unlocks): instrument 'perpetual' is not spot; side 'short' means selling something you do not own; uses short
- **leveraged_rebound** (Buy liquidation crashes with borrowed money): instrument 'futures' is not spot; uses leverage
- **idle_cash_yield** (Earn yield on idle stablecoins): instrument 'lending' is not spot; uses stablecoin_yield; uses lending

# Could not be tested

- Token unlocks: no verified calendar with the date each unlock became public. Marked missing, not guessed.
- Index rebalances: no verified calendar. Marked missing, not guessed.
- Liquidation totals: no free full history. `flush_rebound` uses heavy-volume drops as a stand-in.

# Scored or tested, and buried

## btc_leads
- **Behaviour:** After a big Bitcoin jump, a coin that has not moved yet catches up.
- **Why it repeats:** People watch Bitcoin first and turn to other coins afterwards.
- **Trigger:** Bitcoin rises over 3x its normal hourly move while the coin rises less than half as much as Bitcoin.
- **Holds for:** 12 hours
- **Proved wrong if:** The lagging coins do no better than simply buying Bitcoin at the same moment.
- **Source:** Lead-lag idea; not confirmed in tonight's search.
- **Score:** lead 8/12, redteam 7/12 -> 7
- **Died at:** scoring, 7/12. lead-lag idea but its own source says unconfirmed.

## evening_drift
- **Behaviour:** Bitcoin tends to rise between 21:00 and 23:00 UTC.
- **Why it repeats:** US stock markets have closed and day traders have finished selling, so the remaining flow is mostly buyers.
- **Trigger:** Every day at 21:00 UTC.
- **Holds for:** 2 hours
- **Proved wrong if:** The two-hour gain is smaller than the cost of buying and selling.
- **Source:** Padysak & Vojtko, Quantpedia, Gemini data 2015-2022 (in-sample).
- **Score:** lead 9/12, redteam 8/12 -> 8
- **Died at:** scoring, 8/12. published but in-sample only and a thin reason.

## expiry_relief
- **Behaviour:** Bitcoin and Ether rise in the days after monthly options expire.
- **Why it repeats:** Hedgers who were holding price in place close their hedges once the options are gone.
- **Trigger:** Last Friday of the month, 08:00 UTC (public, fixed schedule).
- **Holds for:** 72 hours
- **Proved wrong if:** The three days after expiry are no better than the same days shifted by one day.
- **Source:** Market folklore; no study confirmed tonight.
- **Score:** lead 8/12, redteam 8/12 -> 8
- **Died at:** scoring, 8/12. folklore.

## funding_reset_spot
- **Behaviour:** Spot Bitcoin recovers in the hour or two after each funding time.
- **Why it repeats:** Traders who close positions to dodge the payment have finished by then.
- **Trigger:** Every day at 00:00, 08:00 and 16:00 UTC.
- **Holds for:** 2 hours
- **Proved wrong if:** The two-hour move is smaller than trading costs.
- **Source:** Blueprint page 2 (funding resets).
- **Score:** lead 7/12, redteam 7/12 -> 7
- **Died at:** scoring, 7/12. no evidence found; two-hour moves barely cover costs.

## month_turn
- **Behaviour:** Prices rise from the last day of the month into the first days of the next.
- **Why it repeats:** Salaries, savings plans and fund contributions are invested around the same dates every month.
- **Trigger:** Close of the second-to-last UTC day of each month.
- **Holds for:** 96 hours
- **Proved wrong if:** Those four days are no better than the days just before or after.
- **Source:** Turn-of-month effect is documented in stocks; not confirmed for crypto tonight.
- **Score:** lead 8/12, redteam 8/12 -> 8
- **Died at:** scoring, 8/12. seen in stocks only.

## us_open_push
- **Behaviour:** When the first US hour is strongly up, the rest of the US day follows.
- **Why it repeats:** Large US orders are split into pieces and worked through the day.
- **Trigger:** The 14:00-15:00 UTC hour rises more than 2x its normal hourly move.
- **Holds for:** 6 hours
- **Proved wrong if:** Later hours after a strong open are no better than other afternoons.
- **Source:** Idea from the blueprint; intraday momentum is documented in US stocks, not confirmed for crypto tonight.
- **Score:** lead 8/12, redteam 8/12 -> 8
- **Died at:** scoring, 8/12. seen in US stocks only.
