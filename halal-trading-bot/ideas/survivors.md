# Survivors: passed everything so far

## flush_rebound
- **Behaviour:** A sudden drop on very heavy volume bounces over the next day.
- **Why it repeats:** Leveraged traders are sold out by force, at any price. When the forced selling ends, patient cash buyers are paid for having waited.
- **Trigger:** One hour falls more than 4x its normal hourly move AND trades over 3x the 7-day average volume.
- **Holds for:** 24 hours
- **Proved wrong if:** The day after such drops is no better than an ordinary day at the same hour.
- **Source:** Mean reversion in Bitstamp minute data (Ledger, Pitt). Against: K33 finds weak 30-day returns after liquidation spikes.
- **Score:** lead 11/12, redteam 10/12 -> 10

## round_reclaim
- **Behaviour:** Price dips under a big round number, triggers the stops there, and recovers.
- **Why it repeats:** People place stop orders just under round prices. Once those are used up, the extra sellers are gone.
- **Trigger:** Price was above a round level for the previous 24 hours, dips below it, and closes back above within the same hour.
- **Holds for:** 24 hours
- **Proved wrong if:** Reclaims of round levels do no better than ordinary hours.
- **Source:** Round-number clustering is well known in currencies; no crypto study confirmed in tonight's search.
- **Score:** lead 10/12, redteam 9/12 -> 9

## slow_trend
- **Behaviour:** A coin that closes at a new 50-day high keeps rising for weeks.
- **Why it repeats:** News spreads slowly and people wait for proof before buying, so buyers arrive over weeks, not at once.
- **Trigger:** Daily close is the highest close of the last 50 days.
- **Holds for:** 480 hours
- **Proved wrong if:** The 20 days after a new high are no better than ordinary 20-day periods in the same season.
- **Source:** Donchian trend paper on a survivorship-free crypto dataset (Swiss Finance Institute rp2580); Han, Kang & Ryu find time-series momentum strong but concentrated in rising markets.
- **Score:** lead 11/12, redteam 11/12 -> 11

## weekend_dip
- **Behaviour:** A sharp weekend fall is partly undone on Monday.
- **Why it repeats:** Banks and funds are away at weekends, so a small seller moves price too far. Normal depth returns on Monday.
- **Trigger:** Price at Sunday 23:00-24:00 UTC closes at least 4% below Friday's 24:00 UTC close.
- **Holds for:** 24 hours
- **Proved wrong if:** Mondays after a weekend fall do no better than other Mondays.
- **Source:** Quantpedia reports weekend returns behave differently from weekdays; no independent replication found.
- **Score:** lead 10/12, redteam 10/12 -> 10
