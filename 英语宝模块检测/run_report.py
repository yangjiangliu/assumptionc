# -*- coding: utf-8 -*-
"""
本地测试入口（C同学用，不是交付物）
==================================
直接跑：python run_report.py
会：① 收集错题 → ② 生成三份报告 → ③ 打印路径
邮件默认关闭，需要时按最底部注释打开。
（真实项目里这一步由 B 的 web_server.py 触发，你不需要提交这个文件到 git）
"""
import os
import sys
import json
import shutil
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.error_collector import ErrorCollector
from src.report_exporter import ReportExporter

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE, "data", "inspection_state.json")

with open(DATA_FILE, "r", encoding="utf-8") as f:
    questions = json.load(f)["questions"]

# 版本/单元从 inspection 数据的 qid 自动读取（qid 格式：教材-模块-单元-题号）
# 这样不用手填，换教材/换单元时 inspection 里是什么就读什么
# —— 支持同批混多个版本：先收集所有未通过题各自的版本/单元，用来生成友好标签
def _norm_unit(seg):
    seg = str(seg)
    return seg if seg.startswith("U") else f"U{seg}"

_ver_set, _unit_set = set(), set()
for _qid, _qd in questions.items():
    if _qd.get("overall_passed") is not False:
        continue
    _p = _qid.split("-")
    if _p:
        _ver_set.add(_p[0])
    if len(_p) >= 3:
        _unit_set.add(_norm_unit(_p[2]))

_first = next(iter(questions))          # 取第一道题的 qid（保留给旧引用）
_parts = _first.split("-")
VERSION = _parts[0]                      # 教材名，如 "新湘鲁六上"
_unit_seg = _parts[2] if len(_parts) >= 3 else "U6"   # 单元段，如 "U6"
UNIT = int(_unit_seg[1:]) if str(_unit_seg).startswith("U") else int(_unit_seg)

def _ver_label():
    vs = sorted(_ver_set)
    return vs[0] if len(vs) == 1 else "多版本(" + "/".join(vs) + ")"

def _unit_label():
    us = sorted(_unit_set)
    return us[0] if len(us) == 1 else "+".join(us)

# 第1步：收集错题（建 errors/ 文件夹 + 红框图）
coll = ErrorCollector(os.path.join(BASE, "outputs"))
res = coll.collect(questions, VERSION, UNIT)
print(f"✅ 收集完成：{res['failed']}/{res['total']} 题出错")
print(f"   输出目录：{res['output_dir']}")

# 第2步：只生成"仅错误报告"report_errors.html（其余产物不再生成）
meta = {"version": _ver_label(), "unit": _unit_label(),
        "time": datetime.now().isoformat(timespec="seconds")}
exp = ReportExporter(res["output_dir"])
p_err = exp.export_html_errors(questions, meta)
print("✅ 报告已生成：")
print(f"   仅错误报告：{p_err}")

# 注：按需求不再生成 error_cards.zip 与 错题_*.zip，outputs 只保留 errors/ 与 report_errors.html

# 第3步（可选）：发邮件 —— 取消下面注释、配好环境变量 EMAIL_USER / EMAIL_PASSWORD 即可启用
# from src.email_sender import EmailSender
# EmailSender().send_report(
#     "老师@example.com",                        # ← 改成真实老师邮箱
#     f"英语宝检测汇总 · {_ver_label()} {_unit_label()}",
#     html_body=(
#         f"<p>老师好，本次英语宝 AI 题目检测的错题见附件 <b>report_errors.html</b>："
#         f"含每题红框标注图、所属版本/模块/单元/题号，以及错误维度与原因，可直接用浏览器打开。</p>"
#     ),
#     attachments=[p_err],                       # 仅错误报告 html
# )

print("\n🎉 全部完成！用浏览器打开 report_errors.html 即可查看。")
