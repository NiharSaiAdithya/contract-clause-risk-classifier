# Plain-English guide to the 26 categories (for human-eval rating)

You do NOT need legal training to do this rating. The question you're answering is **"do the
highlighted words relate to this topic?"** — a reading-comprehension check, not a legal-soundness
judgment. For each category below: what it means in plain English, and the kind of words you'd
expect SHAP to highlight if the model is working correctly.

| Category | Plain English | Expect to see highlighted |
|---|---|---|
| Termination | A party can end the agreement early | terminate, notice, convenience, breach |
| Auto-Renewal | Contract renews itself unless someone opts out | renew, automatically, term, extend |
| Governing Law | Which state/country's laws apply / where disputes go | governed, laws of, jurisdiction, courts |
| Limitation of Liability | Caps how much one party can be sued for | liable, exceed, cap, damages, limited |
| License Grant | One party lets the other use its product/IP/tech | grant, license, right to use, non-exclusive |
| Audit Rights | One party can inspect the other's records/books | audit, inspect, examine, records, review |
| Anti-Assignment | Can't hand the contract off to a third party without consent | assign, transfer, consent, third party |
| Insurance | Requires keeping an insurance policy | insurance, coverage, policy, maintain |
| Post-Termination Services | Obligations that continue after the contract ends | after termination, transition, continue to provide |
| Revenue/Profit Sharing | One party gets a cut of revenue/profit/sales | percent, revenue, net sales, royalty, commission |
| Minimum Commitment | Must buy/use/pay at least some minimum amount | minimum, at least, commit, quantity, purchase |
| Exclusivity | Restricts dealing with competitors/other parties | exclusive, sole, no other, solely |
| Rofr/Rofo/Rofn | Gets first shot before the other party deals with someone else | first right, first refusal, first offer, before offering |
| Ip Ownership Assignment | Hands over ownership of IP created under the deal | assign, ownership, intellectual property, vests in |
| Non-Transferable License | The license given can't be passed on to someone else | non-transferable, may not transfer, personal to |
| Non-Compete | Can't compete in a business/market for a period | compete, restrict, period, geographic area |
| Change Of Control | Something happens if a party gets bought/merged | change of control, acquisition, merger, successor |
| Volume Restriction | Limits on how much can be bought/sold/used | volume, quantity, units, cap, maximum |
| Warranty Duration | How long a warranty on goods/services lasts | warrant, warranty period, days, months, years |
| Covenant Not To Sue | Agreement not to bring legal action | not to sue, release, waive, claims |
| Irrevocable Or Perpetual License | A license that can't be revoked / never expires | irrevocable, perpetual, in perpetuity |
| Competitive Restriction Exception | A carve-out/exception to a non-compete or exclusivity rule | except, exception, notwithstanding, provided that |
| Liquidated Damages | Pre-agreed dollar amount owed if someone breaches | liquidated damages, agreed amount, penalty |
| Affiliate License-Licensee | The license extends to the licensee's affiliated companies | affiliate, subsidiary, affiliated companies |
| Joint Ip Ownership | Both parties jointly own the IP created together | jointly, joint ownership, co-own |
| Other | Doesn't fit any category above | (no consistent pattern expected) |

## How to use this while rating

1. Look up `true_label` (or `predicted_label`, if you want to judge the model's own reasoning for
   what it *actually* guessed) in the table above.
2. Read the "expect to see highlighted" column.
3. Compare against the `top_contributing_tokens` column in the CSV.
4. Score `plausibility_1_5`:
   - **5** = the highlighted words are exactly the kind listed (or clearly the same idea, just
     different wording)
   - **3-4** = related/plausible but not the strongest possible evidence
   - **1-2** = the highlighted words have nothing obviously to do with the topic

That's the whole judgment call — no case law, no statutes, just "does this word relate to that
topic, yes or no."
