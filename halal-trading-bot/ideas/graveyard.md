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

## flush_rebound
- **Behaviour:** A sudden drop on very heavy volume bounces over the next day.
- **Why it repeats:** Leveraged traders are sold out by force, at any price. When the forced selling ends, patient cash buyers are paid for having waited.
- **Trigger:** One hour falls more than 4x its normal hourly move AND trades over 3x the 7-day average volume.
- **Holds for:** 24 hours
- **Proved wrong if:** The day after such drops is no better than an ordinary day at the same hour.
- **Source:** Mean reversion in Bitstamp minute data (Ledger, Pitt). Against: K33 finds weak 30-day returns after liquidation spikes.
- **Score:** lead 11/12, redteam 10/12 -> 10
- **Died at:** napkin (2026-12-31)
- **napkin FAIL:** 6/20 moved up; median after costs -1.77% vs ordinary +0.26%; 2024-04-30 to 2024-08-24
- **twins FAIL:** 1731 trades in 471 separate periods; average -0.597% after costs (t=-1.6); late twin +0.017%, ordinary moments -0.228%, Bitcoin same window -0.659%; average result after costs is not positive; does not beat late twin (+0.017%); does not beat ordinary moments (-0.228%)
- **research_backtest FAIL:** 755 trades, -17.70% of account, profit factor 0.63, worst fall 18.3%; periods -5.36% (205) / -2.35% (251) / -9.99% (299); the 5% STOP would have fired on 2019-07-14; fewer than 2 of 3 periods positive; overall result not positive; profit factor 0.63 is under 1.2; worst fall 18.3% is over 8%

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

## round_reclaim
- **Behaviour:** Price dips under a big round number, triggers the stops there, and recovers.
- **Why it repeats:** People place stop orders just under round prices. Once those are used up, the extra sellers are gone.
- **Trigger:** Price was above a round level for the previous 24 hours, dips below it, and closes back above within the same hour.
- **Holds for:** 24 hours
- **Proved wrong if:** Reclaims of round levels do no better than ordinary hours.
- **Source:** Round-number clustering is well known in currencies; no crypto study confirmed in tonight's search.
- **Score:** lead 10/12, redteam 9/12 -> 9
- **Died at:** napkin (2026-12-31)
- **napkin FAIL:** 8/20 moved up; median after costs -1.11% vs ordinary -1.41%; 2024-06-20 to 2024-08-15
- **twins PASS:** 1790 trades in 927 separate periods; average +0.038% after costs (t=2.1); late twin -0.246%, ordinary moments -0.110%, Bitcoin same window -0.098%
- **research_backtest FAIL:** 1285 trades, -15.13% of account, profit factor 0.76, worst fall 16.4%; periods -4.30% (292) / -3.50% (506) / -7.34% (487); the 5% STOP would have fired on 2019-09-24; fewer than 2 of 3 periods positive; overall result not positive; profit factor 0.76 is under 1.2; worst fall 16.4% is over 8%

## slow_trend
- **Behaviour:** A coin that closes at a new 50-day high keeps rising for weeks.
- **Why it repeats:** News spreads slowly and people wait for proof before buying, so buyers arrive over weeks, not at once.
- **Trigger:** Daily close is the highest close of the last 50 days.
- **Holds for:** 480 hours
- **Proved wrong if:** The 20 days after a new high are no better than ordinary 20-day periods in the same season.
- **Source:** Donchian trend paper on a survivorship-free crypto dataset (Swiss Finance Institute rp2580); Han, Kang & Ryu find time-series momentum strong but concentrated in rising markets.
- **Score:** lead 11/12, redteam 11/12 -> 11
- **Died at:** napkin (2026-12-31)
- **napkin FAIL:** 9/20 moved up; median after costs -2.53% vs ordinary -4.58%; 2022-11-02 to 2024-07-15
- **twins PASS:** 374 trades in 84 separate periods; average +8.294% after costs (t=2.0); late twin -10.089%, ordinary moments -2.933%, Bitcoin same window +2.270%
- **research_backtest PASS:** 127 trades, +12.05% of account, profit factor 2.23, worst fall 2.2%; periods +3.08% (30) / +7.61% (51) / +1.36% (46)
- **faded_coin_audit PASS:** allowed: 374 trades, average +8.29%, median +0.45%, winners 51%, average without the best 5% of trades +2.70%, t=2.0 over 84 periods | faded: 657 trades, average +8.25%, median +1.18%, winners 52%, average without the best 5% of trades +2.76%, t=1.0 over 85 periods

## us_open_push
- **Behaviour:** When the first US hour is strongly up, the rest of the US day follows.
- **Why it repeats:** Large US orders are split into pieces and worked through the day.
- **Trigger:** The 14:00-15:00 UTC hour rises more than 2x its normal hourly move.
- **Holds for:** 6 hours
- **Proved wrong if:** Later hours after a strong open are no better than other afternoons.
- **Source:** Idea from the blueprint; intraday momentum is documented in US stocks, not confirmed for crypto tonight.
- **Score:** lead 8/12, redteam 8/12 -> 8
- **Died at:** scoring, 8/12. seen in US stocks only.

## weekend_dip
- **Behaviour:** A sharp weekend fall is partly undone on Monday.
- **Why it repeats:** Banks and funds are away at weekends, so a small seller moves price too far. Normal depth returns on Monday.
- **Trigger:** Price at Sunday 23:00-24:00 UTC closes at least 4% below Friday's 24:00 UTC close.
- **Holds for:** 24 hours
- **Proved wrong if:** Mondays after a weekend fall do no better than other Mondays.
- **Source:** Quantpedia reports weekend returns behave differently from weekdays; no independent replication found.
- **Score:** lead 10/12, redteam 10/12 -> 10
- **Died at:** napkin (2026-12-31)
- **napkin FAIL:** 9/20 moved up; median after costs -1.09% vs ordinary -1.05%; 2023-06-11 to 2024-08-11
- **twins FAIL:** 560 trades in 147 separate periods; average -0.256% after costs (t=-1.3); late twin -0.419%, ordinary moments -0.430%, Bitcoin same window +0.134%; average result after costs is not positive; does not beat buying Bitcoin at the same time (-0.243% vs +0.134%)
- **research_backtest FAIL:** 249 trades, -2.45% of account, profit factor 0.83, worst fall 3.6%; periods -1.30% (70) / +0.48% (109) / -1.63% (70); fewer than 2 of 3 periods positive; overall result not positive; profit factor 0.83 is under 1.2
