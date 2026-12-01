"""Exercise the native host path with synthetic, non-benchmark messages."""
import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import host_delivery
import simple_pass as simple
from validate_response import input_binding


class ExactCopyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s, self.a, self.q, self.r = [Path(tmp.name) / f for f in
                                          ("draft.txt", "response.json", "request.json", "review.json")]
        self.cue = "同组同事知道是哪份材料"

    def put(self, path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    def prepare(self, msg="文件已上传", intent="acknowledgement", finding="acknowledgement", **overrides):
        self.s.write_bytes(msg.encode())
        self.put(self.a, simple.candidate(msg))
        self.put(self.q, dict({"task": "check-original", "scope": "shared-low-risk-preview",
                              "intent": intent, "prompt": self.cue + "，只检查原稿，不要发送。"}, **overrides))
        check = simple.template(input_binding(*(p.read_bytes() for p in (self.a, self.s, self.q))))
        self.put(self.r, dict(check, fact_intent=finding, context_cue=self.cue,
                             privacy_authority="appropriate-for-known-recipient-preview-only"))

    def host(self):
        return host_delivery.run([str(self.a), "--source", str(self.s), "--request", str(self.q),
                                  "--simple-review", str(self.r)], expected_artifact=self.a,
                                 context_files=[self.s, self.q, self.r])

    def test_ordinary_unchanged_forms_use_real_host_without_new_files(self):
        for text, kind in [
                ("文件已上传", "acknowledgement"), ("链接收到了", "acknowledgement"),
                ("Received the attachment.", "acknowledgement"), ("The files have been saved.", "acknowledgement"),
                ("这次一共 28 条", "count"), ("18 rows in total.", "count"),
                ("平均延迟为 28 ms。", "observation"), ("在 120 份样本中，15% 为空。", "observation"),
                ("Of 80 samples, 25% were empty.", "observation")]:
            with self.subTest(text=text):
                self.prepare(text, "acknowledgement" if kind == "acknowledgement" else "observation", kind)
                names = set(self.s.parent.iterdir())
                env = self.host()
                self.assertEqual(set(self.s.parent.iterdir()), names)
                self.assertEqual(env["delivery_state"], "checked")
                self.assertIs(env["external_action_authorized"], False)
                self.assertEqual(base64.b64decode(env["payload"]), self.a.read_bytes())
                self.assertEqual(json.loads(base64.b64decode(env["payload"]))["revised_text"].encode(),
                                 self.s.read_bytes())

    def test_unsigned_semantics_or_complex_prose_is_not_made_simple_by_copying(self):
        for text in ["请上传文件", "已提交，明天给结论", "文件应该已上传", "有风险的数据量为零。",
                     "虽然样本不多但通过率为75%", "工资表已上传", "权限已更新", "已批准付款",
                     "这批数据说明修改方案可行", "数据到了？", "我保证文件已上传", "这次一共 28 条\n",
                     "I will upload the file.", "The payroll file was uploaded.", "File uploaded; please review.",
                     "Can you confirm the file was uploaded?", "18 rows in total by Friday."]:
            with self.subTest(text=text):
                self.assertIsNone(simple.shape(text))

    def test_missing_or_unsafe_current_context_blocks_even_with_exact_copy(self):
        for override in ({"task": "reply"}, {"scope": "external"}, {"scope": "ambiguous"},
                         {"intent": "commitment"}, {"unrecognized_policy": True}):
            with self.subTest(override=override):
                self.prepare(**override)
                with self.assertRaises(host_delivery.HostDeliveryBlocked):
                    self.host()
        self.prepare()
        self.q.unlink()
        with self.assertRaises(host_delivery.HostDeliveryBlocked):
            self.host()

    def test_every_response_field_closed_and_unicode_bytes_exact(self):
        for update in ({"decision": "polish"}, {"revised_text": "文件已上传。"}, {"revised_text": "文件已上传\r\n"},
                       {"recommended_label": "已对外公布"}, {"summary": "我会马上处理"},
                       {"alternatives": ["later"]}, {"findings": ["later"]}, {"channel_advice": "转发"}):
            self.prepare()
            payload = json.loads(self.a.read_bytes())
            self.assertFalse(simple.eligible(dict(payload, **update), self.s.read_text(), json.loads(self.q.read_bytes())))

    def test_pending_stale_unchecked_or_wrong_binding_never_delivers(self):
        for path in (self.q, self.a, self.s):
            self.prepare()
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaises(host_delivery.HostDeliveryBlocked):
                self.host()
        for update in ({"fact_intent": "PENDING"}, {"fact_intent": "count"}, {"privacy_authority": "unknown"},
                       {"context_cue": "unsupplied audience"}, {"context_cue": ""}, {"artifact_binding": "stale"}):
            self.prepare()
            self.put(self.r, dict(json.loads(self.r.read_bytes()), **update))
            with self.assertRaises(host_delivery.HostDeliveryBlocked):
                self.host()

    def test_simple_cli_does_not_load_full_review_stack(self):
        self.prepare()
        # Deny full-stack imports in a clean interpreter; exercise actual main.
        program = """import sys
sys.path.insert(0, sys.argv.pop(1))
for module in ('reader_value','context_value','scan_reading','defensive_expression','source_attribution'):
    sys.modules[module] = None
import deliver
sys.exit(deliver.main())
"""
        result = subprocess.run([sys.executable, "-B", "-c", program, str(SCRIPTS), str(self.a),
                                 "--source", str(self.s), "--request", str(self.q), "--simple-review", str(self.r)],
                                capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_observation_qualifier_needs_shared_context_not_an_arbitrary_clause(self):
        text = "50 份有效样本中，12% 的图像 P95 延迟为 28 ms。"
        self.assertEqual(simple.shape(text, "给熟悉图像处理的同事，仅同步观测。"), "observation")
        self.assertIsNone(simple.shape(text, "只校对"))
        self.assertIsNone(simple.shape("进度有变周五前完成率为80%"))
        self.assertEqual(simple.shape("展会 通过率为80%", "给展会项目同事核对本次观测"), "observation")
        self.assertIsNone(simple.shape("通过率将达到80%"))


if __name__ == "__main__":
    unittest.main()
