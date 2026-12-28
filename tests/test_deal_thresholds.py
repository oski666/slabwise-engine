from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node")
def test_probability_ring_thresholds():
    src = Path("prototype/v7/src/app.html").read_text(encoding="utf-8")
    ring = "function ring(p)" + src.split("function ring(p)", 1)[1].split("\n}", 1)[0] + "\n}"
    subprocess.run(["node", "-e", "const reduce=true, tx=x=>x;\n" + ring + """
for (const [p, label] of [[.499,49],[.5,50],[.799,79],[.7999,79],[.8,80],[1,100]]) {
  const html = ring(p);
  if (!html.includes(' '+label+'%"') || !html.includes('<b>'+label+'%</b>')) throw Error(p);
}
"""], check=True)


def test_listing_probability_keeps_precision():
    import ast
    tree = ast.parse(Path("scripts/deals_refresh.py").read_text(encoding="utf-8"))
    fields = [k.value for k in ast.walk(tree) if isinstance(k, ast.keyword)
              and k.arg == "p_deal" and "pd_" in ast.unparse(k.value)]
    assert len(fields) == 1
    assert ast.unparse(fields[0]) == "float(pd_)"
