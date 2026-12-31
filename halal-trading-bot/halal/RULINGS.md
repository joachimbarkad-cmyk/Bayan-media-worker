# What scholars say, and what this bot does about it

**This is not a fatwa.** The code enforces a strict set of trading rules. It cannot settle whether crypto itself is halal, and scholars disagree.

I could not open the original rulings from this environment. Everything below comes from search extracts read on 2026-12-31. Please open the links.

## The disagreement

| Who | Position reported | Source |
|---|---|---|
| **Mufti Taqi Usmani** (Karachi), June 2026 | Crypto trading is **not permissible**, including Bitcoin, Ethereum and stablecoins such as USDT, because crypto is not *mal* (property) | [ProPakistani](https://propakistani.pk/2026/07/09/pakistans-top-mufti-declares-crypto-trading-haram/), [The Nation](https://www.nation.com.pk/10-Jul-2026/mufti-taqi-usmani-declares-cryptocurrency-transactions-impermissible) |
| **International Islamic Fiqh Academy** (OIC), Resolution 237, 2019 | Reported as **undecided**; more study requested | [Resolution page](https://iifa-aifi.org/en/5980.html) |
| **Securities Commission Malaysia**, Shariah Advisory Council | **Permissible** to invest in and trade a named list of coins, on exchanges registered in Malaysia | [Official list](https://www.sc.com.my/digital-assets) |

If you follow the first view, do not use this with real money. No setting in this bot changes that.

## The rules the code enforces

| Rule | Why | Where |
|---|---|---|
| Spot only. No futures, perpetuals or options | Widely rejected: no real ownership, and funding payments resemble interest | `halal_gate.py` |
| Buy first, sell only what you own. No shorting | Hadith: "ولا ربح ما لم يضمن ولا بيع ما ليس عندك" (no profit from what one does not bear the risk of, no selling what you do not have). Text found in al-Bayhaqi, *al-Sunan al-Kubra* 5/438 (Ilmiyya) | `check_sell` |
| Settled cash only. No leverage or margin | Borrowing to trade brings in interest | `check_buy` |
| No lending, staking yield, stablecoin yield or funding income | Interest, or too close to it | `rules.json` |
| Only 13 coins from the Malaysian list | An outside body chose them, not Claude | `rules.json` |
| SNX, UNI and WLD held back although listed | SNX's protocol runs perpetual futures; the others need your scholar's view | `rules.json` |

## Questions to take to a scholar you trust

1. Is buying and selling these coins permissible for me at all, given the 2026 ruling?
2. Prices here are quoted in USDT, a stablecoin whose issuer earns interest on its reserves. May I hold it between trades?
3. Is short-term trading (hours to weeks) acceptable, or is it too close to speculation?
4. Is an automatic stop order acceptable once the coin is fully mine?
5. Some ideas read a derivatives calendar as public information, without trading derivatives. Is that acceptable?
6. How should zakat be worked out on a trading balance?
