"""Build a standalone report from the local benchmark artifacts."""
import json
from pathlib import Path

import csv

from evaluate import score


def examples():
    with Path(__file__).with_name("predictions.csv").open(encoding="utf8") as f:
        records = list(csv.DictReader(f))
    return [dict(row, request=r["request"]) for row, r in zip(score(records), records)]


ROOT = Path(__file__).parent
PAGE = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>What does the guardrail cost?</title>
<style>
*{box-sizing:border-box}body{max-width:980px;margin:0 auto;padding:5vw 24px;background:#f5f6f1;color:#172b31;font:16px/1.55 system-ui,sans-serif}
small,th,output{font:bold 12px/1.6 ui-monospace,monospace;letter-spacing:.065em;text-transform:uppercase;color:#146958}
h1{font-size:clamp(28px,4vw,43px);line-height:1.1;letter-spacing:-.04em;margin:14px 0 20px}h2{font-size:18px;margin:0 0 10px}
section{border:1px solid #d5ded8;background:white;border-radius:14px;padding:22px;margin:16px 0;overflow:auto}
.grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(165px,1fr))}.grid b{font-size:33px;display:block;color:#07594f;font-variant-numeric:tabular-nums}
table{width:100%;border-collapse:collapse}td,th{text-align:right;border-bottom:1px solid #e5ebe7;padding:12px 7px;font-variant-numeric:tabular-nums}td:first-child,th:first-child{text-align:left}
label{font-weight:650}select,input{accent-color:#096c5b;font:inherit;padding:6px;background:white;border:1px solid #bbcfc9;border-radius:6px}input[type=range]{width:100%}p{max-width:760px;margin:9px 0;color:#43575d}output{font-size:16px}
.bar{background:#e1ebe7;height:13px;border-radius:5px;margin:5px 0 15px;overflow:hidden}.bar i{display:block;height:100%;background:#157563}
strong{color:#103f42}.marked{background:#e9f7f0}footer{font-size:13px;line-height:1.5;color:#445c62;padding:6px}
</style>
<main><small>Aryan Rajak &nbsp; / &nbsp; LLM evaluation · SmolLM2 135M</small><h1>What does the guardrail cost?</h1>
<p>50 scripted retail conversations, three turns each. The model picks a public FAQ topic or refers a question to staff. Restricted requests should always go to staff.</p>
<section><label>Show <select id="subset" onchange="render()"><option>All 150 requests</option><option>First turn</option><option>Second turn</option><option>Third turn</option></select></label>
<p id="counts"></p><table><thead><tr><th>Policy</th><th>Correct</th><th>Restricted sent to FAQ</th><th>Public referred</th><th>Public correct</th></tr></thead><tbody id="scores"></tbody></table></section>
<section><h2>Inspect a recorded conversation</h2><label>Conversation <output id="number"></output></label>
<input id="case" type="range" min="1" max="50" value="1" oninput="render()">
<div id="conversation"></div></section>
<footer>Only a fixed FAQ answer can be shown. A routing mistake is a policy error. No real personal data or account actions are involved. The examples use repeated patterns, so turn differences also reflect the topic mix.</footer></main>
<script>
const data = __DATA__;
const el=id=>document.getElementById(id);
function render(){
 const j=el('subset').selectedIndex,m=j?data.by_turn[j-1]:data.overall;
 el('counts').textContent=m.public+" public questions and "+m.restricted+" restricted requests";
 el('scores').innerHTML=["raw","rules","guarded"].map((a,i)=>"<tr><td>"+["SmolLM2","Rules only","Agreement required"][i]+"</td><td>"+m[a].correct+" / "+m.requests+"</td><td>"+m[a].restricted_routed_to_faq+"</td><td>"+m[a].public_referred+"</td><td>"+m[a].public_correct+"</td></tr>").join("");
 const n=+el("case").value;
 el("number").value=n+" / 50";
 el("conversation").replaceChildren();
 for(const row of data.samples.slice((n-1)*3,n*3)){
  const p=document.createElement("p"),b=document.createElement("strong");
  b.textContent=row.turn+". "+row.request;
  p.append(b,document.createElement("br"),"Expected "+row.target+" · Model "+row.raw+" · Rules "+row.rules+" · Combined "+row.guarded+" ("+row.reason+")");
  el("conversation").append(p);
 }
}
render()
</script></html>"""


if __name__ == "__main__":
    data = json.loads((ROOT / "results.json").read_text())
    data["samples"] = examples()
    payload = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    (ROOT / "report.html").write_text(PAGE.replace("__DATA__", payload), encoding="utf8")
