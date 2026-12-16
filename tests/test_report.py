from string import Template

import pytest
from test_activity import DAY, make_repo

from scripts.activity import Change
from scripts.report import classify, main, render, webpage


@pytest.mark.parametrize(
    "text,kind",
    [
        ("feat(api): hook", "新功能"),
        ("fix: bad", "修复"),
        ("refactor: go", "重构"),
        ("优化查询", "优化"),
        ("docs: x", "文档"),
        ("test: y", "测试"),
        ("WIP: x", "待核实"),
        ("未完成离线重试", "待核实"),
        ("待办完善文档", "待核实"),
        ("feat: WIP 本地同步", "待核实"),
    ],
)
def test_category(text, kind):
    assert classify(text) == kind


def test_group():
    row = Change("abc", DAY, "feat: <script>", 1, 2, 3)
    report = render({"A": [row, row]}, DAY, DAY, "日报", ["未做"], Template("$projects\n$pending"))
    assert report.count("feat") == 1 and report.count("abc") == 2
    assert "<script>" not in webpage(report)


def test_html_evidence():
    result = webpage("## 未完成或待核实\n- <img>（03-04 abcdef123）")
    assert "<small>03-04 abcdef123</small>" in result
    assert "&lt;img&gt;" in result and "<img>" not in result
    assert "{{content}}" not in result and "<script" not in result


def test_export(tmp_path):
    repo = make_repo(tmp_path / "demo")
    out = tmp_path / "out"
    args = [
        str(repo),
        "--start",
        "2026-04-07",
        "--end",
        "2026-04-08",
        "--format",
        "both",
        "--out",
        str(out),
        "--session",
        "missing.jsonl",
    ]
    main(args)
    main(args)
    assert len(list(out.iterdir())) == 4
    for path in out.iterdir():
        content = path.read_text(encoding="utf-8")
        assert "item 2" in content and "全部作者" in content


def test_personal_template(tmp_path):
    repo = make_repo(tmp_path / "sample")
    template = tmp_path / "custom.md"
    template.write_text("# $title\n$projects", encoding="utf-8")
    out = tmp_path / "out"
    main(
        [
            str(repo),
            "--author",
            "Alex",
            "--start",
            "2026-04-08",
            "--end",
            "2026-04-08",
            "--template",
            str(template),
            "--out",
            str(out),
        ]
    )
    report = next(out.glob("*.md")).read_text(encoding="utf-8")
    assert "指定作者" in report and "Alex" not in report
    assert "item 2" in report and "item 1" not in report
