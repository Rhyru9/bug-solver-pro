"""Regression floor for symptom phrasing. The phrasings were written before their first run and were
not used to tune keywords; they measure retrieval only, not diagnosis. Do not add keywords just to pass one."""

import os
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/bug-solver-pro/scripts"))
from core import investigation_plan, search, stem, words
from frameworks import framework_context
from recipe_index import search_recipes

PHRASINGS = [
    ("customers charged two times when gateway retries", {"duplicate-delivery", "retry-amplification", "commit-reply-ambiguity"}),
    ("two buyers got the last seat", {"check-then-act"}),
    ("payment request timed out but money was taken", {"commit-reply-ambiguity"}),
    ("order saved but event never published", {"commit-publish-gap"}),
    ("replica shows outdated profile", {"stale-projection"}),
    ("tenant A receives cached response of tenant B", {"tenant-state-leak"}),
    ("invoice sum is off by a cent", {"numeric-representation"}),
    ("birthday displayed one day earlier in another timezone", {"date-boundary"}),
    ("mobile app crashes since response field renamed", {"consumer-contract-drift"}),
    ("heap usage keeps climbing until restart", {"resource-retention"}),
    ("endpoint executes hundreds of queries", {"query-amplification"}),
    ("tests fail when executed in different order", {"shared-test-state"}),
    ("changing nested object also modifies original", {"aliasing-mutation"}),
    ("promise not awaited so response returns early", {"unawaited-work"}),
    ("exceptions silently ignored and empty list returned", {"swallowed-failure"}),
    ("second page repeats rows from first page", {"pagination-instability"}),
    ("loop skips last item in array", {"off-by-one-boundary"}),
    ("threads waiting forever on each other's locks", ['deadlock-lock-order']),
    ("connections exhausted under load requests waiting", {"pool-exhaustion"}),
    ("event loop blocked by synchronous parsing", {"scheduler-starvation"}),
    ("regex takes forever on long input", {"algorithmic-growth"}),
    ("mocked repository passes but real database fails", {"mocked-boundary-gap"}),
    ("adding log statement makes the bug disappear", {"observer-effect"}),
    ("regular user can call admin route", {"authorization-boundary"}),
    ("join doubles the revenue sum", {"query-cardinality"}),
    ("discount applied to customers who should not qualify", {"condition-mismatch"}),
    ("saving contact triggers sync that saves contact again", {"event-feedback-loop"}),
    ("nightly report generated three times once per server", {"scheduled-run-overlap"}),
    ("insert rejected because parent row does not exist", {"constraint-rejection"}),
    ("archived projects still counted in dashboard", {"implicit-scope-omitted"}),
    ("dashboard and export compute different totals for same order", {"duplicate-rule-drift"}),
    ("tests broke since bumping the orm minor version", {"dependency-behavior-change"}),
    ("fetch blocked by browser but works in postman", {"cross-origin-rejection"}),
    ("version 1.10 listed before 1.9", {"comparison-semantics"}),
    ("imported phone numbers ended up in the address column", {"positional-mapping"}),
    ("jobs vanish whenever we deploy workers", {"shutdown-interruption"}),
    ("token rejected not yet valid on one server", {"clock-disagreement"}),
    ("same failing job redelivered forever", {"poison-message"}),
    ("occasional ECONNRESET on first request after idle", {"stale-connection-reuse"}),
    ("large uploads return 413 from nginx", {"intermediary-limit"}),
    ("client misses notifications after network reconnect", {"reconnect-gap"}),
    ("users bounced back to login page right after signing in", {"session-cookie-scope"}),
    ("search crashes when name contains apostrophe", {"input-interpreted-as-code"}),
    ("kafka lag increasing all day", {"consumer-lag"}),
    ("query fast for most customers but slow for one", {"query-plan-change"}),
    ("site down while adding column to big table", {"schema-change-lock"}),
    ("pod restarted with exit code 137", {"host-resource-limit"}),
    ("output differs each run with identical input", {"uncontrolled-nondeterminism"}),
    ("changed the setting but app keeps using old value", {"effective-configuration"}),
    ("old defect reappeared after rollback", {"lost-fix"}),
]
# (framework, symptom, number of the playbook recipe that owns it)
RECIPE_PHRASINGS = [
    ("django", "saving the phone number brought back the old email", "04"),
    ("django", "still one query per author even though I prefetch", "05"),
    ("fastapi", "patching only the age wipes the name", "04"),
    ("fastapi", "counter value jumps between requests with four workers", "05"),
    ("flask", "item appended to cart in session is gone on next page", "04"),
    ("flask", "unknown api url returns html instead of json", "05"),
    ("laravel", "api url is null on production but fine locally", "04"),
    ("laravel", "jobs keep running the previous code after deploy", "05"),
    ("symfony", "admin path rule is never used", "04"),
    ("symfony", "entity manager is closed after one failed message", "05"),
    ("spring", "could not initialize proxy no session in scheduled task", "04"),
    ("spring", "repository test is green but production violates constraint", "05"),
    ("spring", "customer sees another customer's name under load", "06"),
    ("aspnet-core", "singleton service holds an old dbcontext", "04"),
    ("aspnet-core", "user is not authenticated inside my custom middleware", "05"),
    ("aspnet-core", "two admins edit the same product and one change vanishes", "06"),
    ("gin", "sending false for active gives validation error", "04"),
    ("gin", "auth middleware skipped on some endpoints", "05"),
    ("echo", "error happens but client gets 200 with empty body", "04"),
    ("echo", "path rewrite middleware has no effect", "05"),
    ("axum", "500 before handler code runs", "04"),
    ("axum", "other requests slow while a report is generated", "05"),
    ("actix-web", "thread sleep in handler blocks other users", "04"),
    ("actix-web", "middleware runs in the wrong order", "05"),
    ("rails", "submitted role attribute is not saved", "04"),
    ("rails", "order created near midnight counted on wrong day", "05"),
    ("rails", "duplicate emails despite uniqueness validation", "06"),
    ("express", "query id becomes an array", "04"),
    ("express", "users me goes to the id route", "05"),
    ("nest", "injected service undefined in global guard", "04"),
    ("nest", "password still returned although excluded", "05"),
    ("react", "interval always logs the initial count", "04"),
    ("react", "pushed to array but list does not rerender", "05"),
    ("nextjs", "staging image shows production public url", "04"),
    ("nextjs", "page shows the same time since build", "05"),
    ("vue", "assigning a new reactive object stops updates", "04"),
    ("vue", "watch does not fire when nested property changes", "05"),
    ("nuxt", "env variable ignored in production server", "04"),
    ("nuxt", "clicking submit twice sends no new request", "05"),
    ("svelte", "adding to a set does not update the list", "04"),
    ("svelte", "effect runs in infinite loop", "05"),
    ("sveltekit", "env value stays the same after redeploy without rebuild", "04"),
    ("sveltekit", "redirect inside try is caught as error", "05"),
    ("angular", "post request is never sent", "04"),
    ("angular", "callbacks continue after leaving the page", "05"),
    ("hono", "route defined before auth is not protected", "04"),
    ("hono", "env variable undefined on cloudflare workers", "05"),
]
UNRELATED = [
    "write onboarding guide for designers",
    "choose brand colors for landing page",
    "add dark mode toggle",
    "rename variables for readability",
    "plan quarterly roadmap meeting",
    "generate social media captions",
    "translate marketing page to french",
    "add pagination component to new page",
    "create new endpoint for exporting invoices",
    "resize hero image for mobile",
    "compare hosting provider prices",
    "draft privacy policy text",
]


class RetrievalQualityTests(unittest.TestCase):
    def test_unseen_phrasings_reach_an_applicable_pattern(self):
        first, missed = 0, []
        for query, expected in PHRASINGS:
            found = [row["id"] for row in search(query)["results"]]
            first += bool(found) and found[0] in expected
            if not set(found) & set(expected):
                missed.append((query, found))
        self.assertGreaterEqual(first, 43, missed)
        self.assertLessEqual(len(missed), 5, missed)

    def test_unrelated_requests_are_never_strong_matches(self):
        for query in UNRELATED:
            with self.subTest(query=query):
                self.assertNotEqual(search(query)["status"], "matched")

    def test_unseen_phrasings_reach_the_owning_recipe(self):
        first, missed = 0, []
        for framework, query, number in RECIPE_PHRASINGS:
            found = [row["id"] for row in search_recipes(query, framework=framework)["results"]]
            first += bool(found) and found[0].endswith(f"-recipe-{number}")
            if not any(identity.endswith(f"-recipe-{number}") for identity in found):
                missed.append((framework, query, found))
        self.assertGreaterEqual(first, 43, missed)
        self.assertLessEqual(len(missed), 3, missed)

    def test_unrelated_requests_do_not_strongly_match_a_recipe(self):
        for framework in sorted({row[0] for row in RECIPE_PHRASINGS}):
            for query in UNRELATED:
                with self.subTest(framework=framework, query=query):
                    self.assertNotEqual(search_recipes(query, framework=framework)["status"], "matched")

    def test_inflections_share_a_form_without_merging_distinct_words(self):
        for group in ("retry retries retried retrying", "cache caches cached", "stop stopped stopping",
                      "write writes written", "alias aliases aliasing", "status statuses", "send sent", "cookie cookies", "add adds added adding",
                      "cancel cancels cancelled cancelling", "control controlled", "call called calling", "install installed"):
            with self.subTest(group=group):
                self.assertEqual(len({stem(word) for word in group.split()}), 1)
        for pair in ("string str", "date data", "class clash", "need ned", "process proceed"):
            with self.subTest(pair=pair):
                self.assertEqual(len({stem(word) for word in pair.split()}), 2)

    def test_contractions_do_not_dilute_a_query(self):
        for text in ("session doesn't persist", "session doesn’t persist", "the user's session can't persist"):
            with self.subTest(text=text):
                self.assertEqual([word for word in words(text) if word != "user"], ["session", "persist"])

    def test_covered_candidate_is_not_hidden_by_one_rare_word(self):
        result = search("provider queue missed")
        qualities = [row["match_quality"] for row in result["results"]]
        self.assertEqual((result["status"], qualities[0]), ("matched", "matched"))
        self.assertIn("weak_match", qualities)
        self.assertEqual([row["pattern_id"] for row in investigation_plan(result)["hypotheses"]], [result["results"][0]["id"]])

    def test_plan_reminds_to_ask_before_changing_the_flow(self):
        for query in ("webhook retry duplicate", "zzz unknown symptom"):
            with self.subTest(query=query):
                self.assertIn("ask the user before editing", investigation_plan(search(query))["completion"])

    def test_common_framework_spellings_resolve(self):
        for name, slug in {"Express.js": "express", "Nuxt 3": "nuxt", "vue3": "vue", "SpringBoot": "spring", "ASP.NET": "aspnet-core",
                           "EF Core": "aspnet-core", "fast-api": "fastapi", "Next.js 15": "nextjs", "Rails 8": "rails"}.items():
            with self.subTest(name=name):
                self.assertEqual(framework_context(name)["framework"], slug)
        with self.assertRaises(ValueError):
            framework_context("8")

    def test_legacy_console_encoding_does_not_crash(self):
        script = Path(__file__).resolve().parents[1] / "skills/bug-solver-pro/scripts/search.py"
        for encoding in ("cp1252", "ascii"):
            result = subprocess.run([sys.executable, "-B", str(script), "重复 webhook retry"], capture_output=True,
                                    env={**os.environ, "PYTHONIOENCODING": encoding, "PYTHONUTF8": "0"})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"duplicate-delivery", result.stdout)

    def test_reported_terms_keep_the_words_of_the_query(self):
        result = search("deadlocks quuxes")
        self.assertIn("deadlocks", result["results"][0]["matched_terms"])
        self.assertEqual(result["unmatched_terms"], ["quuxes"])


if __name__ == "__main__":
    unittest.main()
