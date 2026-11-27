# apollo-zoominfo-enrich-budget

A small Python command-line tool for the comparison
[Apollo vs ZoomInfo](https://www.onegtmlab.dev/tool-directory/compare/apollo-vs-zoominfo) in the OneGTMLab tool directory.
Give it a list size and it works out the credits, seats, dollars, API calls and time to enrich that list on Apollo and on ZoomInfo's GTM AI,
using only the rules the page states. The page was verified on 25 Oct 2026 and read again on 28 Nov 2026.

What the page says, and what the tool does with it:

- **Apollo:** 1 credit per matched person on enrichment (0 if nothing credit-consuming is found), 8 credits per mobile returned.
  Plans are per seat with credits per seat that do not roll over: Free 900 a year (annual) or 75 a month, Basic $49 annual or $65 monthly with 30,000 a year or 2,500 a month,
  Professional $79 or $99 with 48,000 a year or 4,000 a month, Organization $119 annual billing only, 3 seats minimum, 72,000 a year.
  The tool turns your credits into seats and a yearly price per plan.
- **ZoomInfo (GTM AI):** 1 data credit per new record enriched, $0.38 per data credit at the $1,000 spend tier, top-ups from $20,
  1,000 free data credits at signup. Mobile phones are listed under Enterprise packages, so the tool prints "not stated" for mobiles instead of a price.
- **Bulk and speed:** Apollo bulk enrichment takes up to 10 records per request and paid plans allow 1,000 enrichment requests a minute
  (Free: 50 a minute, 200 an hour, 600 a day). ZoomInfo takes 25 records per API call at 25 requests a second on the Standard tier.

Two assumptions are printed in the code and are yours to change: the 8 credits per Apollo mobile are added on top of the 1 per match
(the page does not say whether the 8 includes the 1), and ZoomInfo charges only matched records (charging misses is not stated).
Match rate and mobile share are numbers you supply; the page gives none.

```bash
python3 enrich_budget.py --records 12000 --match-rate 0.7 --mobile-share 0.2
python3 enrich_budget.py --records 3000 --match-rate 0.6 --billing monthly --free-credits-left 1000
python3 enrich_budget.py --records 500 --json
```

Python 3.8 or later, standard library only. Prices change; re-read the page before you rely on a figure.

## Test

```bash
python3 -m unittest discover -s tests -v
```

The list sizes and rates in `examples/` are made up for illustration. MIT licensed.
