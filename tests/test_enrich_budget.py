import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import enrich_budget as eb


class ApolloTests(unittest.TestCase):
    def test_one_credit_per_match(self):
        c = eb.apollo_credits(1000, 0.5, 0)
        self.assertEqual((c["matched"], c["total"]), (500, 500))

    def test_mobile_is_eight_credits_each(self):
        c = eb.apollo_credits(1000, 1.0, 0.1)
        self.assertEqual(c["phones"], 100)
        self.assertEqual(c["mobile_credits"], 800)
        self.assertEqual(c["total"], 1800)

    def test_zero_matches_cost_nothing(self):
        self.assertEqual(eb.apollo_credits(500, 0, 0.5)["total"], 0)

    def test_annual_seats_use_yearly_credits(self):
        rows = {r["plan"]: r for r in eb.apollo_plans(60000, "annual")}
        self.assertEqual(rows["Basic"]["seats"], 2)          # 30,000 per seat a year
        self.assertEqual(rows["Basic"]["price_per_year"], 49 * 2 * 12)
        self.assertEqual(rows["Professional"]["seats"], 2)   # 48,000 per seat a year

    def test_monthly_uses_monthly_credits(self):
        rows = {r["plan"]: r for r in eb.apollo_plans(30000, "monthly")}
        self.assertEqual(rows["Basic"]["seats"], 1)          # 2,500 a month covers 30,000 / 12
        self.assertEqual(rows["Basic"]["price_per_year"], 65 * 12)

    def test_organization_is_annual_only_and_three_seats(self):
        monthly = {r["plan"]: r for r in eb.apollo_plans(1000, "monthly")}
        self.assertIn("annual billing only", monthly["Organization"]["note"])
        annual = {r["plan"]: r for r in eb.apollo_plans(1000, "annual")}
        self.assertEqual(annual["Organization"]["seats"], 3)

    def test_free_plan_flags_extra_seats(self):
        rows = {r["plan"]: r for r in eb.apollo_plans(5000, "annual")}
        self.assertIn("not stated", rows["Free"]["note"])
        rows = {r["plan"]: r for r in eb.apollo_plans(500, "annual")}
        self.assertNotIn("note", rows["Free"])

    def test_min_seats_respected(self):
        rows = {r["plan"]: r for r in eb.apollo_plans(10, "annual", min_seats=4)}
        self.assertEqual(rows["Basic"]["seats"], 4)

    def test_bulk_requests_of_ten(self):
        self.assertEqual(eb.apollo_calls(95)["requests"], 10)

    def test_free_days_at_600_a_day(self):
        self.assertEqual(eb.apollo_calls(10000)["days_free_at_daily_cap"], 2)  # 1,000 requests


class ZoomInfoTests(unittest.TestCase):
    def test_price_per_credit(self):
        z = eb.zoominfo_cost(10000, 1.0)
        self.assertEqual(z["data_credits"], 10000)
        self.assertEqual(z["usd"], 3800.0)

    def test_free_signup_credits_reduce_bill(self):
        z = eb.zoominfo_cost(2000, 1.0, free_credits_left=1000)
        self.assertEqual(z["billable_credits"], 1000)
        self.assertEqual(z["usd"], 380.0)

    def test_minimum_topup_is_twenty(self):
        self.assertEqual(eb.zoominfo_cost(10, 1.0)["usd"], 20.0)

    def test_nothing_to_buy_is_zero(self):
        self.assertEqual(eb.zoominfo_cost(500, 1.0, free_credits_left=1000)["usd"], 0)

    def test_mobiles_not_stated(self):
        self.assertIn("not stated", eb.zoominfo_cost(100, 1.0)["mobiles"])

    def test_calls_of_25(self):
        z = eb.zoominfo_calls(1000)
        self.assertEqual(z["requests"], 40)
        self.assertEqual(z["seconds_standard"], 1.6)


class CliTests(unittest.TestCase):
    def test_render_mentions_source_and_read_date(self):
        text = eb.render(eb.plan(1000, 0.5, 0.1), 1000)
        self.assertIn("apollo-vs-zoominfo", text)
        self.assertIn("read 28 Nov 2026", text)

    def test_main_rejects_bad_rate(self):
        self.assertEqual(eb.main(["--records", "10", "--match-rate", "2"]), 2)


if __name__ == "__main__":
    unittest.main()
