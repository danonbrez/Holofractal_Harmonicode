import unittest
from tools.hhs_integration_trace import scan, connect, project


class TraceTest(unittest.TestCase):
    def test_roots(self):
        symbols, calls, triggers = {}, [], []
        for path, lang, code in [
            ("app.c", "c", b"int main(void){run();} void run(void){step();} void step(void){}"),
            ("x.py", "python", b"def a(): b()\ndef b(): a()\ndef isolated(): isolated()\n"),
            ("tests/test_x.py", "python", b"if __name__ == '__main__': a()"),
            ("ui.html", "javascript", b"<script>function start(){setInterval(stepper,1)}</script>"),
            ("t.cpp", "cpp", b"void dup(){}"),
            ("u.cpp", "cpp", b"void dup(){} void ambiguous(){dup();}"),
            ("run.sh", "bash", b"one() { two; }\ntwo() { true; }"),
            ("t.ts", "typescript", b"const plus = (x:number) => x+1;"),
            ("t.tsx", "tsx", b"function App(){return <div/>}")]:
            self.assertEqual(scan(path, code, lang, symbols, calls, triggers), "parsed")
        connect(symbols, calls, triggers)
        rows = {v["name"]: v for v in symbols.values()}
        self.assertTrue(rows["step"]["root"])
        self.assertEqual(rows["a"]["review"], "no_root_path")
        self.assertEqual(rows["isolated"]["review"], "no_unique_caller")
        self.assertEqual(rows["dup"]["incoming_candidates"], 0)
        self.assertTrue(any(t[1] == "registration_site" for t in triggers))
        self.assertIn("plus", rows)

    def test_version_binding(self):
        files = {"a": {"blob": "1"}, "b": {"blob": "2"}}
        graph = {"files": [dict(path=k, git_blob="1", hash216=k) for k in files],
                 "dependency_edges": [{"from": "a", "to": "b"}]}
        self.assertEqual(list(project(files, graph)), [])
        files["b"]["blob"] = "1"
        self.assertEqual(list(project(files, graph)), graph["dependency_edges"])
