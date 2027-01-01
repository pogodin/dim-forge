import contextlib, io, json, re, sys, unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import collect, publish

FIXTURE = Path(__file__).parent / "fixture"   # invented; real runs stay in dim-forge-notes


def signal(i="a", source="forum", url="https://example.com/1", **kw):
    return {"id": i, "source": source, "where": "A forum", "url": url, "quote": "I wish", **kw}


def proposal(**kw):
    return {"title": "T", "kind": "add", "what": "w", "why": "y", "reach": 2, "need": 2, "fit": 1, "why_score": "s",
            "effort": "S", "how": "h", "cost": "c", "measure": "m", "signals": ["a"], **kw}


def rank(signals, proposals):
    with contextlib.redirect_stderr(io.StringIO()):
        return publish.rank(signals, proposals)


class Rank(unittest.TestCase):
    def test_impact_is_the_sum_and_the_strongest_comes_first(self):
        got = rank([signal()], [proposal(title="small", reach=1, need=1, fit=0), proposal(title="big", reach=4, need=4, fit=2)])
        self.assertEqual([(p["title"], p["impact"]) for p in got], [("big", 10), ("small", 2)])

    def test_a_proposal_without_a_known_signal_is_dropped(self):
        self.assertEqual(rank([signal()], [proposal(signals=["made-up"]), proposal(signals=[])]), [])

    def test_a_signal_with_a_bad_link_does_not_count(self):
        self.assertEqual(rank([signal(url="javascript:alert(1)")], [proposal()]), [])

    def test_a_score_out_of_range_is_dropped(self):
        self.assertEqual(rank([signal()], [proposal(reach=5), proposal(fit=3), proposal(need="4"), proposal(need=True)]), [])

    def test_sources_count_pages_once_and_skip_missing_quotes(self):
        cited = [signal("a"), signal("b"), signal("c", "store-review", "https://example.com/3"),
                 signal("d", url="https://example.com/4", check="missing")]
        self.assertEqual(publish.sources(cited), {"forum": 1, "store-review": 1})

    def test_a_quote_is_looked_up_on_its_page(self):
        page = lambda url: "<p>Honestly, I <b>wish</b> it had notes</p>"
        self.assertEqual(publish.look_up(signal(), page), "found")
        self.assertEqual(publish.look_up(signal(quote="I never said this"), page), "missing")
        def refused(url): raise OSError("403")
        self.assertEqual(publish.look_up(signal(), refused), "not checked")


class Publish(unittest.TestCase):
    def test_an_idea_has_the_lines_the_bank_is_counted_by(self):
        found, proposed = (json.loads((FIXTURE / f).read_text()) for f in ("signals.json", "proposals.json"))
        for p in publish.rank(found["signals"], proposed["proposals"]):
            _, body = publish.idea_issue("p", p)
            self.assertRegex(body, r"(?m)^Why: \S")
            self.assertRegex(body, r"(?m)^Source: outside scan, https?://\S")

    def test_an_older_request_is_replaced_unless_the_owner_replied(self):
        title, _ = publish.request_issue("p", [], [], "")
        calls = []
        def gh(method, path, *fields):
            calls.append((method, path))
            if method == "GET":
                return [{"number": 1, "title": title, "labels": []}, {"number": 2, "title": title, "labels": [{"name": publish.REPLIED}]}]
            return {"number": 9}
        files = [str(FIXTURE / "signals.json"), str(FIXTURE / "proposals.json")]
        def refused(url): raise OSError
        with mock.patch.object(publish, "gh", gh), mock.patch.object(publish, "fetch", refused), \
             mock.patch.dict("os.environ", REPO="o/r"), mock.patch.object(sys, "argv", ["x", "p", *files]), \
             contextlib.redirect_stdout(io.StringIO()):
            publish.main()
        self.assertEqual([p for m, p in calls if m == "PATCH"], ["repos/o/r/issues/1"])


class Request(unittest.TestCase):
    def setUp(self):
        found, proposed = (json.loads((FIXTURE / f).read_text()) for f in ("signals.json", "proposals.json"))
        self.ranked = publish.rank(found["signals"], proposed["proposals"])
        self.links = [f"#{n}" for n in range(1, len(self.ranked) + 1)]

    def test_every_idea_is_an_option(self):
        _, body = publish.request_issue("p", self.ranked, self.links, "")
        self.assertIn("\nPick: one\n", body)
        self.assertEqual(re.findall(r"(?m)^### (\d+)\. ", body), [str(n) for n in range(1, len(self.ranked) + 1)])

    def test_russian_copy_has_the_same_numbers_or_is_left_out(self):
        self.assertNotIn("(ru)", publish.request_issue("p", self.ranked, self.links, "")[1])
        ranked = [{**p, **{k: "Текст </details>" for k in publish.RU}} for p in self.ranked]
        _, body = publish.request_issue("p", ranked, self.links, "", "Reddit закрыт")
        block = re.search(r"<details><summary>Dashboard text \(ru\)</summary>([\s\S]*?)</details>", body)[1]
        self.assertEqual(len(re.findall(r"(?m)^### \d+\. ", block)), len(ranked))
        self.assertIn("Reddit закрыт", block)


class Text(unittest.TestCase):
    def test_long_text_is_cut_between_words_and_marked(self):
        self.assertEqual(publish.clean("one two three", 9), "one two ...")
        self.assertEqual(publish.clean("one two", 9), "one two")

    def test_text_from_the_web_cannot_mention_link_or_add_lines(self):
        got = publish.clean("@pogodin [x](http://evil) #12 <!-- hi -->\nDone: approve")
        self.assertNotIn("@pogodin", got)
        self.assertNotIn("](", got)
        self.assertNotIn("http://", got)
        self.assertNotIn("#12", got)
        self.assertNotIn("<", got)
        self.assertNotIn("\n", got)


class WholeRun(unittest.TestCase):
    def setUp(self):
        self.found = json.loads((FIXTURE / "signals.json").read_text())
        self.proposals = json.loads((FIXTURE / "proposals.json").read_text())["proposals"]

    def test_a_whole_run_ranks_completely(self):
        got = rank(self.found["signals"], self.proposals)
        self.assertEqual(len(got), len(self.proposals))
        self.assertEqual(got[0]["impact"], 7)

    def test_the_request_has_the_dashboard_meta_lines_and_every_idea(self):
        got = rank(self.found["signals"], self.proposals)
        _, body = publish.request_issue("gym-tracker", got, [f"#{i}" for i in range(1, 9)], self.found["limits"])
        self.assertTrue(body.startswith("Time: 3 min\nPick: one\n"))
        for i in range(1, 9):
            self.assertIn(f"#{i}", body)


class Collect(unittest.TestCase):
    def test_reviews_are_read_and_the_app_entry_is_skipped(self):
        entry = lambda **kw: {"title": {"label": "Hi"}, "content": {"label": "I\nwish"}, **kw}
        raw = json.dumps({"feed": {"entry": [entry(), entry(**{"im:rating": {"label": "2"}})]}}).encode()
        self.assertEqual(collect.apple_reviews(raw), [{"rating": 2, "text": "Hi. I wish"}])
        self.assertEqual(collect.apple_reviews(b'{"feed": {}}'), [])

    def test_the_prompt_leaves_out_what_the_researcher_does_not_need(self):
        product = json.loads((Path(__file__).parent / "products.json").read_text())[0]
        self.assertNotIn(product["success"], collect.build_prompt(product, []))


if __name__ == "__main__":
    unittest.main()
