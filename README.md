# Semantic contracts for macro data: stop confusing CPI levels with inflation

## Named object

Use the FRED CPIAUCSL series as the named object: the U.S. Consumer Price Index from the Federal Reserve Economic Data (FRED) graph CSV endpoint, paired with the UNRATE series as a sanity check on units and scale. The technique also lines up with the FRED-SemBench benchmark, which freezes 50 macro concepts and their official CSV responses for semantic QA.

Primary sources:
- FRED-SemBench paper: https://arxiv.org/abs/2612.38919
- Public release cited in the paper: https://github.com/wjh19990923/fred-sembench/releases/tag/v1.0.0-paper

## Stake

The number is not decorative. If you are estimating inflation, comparing macro regimes, or building an LLM-powered data assistant, the distinction between a level index and a rate changes the claim. A CPI level around 300-plus says nothing by itself about inflation pressure. The policy question hangs on the transformed number: the 12-month change in the index, reported in percent.

## Naive path

The obvious mistake is to ask for “inflation” and return the latest CPI level because the series name looks right. That produces a wrong number: something in the 300s, not a percent rate. It is the wrong unit, the wrong interpretation, and the wrong answer for a macro question.

The same failure shows up in the FRED-SemBench paper: retrieval can find a valid observation while still getting the series, transform, unit, or temporal interpretation wrong. In other words, you can be numerically precise and still be economically wrong.

## Technique

Treat the question as a semantic contract, not a free-text prompt. The contract has four fields:

1. **Series** — which observable is being queried
2. **Transform** — level, change, year-over-year change, or ratio
3. **Unit** — index points, percent, basis points, dollars, etc.
4. **Snapshot** — which vintage or download date is allowed

The code in `tutorial.py` fetches the live FRED CSV for CPIAUCSL and UNRATE, computes the 12-month CPI change, and prints both the naive wrong answer and the correct transformed answer.

RELAI, made explicit:
- **Examine** the object: inspect the series download and the date index.
- **eXplain** the stake: decide whether you need a level or a rate.
- **Probe** assumptions: ask what breaks if the series is revised or the unit changes.
- **Link to economics**: this is series selection and transformation discipline, the same discipline behind macro releases, ALFRED-style vintages, and factor construction.
- **Output prediction**: guess the latest CPI level and the 12-month inflation rate before running the script.
- **Recreate**: run `python tutorial.py`.
- **Extend**: add a second series and make the checker refuse unsupported comparisons, such as mixing CPI and PCE without an explicit bridge.

## You will get this wrong

- You will return the index level when the user asked for inflation.
- You will compute month-over-month change when the question asked for year-over-year change.
- You will confuse a seasonally adjusted series with an unadjusted one.
- You will mix a current observation with a vintage that did not exist at the claim date.
- You will answer a comparison question with two incompatible units and not notice.
- You will over-trust a plausible looking text answer from an LLM even when the unit is wrong.

## Controversy

Applied researchers disagree about how much of this should be encoded as a hard semantic layer and how much should be left to the user. A strict layer reduces wrong-number answers, but it can also refuse underspecified questions that a human analyst would answer with judgment. The deeper disagreement is not whether mistakes happen; it is whether the system should answer quickly, abstain aggressively, or force the user to make the transform and unit explicit.

FRED-SemBench is useful because it makes that disagreement concrete. It separates retrieval from semantic correctness and shows that “found the number” is not the same as “answered the question.”