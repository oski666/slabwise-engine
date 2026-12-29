from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="requires Node")
def test_home_counts_distinguish_model_and_card_scope():
    source = Path("prototype/v7/src/app.html").read_text(encoding="utf-8")
    fn = "function freshLine()" + source.split("function freshLine()", 1)[1].split("\n}", 1)[0] + "\n}"
    subprocess.run(["node", "-e", fn + """
const assert = require('node:assert/strict');
const D = {real:true, asof:'2026-01-01', n_sales:100, n_removed:9};
const nf0 = {format:String}, dateF=x=>x, dealsLive=()=>false;
let lang=0;
const tx=(...args)=>args[lang];
assert(freshLine().includes('100 vendite considerate dal modello'));
assert(!freshLine().includes('vendite escluse'));
D.tally={counted:100, excluded:7, fresh:3};
assert(freshLine().includes('7 vendite escluse riportate nelle schede'));
lang=1;
assert(freshLine().includes('100 sales used by the model'));
assert(freshLine().includes('7 excluded sales listed on card pages'));
D.real=false;
assert.equal(freshLine(),'');
"""], check=True)
