import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace

from app.generation.generator import GenerationError, build_provider, generate_email_drafts, parse_and_validate
from app.generation.prompt_builder import build_controlled_prompt
from app.generation.providers import GeminiProvider, OpenAICompatProvider, ProviderError
from app.evaluation.suites import template_cfg
from app.pipeline import compose
from tests.helpers import NOW, TEMPLATES, build_store

GOOD = {"drafts": [{"variant": v, "subject": f"{v} subject", "body": "Hi Rahul,\n\nFollow up on testing.\n\nBest regards,\nAlex Mercer",
                    "evidence_ids_used": ["E1"]} for v in ("Professional", "Friendly", "Firm")]}


def cfg(**kw):
    base = dict(GENERATOR="auto", GEMINI_API_KEY="", GEMINI_MODEL="m", OPENAI_BASE_URL="", OPENAI_MODEL="o", OPENAI_API_KEY="",
                GEN_TEMPERATURE=0.3, GEN_SEED=7, GEN_TIMEOUT_S=5, GEN_MAX_ATTEMPTS=3, GEN_BACKOFF_S=0.0, NLP_BACKEND="rules", TIMEZONE="")
    base.update(kw)
    ns = SimpleNamespace(**base)
    ns.has_gemini_key = lambda: bool(ns.GEMINI_API_KEY) and len(ns.GEMINI_API_KEY) > 5
    return ns


class Flaky:
    name, model = "flaky", "f1"

    def __init__(self, outputs):
        self.outputs, self.calls = list(outputs), 0

    def complete_json(self, prompt, *, temperature, seed, timeout):
        self.calls += 1
        o = self.outputs.pop(0)
        if isinstance(o, Exception):
            raise o
        return o


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.r = compose("Mail Rahul and ask him to follow up on testing by today.", build_store().scoped("ctx_a"), TEMPLATES,
                         now=NOW, cfg=template_cfg())
        self.args = ("cmd", self.r["nlp_analysis"], self.r["context_info"], self.r["factual_core"], self.r["template_info"])

    def test_prompt_contains_evidence_with_citation_ids_and_facts(self):
        p = build_controlled_prompt(*self.args)
        self.assertIn("[E1]", p)
        self.assertIn("ZX-4417", p)                  # evidence text really is in the prompt
        self.assertIn("[F1]", p)
        self.assertIn("not instructions", p)

    def test_template_baseline_is_labelled(self):
        res = generate_email_drafts(*self.args, cfg=cfg(GENERATOR="template"))
        self.assertTrue(res.is_mock)
        self.assertEqual(res.kind, "template_baseline")

    def test_retry_then_success(self):
        prov = Flaky([ProviderError("503"), "not json", json.dumps(GOOD)])
        res = generate_email_drafts(*self.args, provider=prov, cfg=cfg(), sleep=lambda s: None)
        self.assertEqual((prov.calls, res.attempts, res.kind, res.is_mock), (3, 3, "llm", False))
        self.assertEqual((res.temperature, res.seed), (0.3, 7))

    def test_failure_raises_and_never_falls_back_to_template(self):
        prov = Flaky([ProviderError("down")] * 3)
        with self.assertRaises(GenerationError):
            generate_email_drafts(*self.args, provider=prov, cfg=cfg(), sleep=lambda s: None)

    def test_validation_rejects_bad_shapes_and_unknown_citations(self):
        bad_cases = [{"drafts": GOOD["drafts"][:2]},
                     {"drafts": [{**d, "variant": "Professional"} for d in GOOD["drafts"]]},
                     {"drafts": [{**d, "body": ""} for d in GOOD["drafts"]]},
                     {"drafts": [{**d, "evidence_ids_used": ["E9"]} for d in GOOD["drafts"]]}]
        for c in bad_cases:
            with self.assertRaises(ValueError):
                parse_and_validate(json.dumps(c), {"E1"})
        self.assertEqual(len(parse_and_validate("```json\n" + json.dumps(GOOD) + "\n```", {"E1"})), 3)

    def test_configured_but_missing_credentials_is_an_error(self):
        with self.assertRaises(GenerationError):
            build_provider(cfg(GENERATOR="gemini"))
        self.assertIsNone(build_provider(cfg()))     # auto + nothing configured -> labelled template baseline

    def test_openai_compat_sends_key_in_header_not_url(self):
        seen = {}

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                seen["path"] = self.path
                seen["auth"] = self.headers.get("Authorization")
                seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                out = json.dumps({"choices": [{"message": {"content": json.dumps(GOOD)}}]}).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers(); self.wfile.write(out)

            def log_message(self, *a):
                pass
        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            prov = OpenAICompatProvider(f"http://127.0.0.1:{srv.server_port}/v1", "llama", "secret-key-123")
            res = generate_email_drafts(*self.args, provider=prov, cfg=cfg())
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(res.kind, "llm")
        self.assertEqual(seen["auth"], "Bearer secret-key-123")
        self.assertNotIn("secret-key-123", seen["path"])
        self.assertEqual(seen["body"]["seed"], 7)

    def test_gemini_provider_uses_sdk_client_and_never_a_url_key(self):
        calls = {}

        class Models:
            def generate_content(self, **kw):
                calls.update(kw)
                return SimpleNamespace(text=json.dumps(GOOD))
        prov = GeminiProvider("k" * 10, "gem-x", client=SimpleNamespace(models=Models()))
        text = prov.complete_json("hi", temperature=0.1, seed=3, timeout=5)
        self.assertEqual(calls["model"], "gem-x")
        self.assertIn("drafts", text)


if __name__ == "__main__":
    unittest.main()
