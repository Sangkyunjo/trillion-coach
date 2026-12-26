"""Integration checks against temporary Git repositories, with no model or network."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/trillion코치/scripts"
spec = importlib.util.spec_from_file_location("coach", SCRIPTS / "coach.py")
coach = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coach)


class CoachTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        self.git("init", "-q")
        self.source = self.root / "decision.py"
        self.source.write_text("def pick(n):\n    return n > 0\n")
        (self.root / "test_decision.py").write_text(
            "import unittest\nfrom decision import pick\n"
            "class T(unittest.TestCase):\n"
            "    def test_zero(self):\n"
            "        self.assertFalse(pick(0))\n"
            "    @unittest.skip('skip')\n"
            "    def test_skip(self): pass\n"
        )
        self.git("add", "decision.py", "test_decision.py")
        self.git("commit", "-qm", "Initial check")
        self.start = self.git("rev-parse", "HEAD")
        self.lesson = self.root / "lesson.json"

    def git(self, *args):
        return coach.git(self.root, "-c", "user.email=test@example.org", "-c", "user.name=Test",
                         "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false", *args)

    def trace(self, method="test_zero"):
        return subprocess.run([sys.executable, "-IB", str(SCRIPTS / "trace_test.py"),
                               "test_decision.T." + method, "decision.py", "test_decision.py",
                               "--out", "observed.json"], cwd=self.root, capture_output=True)

    def prepare(self, flow=None, read_url="https://docs.python.org/"):
        item = dict(title="pick", unit="test", detail="positive", source="decision.py:2",
                    input="n", output="flag")
        level = dict(name="boundary", lesson="read the condition", source="decision.py:2",
                     check=["A?", "yes", "no", "maybe"], retry=["B?", "no", "yes", "maybe"],
                     read=["Read", read_url])
        data = dict(title="Test", summary="scope", context="demo", map=[item, item],
                    history=[dict(rev=self.start, title="Initial", kind="change", why="initial test",
                                  source="decision.py:2")],
                    flows=[flow or dict(name="flow", setup="static", steps=[item, item])],
                    tracks=[dict(name="topic", explain="why", levels=[level, level])])
        self.lesson.write_text(json.dumps(data))
        return coach.prepare(self.root, self.lesson)

    def test_local_and_committed_code_stay_distinct(self):
        self.source.write_text("def pick(n):\n    return n >= 0\n")
        content = self.prepare()
        self.assertEqual(content["history"][0]["code"]["lines"], ["    return n > 0"])
        self.assertTrue(content["map"][0]["code"]["changed"])
        self.assertEqual(content["map"][0]["code"]["lines"], ["    return n >= 0"])
        self.assertNotIn("test", content["flows"][0])

    def test_no_remote_link_to_local_only_revision(self):
        self.git("remote", "add", "origin", "git@github.com:example/demo.git")
        self.git("update-ref", "refs/remotes/origin/main", self.start)
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        self.git("commit", "--allow-empty", "-qm", "Local work")
        self.assertEqual(self.prepare()["map"][0]["code"]["rev"], self.start)
        self.source.write_text("def pick(n):\n    return n != 0\n")
        self.git("commit", "-qam", "Another local commit")
        self.assertEqual(self.prepare()["map"][0]["code"]["rev"], "")
        self.assertEqual(coach.github(self.root), "https://github.com/example/demo")

    def test_history_and_related_files(self):
        data = coach.inspect(self.root, ["decision.py"], 5, None)
        self.assertEqual(data["paired_files"], [("test_decision.py", 1)])
        self.assertEqual(data["commits"][0]["rev"], self.start[:12])
        self.assertEqual(coach.inspect(self.root, [], 2, self.start)["commits"], [])

    def test_real_trace_checks_order_and_content(self):
        run = self.trace()
        self.assertEqual(run.returncode, 0, run.stderr)
        flow = dict(name="test", setup="isolated", trace="observed.json",
                    steps=[dict(input="0", output="False", title="call", detail="test", source=src)
                           for src in ("test_decision.py:5", "decision.py:2")])
        observed = self.prepare(flow)["flows"][0]
        self.assertLess(observed["steps"][0]["event"], observed["steps"][1]["event"])
        flow["steps"].reverse()
        with self.assertRaisesRegex(ValueError, "순서"):
            self.prepare(flow)
        self.source.write_text("def pick(n):\n    return n >= 0\n")
        with self.assertRaisesRegex(ValueError, "바뀌"):
            self.prepare(flow)

    def test_skip_or_failure_cannot_produce_observed_trace(self):
        self.assertNotEqual(self.trace("test_skip").returncode, 0)
        self.source.write_text("def pick(n):\n    return True\n")
        self.assertNotEqual(self.trace().returncode, 0)
        self.assertFalse((self.root / "observed.json").exists())

    def test_atlas_evidence_and_relationships(self):
        self.assertNotIn("function layerMap()", coach.render(self.prepare()))
        data = json.loads(self.lesson.read_text())
        data["system"] = data["map"]
        ids = ["ingest", "compute", "db", "service", "ui"]
        data["atlas"] = a = dict(
            caption="choose", before="prepare", after="read", screenNote="routes", columns=ids,
            components=[dict(id=i, name=i, group="app", location="local", purpose="demo",
                             input="n", output="flag", note="test",
                             proofs=[dict(title="source", source="decision.py:2")]) for i in ids],
            layers=[dict(title=i, items=[[i, i, "test"]]) for i in ids],
            links=[["db", "service", "data"]], shortcuts=[["db", "where?"]],
            routes=[dict(name="test", icon="run", point="check", detail="detail", flow=0,
                         related=ids, cells=[[i, "test"] for i in ids])],
            screens=[dict(title="home", path="/", owner="service", dest="/", note="start",
                          source="decision.py:1")])

        def build():
            self.lesson.write_text(json.dumps(data))
            return coach.prepare(self.root, self.lesson)

        built = build()
        self.assertIn("function layerMap()", coach.render(built))
        self.assertEqual(built["atlas"]["components"][1]["proofs"][0]["code"]["line"], 2)
        self.assertEqual(built["atlas"]["screens"][0]["code"]["line"], 1)
        for row, key, invalid, message in (
            (a["links"][0], 0, "unknown", "연결"),
            (a["screens"][0], "owner", "absent", "담당 서비스"),
            (a["routes"][0], "flow", 2, "실행 추적"),
            (a["layers"][0]["items"][0], 0, "db", "중복"),
        ):
            with self.subTest(message=message):
                prior = row[key]
                row[key] = invalid
                with self.assertRaisesRegex(ValueError, message):
                    build()
                row[key] = prior
        del a["layers"]
        self.assertNotIn("layers", build()["atlas"])

    def test_reject_untrusted_paths_and_script_injection(self):
        (self.root / "alias.py").symlink_to(self.source)
        for src in ["../decision.py:1", ".env:1", "decision.py:0", "decision.py:2-40", "alias.py:1"]:
            with self.subTest(source=src), self.assertRaises(ValueError):
                coach.excerpt(self.root, src)
        self.source.write_text("def pick(n):\n    return '</script><script>alert(1)</script>'\n")
        page = coach.render(self.prepare())
        self.assertNotIn("<script>alert(1)", page)
        self.assertIn("application/json", page)
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            self.prepare(read_url="javascript:alert(1)")


if __name__ == "__main__":
    unittest.main()
