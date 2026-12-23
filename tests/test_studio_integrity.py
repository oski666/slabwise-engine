"""D405: exercise the JS shipped to creators without capturing a real screen."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "social/reel-studio/src"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")


def check(file, start, end, cases):
    src = (SRC / file).read_text(encoding="utf8")
    i = src.index(start)
    js = src[i:src.index(end, i)]
    subprocess.run(["node", "-"], input="const assert=require('node:assert/strict');\n" + js + cases,
                   text=True, check=True, timeout=20)


def test_card_pack_identity():
    check("carta.html", "function readPick()", "const G =", r"""
const location={},localStorage={getItem:()=>JSON.stringify(p)};
const p={grade:10,grades:[{grade:10,value:30},{grade:9,value:10},{grade:8,value:null}]};
for(const id of ["base1-1","base1-1/1st","base1-1/shadowless","a/reverse","ja:sv1a-080","zh:x/masterball"]){
 p.id=id;
 for(const grade of [9,10]){
  location.hash="#"+encodeURIComponent(id)+"/"+grade;
  assert.deepEqual(readPick(),{...p,grade});
 }
}
location.hash="";
assert.deepEqual(readPick(),p);
for(const hash of ["#other/10","#zh%3Ax%2Fmasterball/8","#zh%3Ax%2Fmasterball/7","#bad%/10",
                   "#zh%3Ax%2Fmasterball/10.0","#zh%3Ax%2Fmasterball/","#/10","#x"]){
 location.hash=hash;
 assert.equal(readPick(),null);
}
location.hash="";
for(const value of [null,"bad","{}"]){
 localStorage.getItem=()=>value;assert.equal(readPick(),null);
}
localStorage.getItem=()=>{throw Error("storage denied")};
assert.equal(readPick(),null);
""")


def test_capture_requires_crop_and_complete_video():
    check("reel3.html", '$("#idl").onclick', "/* ---------- form", r"""
var btn,msg={};function $(s){return s==="#idl"?(btn??={}):msg}
const ICUR={id:"test"},SCUR={scenes:[{}]},STM=null,sDur=()=>1,fit=()=>{},sPlay=()=>{};
let mode,started,stopped,shown,finish,interrupt,active;
const document={body:{classList:{add(){active=true},remove(){active=false},contains(){return active}}}};
const setTimeout=(fn,delay)=>{if(delay===500)fn();else finish=fn};
const tr={getSettings:()=>({displaySurface:mode==="screen"?"monitor":"browser"}),
 readyState:"live",stop(){stopped++},addEventListener(k,fn){interrupt=fn}};
const CropTarget={fromElement:async()=>({})};
const navigator={mediaDevices:{getDisplayMedia:async()=>({getVideoTracks:()=>[tr],getTracks:()=>[tr]})}};
class MediaRecorder{
 static isTypeSupported(){return mode!=="codec"}
 start(){started++;this.state="recording";if(mode==="error")throw Error("start")}
 stop(){this.state="inactive";if(mode!=="empty")this.ondataavailable({data:new Blob(["ok"])});
 this.onstop()}
}
const window={MediaRecorder,CropTarget};
function previewReel(blob,id){assert.equal(id,"test");assert.ok(blob.size);shown++}
(async()=>{
 for(mode of ["screen","missing","denied","codec","error","empty","interrupted","ok"]){
  started=stopped=shown=0;finish=null;
  tr.cropTo=mode==="missing"?undefined:async()=>{if(mode==="denied")throw Error("denied")};
  await btn.onclick();
  if(mode==="interrupted")interrupt();else if(finish)finish();
  if(["screen","missing","denied","codec"].includes(mode))assert.equal(started,0);
  assert.equal(stopped,1,mode);assert.ok(!active&&!btn.disabled,mode);
  assert.equal(shown,mode==="ok"?1:0,mode);
 }
})().catch(e=>{console.error(e);process.exitCode=1});
""")
