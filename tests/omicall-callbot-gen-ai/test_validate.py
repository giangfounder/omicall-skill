# -*- coding: utf-8 -*-
"""validate_smartagent.py và tts_lint.py trên fixture ghép từ api-reference.md (đã làm sạch).

Fixture chỉ chứng minh validator nhất quán nội bộ với tài liệu, KHÔNG chứng minh payload hợp lệ với nền tảng.
"""
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cg_common import FIX, SCRIPTS, run  # noqa: E402

BAD = {
    "bad_thieu_iscustomcomp": "C3",
    "bad_system_khong_cuoi": "C2",
    "bad_canh_ve_begin": "X1",
    "bad_datas_data_dao": "X4",
    "bad_ids_rong": "X3",
    "bad_thieu_collapseobj": "C7",
    "bad_anh_hoac_chi": "X9",
    "bad_chu_so_cau_chao": "X9",
    "bad_placeholder": "X8",
    "bad_end_thieu_description": "C10",
    "bad_intent_khac_noi_end": "X6",
    "bad_bot_can_not_answer_lech": "X2",
}


class TestValidate(unittest.TestCase):
    def test_good_pass(self):
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "good.json"))
        self.assertEqual(code, 0, out + err)
        self.assertTrue(out.strip().endswith("RESULT PASS"))
        for line in out.strip().splitlines():
            self.assertRegex(line, r"^(PASS|FAIL|WARN) [CX]\d+ |^RESULT (PASS|FAIL)$")

    def test_good_post_with_sent(self):
        g = os.path.join(FIX, "good.json")
        code, out, err = run("validate_smartagent.py", g, "--mode", "post", "--sent", g)
        self.assertEqual(code, 0, out + err)
        self.assertIn("WARN C11", out)
        self.assertIn("PASS X10", out)

    def test_twelve_bad_files(self):
        files = sorted(f[:-5] for f in os.listdir(FIX) if f.startswith("bad_") and f.endswith(".json"))
        self.assertEqual(sorted(BAD), files)
        for name, code_expected in BAD.items():
            with self.subTest(name=name):
                code, out, err = run("validate_smartagent.py", os.path.join(FIX, name + ".json"))
                self.assertEqual(code, 1, out + err)
                self.assertRegex(out, r"(?m)^FAIL %s " % code_expected)
                self.assertTrue(out.strip().endswith("RESULT FAIL"))
                self.assertNotIn("Traceback", err)

    def test_four_intents_only_warn(self):
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "warn_4_intent.json"))
        self.assertEqual(code, 0, out + err)
        self.assertRegex(out, r"(?m)^WARN C1 ")
        self.assertNotRegex(out, r"(?m)^FAIL ")

    def _variant(self, mutate):
        with open(os.path.join(FIX, "good.json"), encoding="utf-8") as f:
            g = json.load(f)
        mutate(g)
        d = tempfile.mkdtemp(prefix="cg_val_")
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "v.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(g, f, ensure_ascii=False)
        return p

    def test_x17_code_not_matching_name_warns(self):
        def m(g):
            g["nodes"][0]["ai_agent_config"]["collect_variables"][0]["variable_name"] = "Tên khách"
            g["nodes"][0]["ai_agent_config"]["collect_variables"][0]["variable_code"] = "var_ten"
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertEqual(code, 0, out + err)
        self.assertIn("WARN X17", out)
        self.assertIn("var_ten_khach", out)

    def test_x17_matching_code_passes(self):
        def m(g):
            for v in g["nodes"][0]["ai_agent_config"]["collect_variables"]:
                v["variable_name"] = {"var_ten": "Ten", "var_nhu_cau": "Nhu cầu"}[v["variable_code"]]
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertIn("PASS X17", out)

    def test_x18_instruction_in_silence_text_warns(self):
        def m(g):
            g["nodes"][0]["ai_agent_config"]["ai_analyze"]["customer_not_response"]["repeat_contents"] = [
                "Khách chưa trả lời. Hỏi lại nhẹ nhàng xem khách còn nghe máy không."]
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertEqual(code, 0, out + err)
        self.assertIn("WARN X18", out)

    def test_x18_spoken_sentence_passes(self):
        def m(g):
            g["nodes"][0]["ai_agent_config"]["ai_analyze"]["customer_not_response"]["repeat_contents"] = [
                "Dạ anh chị còn nghe máy không ạ?"]
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertIn("PASS X18", out)

    def test_x19_empty_repeat_warns(self):
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "good.json"))
        self.assertEqual(code, 0, out + err)
        self.assertRegex(out, r"(?m)^WARN X19 ")

    def test_x19_repeat_present_passes(self):
        def m(g):
            g["nodes"][0]["ai_agent_config"]["ai_analyze"]["customer_not_response"]["repeat_contents"] = [
                "Dạ anh chị còn nghe máy không ạ?"]
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertIn("PASS X19", out)

    def test_allow_no_transfer_downgrades_x2(self):
        p = os.path.join(FIX, "bad_bot_can_not_answer_lech.json")
        code, out, err = run("validate_smartagent.py", p, "--allow-no-transfer", "ngoài giờ không có nhân viên")
        self.assertRegex(out, r"(?m)^WARN X2 \(được duyệt không chuyển máy")
        self.assertNotRegex(out, r"(?m)^FAIL X2 ")

    def test_end_call_out_edge_fails_c6(self):
        def m(g):
            g["connections"].append({"source": "end_1", "sourceHandle": "2", "target": "clf_tu_choi", "targetHandle": "1",
                                     "id": "reactflow__edge-end_12-clf_tu_choi1", "type": "custom"})
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r"(?m)^FAIL C6 END_CALL end_1")

    def test_action_variables_missing_fails_c8(self):
        def m(g):
            g["nodes"][1]["variables"] = []
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r"(?m)^FAIL C8 ")

    def test_good_has_no_x13(self):
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "good.json"))
        self.assertEqual(code, 0, out + err)
        self.assertNotRegex(out, r"(?m)^WARN X13 ")
        self.assertRegex(out, r"(?m)^PASS X13 ")

    def test_collect_intent_to_webhook_warns_x13(self):
        def m(g):
            n = next(x for x in g["nodes"] if x["id"] == "clf_co_nhu_cau")
            n["actions"].append({"id": "wh_1", "type": "SEND_WEBHOOK", "data": {"method": "POST", "url": "https://api.example.invalid/x"}})
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertRegex(out, r"(?m)^WARN X13 .*Khách có nhu cầu.*SEND_WEBHOOK")
        self.assertNotRegex(out, r"(?m)^FAIL X13 ")

    def test_collect_intent_to_end_warns_x13(self):
        def m(g):
            conds = g["nodes"][0]["ai_agent_config"]["ai_analyze"]["conditions"]
            next(c for c in conds if c["id"] == "i_co_nhu_cau")["next_node"] = "end_1"
            next(c for c in g["connections"] if c["sourceHandle"] == "i_co_nhu_cau")["target"] = "end_1"
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertRegex(out, r"(?m)^WARN X13 .*Khách có nhu cầu.*END_CALL")
        self.assertRegex(out, r"(?m)^FAIL X6 ")  # tên không phải Hoàn tất nên X6 cũng FAIL

    def _var_in_two_intents(self, remember):
        def m(g):
            cfg = g["nodes"][0]["ai_agent_config"]
            ban = next(c for c in cfg["ai_analyze"]["conditions"] if c["id"] == "i_ban")
            ban["action_steps"] = [{"action": "collect_variables", "prompt": None, "variables_code": ["var_ten"]}]
            next(v for v in cfg["collect_variables"] if v["variable_code"] == "var_ten")["remember"] = remember
        return self._variant(m)

    def test_good_passes_x16(self):
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "good.json"))
        self.assertRegex(out, r"(?m)^PASS X16 ")

    def test_var_in_two_intents_without_remember_warns_x16(self):
        code, out, err = run("validate_smartagent.py", self._var_in_two_intents(False))
        self.assertRegex(out, r"(?m)^WARN X16 .*thu ở 2 ý định.*Ghi nhớ thông tin")
        self.assertEqual(len(re.findall(r"(?m)^WARN X16 ", out)), 1, out)  # chỉ var_ten, không phải var_nhu_cau

    def test_var_in_two_intents_with_remember_passes_x16(self):
        code, out, err = run("validate_smartagent.py", self._var_in_two_intents(True))
        self.assertRegex(out, r"(?m)^PASS X16 ")

    def test_good_transfer_type_consistent_x15(self):
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "good.json"))
        self.assertEqual(code, 0, out + err)
        self.assertRegex(out, r"(?m)^PASS X15 ")

    def test_runtime_ring_group_editor_extension_fails_x15(self):
        # lỗi baseline: runtime actionType Ring_group kèm id nhân viên, editor vẫn Extension
        def m(g):
            next(x for x in g["nodes"] if x["id"] == "xfer_1")["actions"][0]["data"]["actionType"] = "Ring_group"
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r"(?m)^FAIL X15 xfer_1")
        self.assertRegex(out, r"(?m)^PASS X3 ")  # X3 chỉ kiểm ids khác rỗng: không bắt được ca này

    def test_ids_not_in_type_options_fails_x15(self):
        # runtime và editor cùng Ring_group nhưng ids là nhân viên (typeOptions.Ring_group không có id đó)
        def m(g):
            next(x for x in g["nodes"] if x["id"] == "xfer_1")["actions"][0]["data"]["actionType"] = "Ring_group"
            o = next(x for x in g["org_nodes"] if x["id"] == "xfer_1")
            ds = o["data"]["actions"][0]["datas"]
            ds["transferType"] = "Ring_group"
            ds["typeOptions"] = {"Extension": [], "Ring_group": [{"value": "nhom_mau_1", "label": "Nhom mau"}], "Outer_group": []}
            for od in o.get("orgDatas") or []:
                od["datas"]["transferType"] = "Ring_group"
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r"(?m)^FAIL X15 xfer_1.*nhan_vien_mau_1")

    def test_consistent_ring_group_passes_x15(self):
        # nút Ring_group ghép tay đúng (api-reference mục Ring_group): runtime, editor, typeOptions cùng nhóm
        def m(g):
            d = next(x for x in g["nodes"] if x["id"] == "xfer_1")["actions"][0]["data"]
            d.update(actionType="Ring_group", ids=["nhom_mau_1"])
            o = next(x for x in g["org_nodes"] if x["id"] == "xfer_1")
            ds = o["data"]["actions"][0]["datas"]
            ds["transferType"] = "Ring_group"
            ds["typeOptions"] = {"Extension": [], "Ring_group": [{"value": "nhom_mau_1", "label": "Nhom mau"}], "Outer_group": []}
            for od in o.get("orgDatas") or []:
                od["datas"]["transferType"] = "Ring_group"
        code, out, err = run("validate_smartagent.py", self._variant(m))
        self.assertRegex(out, r"(?m)^PASS X15 ")
        self.assertNotRegex(out, r"(?m)^FAIL X15 ")

    def test_extension_with_group_id_from_context_fails_x15(self):
        d = tempfile.mkdtemp(prefix="cg_ctx_")
        self.addCleanup(shutil.rmtree, d, True)
        ctx = os.path.join(d, "ctx.json")
        with open(ctx, "w", encoding="utf-8") as f:
            json.dump({"agents": [], "pbx": {"internal_groups": [{"_id": "nhan_vien_mau_1", "name": "Nhom mau"}]}}, f)
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "good.json"), "--context", ctx)
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r"(?m)^FAIL X15 xfer_1.*nhóm")

    def test_post_without_sent_warns_x10(self):
        code, out, err = run("validate_smartagent.py", "--mode", "post", os.path.join(FIX, "good.json"))
        self.assertEqual(code, 0, out + err)
        self.assertRegex(out, r"(?m)^WARN X10 ")

    def test_post_knowledge_lost_fails_x10(self):
        api = {"ref_id": "var_api_mau", "name": "API mau", "url": "https://api.example.invalid/x", "method": "POST",
               "headers": [{"id": "h1", "key": "Content-Type", "value": "application/json"}]}
        sent = self._variant(lambda g: g["nodes"][0]["ai_agent_config"]["knowledge"].update(apis=[copy.deepcopy(api)]))
        code, out, err = run("validate_smartagent.py", "--mode", "post", "--sent", sent, os.path.join(FIX, "good.json"))
        self.assertEqual(code, 1, out + err)
        self.assertRegex(out, r"(?m)^FAIL X10 .*var_api_mau")

    def test_usage_errors_exit_2(self):
        code, out, err = run("validate_smartagent.py")
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        code, out, err = run("validate_smartagent.py", os.path.join(FIX, "khong_ton_tai.json"))
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_validator_is_read_only(self):
        p = os.path.join(FIX, "good.json")
        with open(p, "rb") as f:
            before = f.read()
        run("validate_smartagent.py", p)
        with open(p, "rb") as f:
            self.assertEqual(before, f.read())


class TestTtsLint(unittest.TestCase):
    def test_module(self):
        if SCRIPTS not in sys.path:
            sys.path.insert(0, SCRIPTS)
        import tts_lint
        kinds = {i["kind"] for i in tts_lint.lint_text("Gọi 0123 cho CSKH (nhé), anh hoặc chị", "t")}
        self.assertEqual(kinds, {"chu_so", "viet_tat", "ky_hieu", "anh_hoac_chi"})
        self.assertEqual(tts_lint.lint_text("Dạ em chào anh/chị, {{var_ten}} ạ.", "t"), [])
        self.assertEqual(tts_lint.lint_instruction('Tuyệt đối không nói "anh hoặc chị".', "t"), [])
        self.assertTrue(tts_lint.lint_instruction("Hãy gọi khách là anh hoặc chị.", "t"))

    def test_cli(self):
        code, out, _ = run("tts_lint.py", "--text", "Còn 2 phút")
        self.assertEqual(code, 1)
        self.assertIn("chu_so", out)
        code, out, _ = run("tts_lint.py", os.path.join(FIX, "good.json"))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
