#!/usr/bin/env python3
"""Credits, seats, API calls and time to enrich a list on Apollo or ZoomInfo (GTM AI).

Every rule below comes from the OneGTMLab comparison page
https://www.onegtmlab.dev/tool-directory/compare/apollo-vs-zoominfo
(page verified 25 Oct 2026, read 28 Nov 2026). Where the page is silent the
tool says "not stated" instead of guessing. Standard library only.
"""
import argparse
import json
import math
import sys

SOURCE = "https://www.onegtmlab.dev/tool-directory/compare/apollo-vs-zoominfo"
READ = "page verified 25 Oct 2026, read 28 Nov 2026"

# Apollo: 1 credit per matched person, 8 per mobile returned, 10 records per bulk request.
APOLLO = {
    "email_credits_per_match": 1,
    "mobile_credits": 8,
    "bulk_size": 10,
    "paid_enrich_per_min": 1000,
    "free_limits": {"per_min": 50, "per_hour": 200, "per_day": 600},
    # plan: (annual $/seat/mo, monthly $/seat/mo, credits/seat/yr annual, credits/seat/mo monthly, min seats)
    "plans": {
        "Free": (0, 0, 900, 75, 1),
        "Basic": (49, 65, 30000, 2500, 1),
        "Professional": (79, 99, 48000, 4000, 1),
        "Organization": (119, None, 72000, None, 3),
    },
}

# ZoomInfo GTM AI: 1 data credit per new record, $0.38 each at the $1,000 spend tier.
ZOOMINFO = {
    "credits_per_record": 1,
    "price_per_credit": 0.38,
    "price_tier_note": "$0.38 per data credit is the price at the $1,000 spend tier; other tiers: not stated",
    "bulk_size": 25,
    "requests_per_sec": 25,
    "free_signup_credits": 1000,
    "min_topup": 20,
}


def ceil_div(a, b):
    return -(-int(a) // int(b))


def apollo_credits(records, match_rate, mobile_share):
    """Credits for `records` people. Assumes the 8 per mobile adds to the 1 per match
    (the page does not say whether the 8 includes the 1)."""
    matched = round(records * match_rate)
    phones = round(matched * mobile_share)
    email = matched * APOLLO["email_credits_per_match"]
    mobile = phones * APOLLO["mobile_credits"]
    return {"matched": matched, "phones": phones, "email_credits": email,
            "mobile_credits": mobile, "total": email + mobile}


def apollo_plans(credits_needed, billing, min_seats=1):
    """Seats and yearly cost per plan. Credits are treated as adding up across seats
    (the page says 'per seat'; pooling is not stated). Organization is annual only."""
    rows = []
    year_need = credits_needed
    for name, (annual, monthly, cr_year, cr_month, mseats) in APOLLO["plans"].items():
        if billing == "monthly":
            if monthly is None or cr_month is None:
                rows.append({"plan": name, "billing": billing, "note": "annual billing only"})
                continue
            seats = max(ceil_div(math.ceil(year_need / 12), cr_month), mseats, min_seats)
            price = monthly * seats * 12
        else:
            seats = max(ceil_div(year_need, cr_year), mseats, min_seats)
            price = annual * seats * 12
        row = {"plan": name, "billing": billing, "seats": seats, "price_per_year": price}
        if name == "Free" and seats > max(min_seats, 1):
            row["note"] = "needs %d seats of credits; how many Free seats are allowed: not stated" % seats
        rows.append(row)
    return rows


def apollo_calls(records):
    calls = ceil_div(records, APOLLO["bulk_size"])
    return {"requests": calls,
            "minutes_paid": round(calls / APOLLO["paid_enrich_per_min"], 2),
            "days_free_at_daily_cap": ceil_div(calls, APOLLO["free_limits"]["per_day"])}


def zoominfo_cost(records, match_rate, free_credits_left=0):
    """Data credits for matched records. Assumes only matched records are charged
    (the page says '1 data credit per new record enriched'; charging misses is not stated)."""
    matched = round(records * match_rate)
    credits = matched * ZOOMINFO["credits_per_record"]
    billable = max(credits - free_credits_left, 0)
    cost = round(billable * ZOOMINFO["price_per_credit"], 2)
    if 0 < cost < ZOOMINFO["min_topup"]:
        cost = float(ZOOMINFO["min_topup"])
    return {"matched": matched, "data_credits": credits, "billable_credits": billable,
            "usd": cost, "mobiles": "not stated (mobile data is listed under Enterprise packages)"}


def zoominfo_calls(records):
    calls = ceil_div(records, ZOOMINFO["bulk_size"])
    return {"requests": calls, "seconds_standard": round(calls / ZOOMINFO["requests_per_sec"], 2)}


def plan(records, match_rate, mobile_share, billing="annual", min_seats=1, free_credits_left=0):
    a = apollo_credits(records, match_rate, mobile_share)
    return {
        "source": SOURCE, "read": READ,
        "apollo": {"credits": a, "plans": apollo_plans(a["total"], billing, min_seats), "calls": apollo_calls(records)},
        "zoominfo": {"cost": zoominfo_cost(records, match_rate, free_credits_left),
                     "calls": zoominfo_calls(records), "price_note": ZOOMINFO["price_tier_note"]},
    }


def render(p, records):
    a, z = p["apollo"], p["zoominfo"]
    out = ["Source: %s (%s)" % (p["source"], p["read"]), "Records: %d" % records, "", "APOLLO"]
    c = a["credits"]
    out.append("  matched %d, mobiles %d -> %d credits (%d email + %d mobile)" % (
        c["matched"], c["phones"], c["total"], c["email_credits"], c["mobile_credits"]))
    for r in a["plans"]:
        if "seats" not in r:
            out.append("  %-13s %s" % (r["plan"], r["note"]))
        elif "note" in r:
            out.append("  %-13s %s" % (r["plan"], r["note"]))
        else:
            out.append("  %-13s %d seat(s), $%d a year, %s billing" % (r["plan"], r["seats"], r["price_per_year"], r["billing"]))
    k = a["calls"]
    out.append("  %d bulk requests of 10: about %s min on a paid plan; %d day(s) on Free at its 600 a day cap" % (
        k["requests"], k["minutes_paid"], k["days_free_at_daily_cap"]))
    out += ["", "ZOOMINFO (GTM AI)"]
    zc = z["cost"]
    out.append("  matched %d -> %d data credits, %d billable -> $%.2f" % (zc["matched"], zc["data_credits"], zc["billable_credits"], zc["usd"]))
    out.append("  mobiles: %s" % zc["mobiles"])
    out.append("  %d requests of 25: about %s s at 25 a second (Standard)" % (z["calls"]["requests"], z["calls"]["seconds_standard"]))
    out.append("  note: %s" % z["price_note"])
    return "\n".join(out)


def build_parser():
    ap = argparse.ArgumentParser(description="Apollo vs ZoomInfo enrichment budget from published rules.")
    ap.add_argument("--records", type=int, required=True, help="people to enrich")
    ap.add_argument("--match-rate", type=float, default=1.0, help="share matched, 0 to 1 (yours, not from the page)")
    ap.add_argument("--mobile-share", type=float, default=0.0, help="share of matched people you also want a mobile for")
    ap.add_argument("--billing", choices=["annual", "monthly"], default="annual")
    ap.add_argument("--min-seats", type=int, default=1)
    ap.add_argument("--free-credits-left", type=int, default=0, help="ZoomInfo signup credits you still hold")
    ap.add_argument("--json", action="store_true")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not (0 <= args.match_rate <= 1 and 0 <= args.mobile_share <= 1) or args.records < 0:
        print("records must be >= 0; match-rate and mobile-share must be between 0 and 1", file=sys.stderr)
        return 2
    p = plan(args.records, args.match_rate, args.mobile_share, args.billing, args.min_seats, args.free_credits_left)
    print(json.dumps(p, indent=2) if args.json else render(p, args.records))
    return 0


if __name__ == "__main__":
    sys.exit(main())
