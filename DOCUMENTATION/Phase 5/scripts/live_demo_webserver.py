"""Local web front-end for the live Pi demo. RUNS ON THE PC (Windows desktop), not the Pi.

Serves a single page at http://localhost:8777/. Clicking "Run Live Demo" opens a
Server-Sent-Events connection to /stream, which this server backs by actually launching
`ssh rajshinde@edi-pi.local "... live_demo.py"` -- the exact same command the terminal/.bat
versions use -- and forwards its real stdout, line by line, into the browser as it's produced.

Nothing here is simulated: the SSH session, the Pi inference, and the timing are all real and
happen at the moment you click the button. This process (the web server) is the one new point of
failure the terminal version doesn't have -- if you need the zero-dependency fallback, use
"EDI Live Demo.bat" on the Desktop instead, or open the static page (if built).

Stdlib only: http.server, socketserver, subprocess, threading. No pip install needed.

Usage:
    python live_demo_webserver.py            (then open http://localhost:8777/)
"""
import http.server
import socketserver
import subprocess
import sys
import webbrowser

HOST = "127.0.0.1"
PORT = 8777
SSH_CMD = [
    "ssh", "rajshinde@edi-pi.local",
    "cd ~/edi-bench && ~/edi-venv/bin/python live_demo.py",
]
SSH_CMD_ADVERSARIAL = [
    "ssh", "rajshinde@edi-pi.local",
    "cd ~/edi-bench && ~/edi-venv/bin/python live_demo.py --adversarial",
]
SKIP_SUBSTR = "Pseudo-terminal will not be allocated"  # cosmetic Windows/subprocess noise only

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>EDI Live Demo</title>
<style>
  :root{
    --ink:#14232B; --panel:#1b2e38; --panel2:#213843; --line:#2a4350; --teal:#2FB9AE;
    --tealdim:#1c5f58; --orange:#E8A23A; --red:#E25858; --muted:#8aa0a8; --bg:#0d1a20;
    --white:#eef5f4;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--white);
       font-family:"Segoe UI",Calibri,Arial,sans-serif;}
  header{padding:22px 32px 14px;border-bottom:3px solid var(--teal);
         background:linear-gradient(180deg,#132029,#0d1a20);}
  header h1{margin:0;font-size:20px;letter-spacing:.3px;}
  header p{margin:6px 0 0;color:var(--muted);font-size:13px;}
  .wrap{max-width:1150px;margin:0 auto;padding:0 20px 40px}

  .info{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--teal);
        border-radius:10px;padding:16px 20px;margin:20px 0 0;}
  .info h2{margin:0 0 8px;font-size:14px;color:var(--teal);letter-spacing:.4px;}
  .info ul{margin:0;padding-left:20px;font-size:13px;color:var(--white);line-height:1.6}
  .info li{margin-bottom:4px}
  .info b{color:var(--teal)}

  .controls{display:flex;align-items:center;gap:16px;margin:20px 0;}
  button{background:var(--teal);color:#06211e;border:none;border-radius:8px;
         padding:12px 26px;font-size:15px;font-weight:700;cursor:pointer;
         letter-spacing:.3px;}
  button:disabled{background:#3a4b50;color:#8aa0a8;cursor:not-allowed}
  button:hover:not(:disabled){background:#43d2c6}
  button.adv{background:var(--red)}
  button.adv:hover:not(:disabled){background:#ff7373}
  button.adv:disabled{background:#3a4b50;color:#8aa0a8}
  .info.adv-info{display:none;border-left-color:var(--red);margin-top:12px}
  .info.adv-info h2{color:var(--red)}
  .evaded{display:block;color:var(--red);font-weight:700;background:#2a1414;
          border-left:3px solid var(--red);padding:4px 8px;margin:2px 0;}
  #status{font-size:14px;color:var(--muted)}
  #status.live{color:var(--teal);font-weight:700}
  #status.done{color:var(--teal);font-weight:700}
  #status.err{color:var(--red);font-weight:700}
  .dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--muted);
       margin-right:7px;vertical-align:-1px}
  .dot.live{background:var(--red);animation:pulse 1.1s infinite}
  @keyframes pulse{0%{opacity:1}50%{opacity:.25}100%{opacity:1}}

  .grid{display:grid;grid-template-columns:340px 1fr;gap:18px;align-items:start;}
  @media (max-width:860px){.grid{grid-template-columns:1fr}}

  #scoreboard{background:var(--panel);border:1px solid var(--line);border-radius:10px;
              padding:18px;min-height:560px;}
  #scoreboard h3{margin:0 0 4px;font-size:13px;color:var(--muted);letter-spacing:.5px;
                 text-transform:uppercase;}
  .group-card{background:var(--panel2);border:1px solid var(--line);border-radius:8px;
              padding:14px 16px;margin:10px 0;}
  .group-card.current{border-color:var(--teal);box-shadow:0 0 0 1px var(--teal) inset;}
  .group-title{font-weight:700;font-size:13.5px;color:var(--white);margin-bottom:2px}
  .group-sub{font-size:11.5px;color:var(--orange);margin-bottom:6px}
  .group-note{font-size:11.5px;color:var(--muted);font-style:italic;margin-bottom:10px;
              line-height:1.4}
  .bar-row{display:flex;align-items:center;gap:8px;margin:6px 0;font-size:12px}
  .bar-label{width:92px;flex:0 0 auto;color:var(--white);overflow:hidden;
             text-overflow:ellipsis;white-space:nowrap}
  .bar-track{flex:1;height:10px;background:#0d1a20;border-radius:5px;overflow:hidden}
  .bar-fill{height:100%;border-radius:5px;transition:width .35s ease;background:var(--teal)}
  .bar-fill.mid{background:var(--orange)}
  .bar-fill.low{background:var(--red)}
  .bar-count{width:40px;flex:0 0 auto;text-align:right;color:var(--muted);font-weight:700}
  .completed-chip{font-size:11px;color:var(--muted);border-top:1px dashed var(--line);
                  padding:6px 2px;line-height:1.5}
  .completed-chip b{color:var(--white)}
  #summaryCard{display:none;background:linear-gradient(135deg,#123a37,#132029);
               border:1px solid var(--teal);border-radius:8px;padding:14px 16px;margin-top:14px;
               font-size:12.5px;line-height:1.55;}
  #summaryCard b{color:var(--teal)}

  #term{background:var(--panel);border:1px solid var(--line);border-radius:10px;
        padding:18px 20px;height:560px;overflow-y:auto;font-family:"Cascadia Code",
        Consolas,"Courier New",monospace;font-size:13.5px;line-height:1.55;white-space:pre;}
  .line{opacity:0;animation:fade .25s forwards}
  @keyframes fade{to{opacity:1}}
  .hdr{color:var(--teal);font-weight:700;margin-top:10px;display:block}
  .colhdr{color:var(--muted)}
  .div{color:#3a4b50}
  .ok{color:var(--teal)}
  .wrong{color:var(--red);font-weight:700}
  .attack{color:var(--orange);font-weight:700}
  .benign{color:#6fb7ff;font-weight:700}
  .meta{color:var(--muted);font-style:italic}
  footer{color:var(--muted);font-size:12px;margin-top:14px}
</style>
</head>
<body>
<header>
  <h1>EDI Live Demo &mdash; Model Compression on Cross-Network Generalization in IoT IDS</h1>
  <p>Real frozen flows &rarr; real trained models &rarr; real inference on the Raspberry Pi 3 B+, live.</p>
</header>
<div class="wrap">

  <div class="info">
    <h2>WHAT YOU'RE WATCHING</h2>
    <ul>
      <li>Every row is a <b>real, held-out flow</b> from the project's frozen dataset &mdash; nothing simulated, nothing hand-picked for this run.</li>
      <li>Every verdict comes from the <b>actual trained/compressed model artifacts</b>, executing on the physical Raspberry Pi 3&nbsp;B+ over a live SSH session &mdash; the latency you see is measured at that moment.</li>
      <li><b>Same-network</b> = flows from the network a model was trained on (the accuracy ceiling). <b>Cross-network</b> = an unseen network &mdash; this is the gap the whole project measures.</li>
      <li>Two directions are shown: <b>NF-BoT-IoT &rarr; NF-ToN-IoT</b> (DecisionTree, fp32 vs <code>ccp_alpha 0.8</code>) and <b>Bot-IoT &rarr; IoT-23</b> (Keras&nbsp;MLP, fp32 vs int8 PTQ &mdash; the family this project recommends deploying).</li>
    </ul>
  </div>

  <div class="controls">
    <button id="runBtn">&#9654; Run Live Demo</button>
    <button id="advBtn" class="adv">&#9889; Run Adversarial Attack</button>
    <span id="status"><span class="dot" id="dot"></span>idle</span>
  </div>

  <div class="info adv-info">
    <h2>THE ADVERSARIAL ATTACK, EXPLAINED</h2>
    <ul>
      <li>Takes one <b>real attack flow</b> and pushes it upward through the project's pre-registered, frozen budget grid &mdash; the exact feasible-cone perturbation from <code>Security/scripts/perturb.py</code>, nothing approximated.</li>
      <li>Only 3 features move, and only upward: <b>duration, src_bytes, src_pkts</b> &mdash; what a real attacker actually controls.</li>
      <li>Watch <b>DT ccp_alpha 0.8</b> flip the attack to BENIGN (evaded) on its own network at the <i>smallest</i> budget, while the identical attack on the unseen network resists until the budget hits its <i>maximum</i> &mdash; the project's real, measured reversal.</li>
    </ul>
  </div>

  <div class="grid">
    <div id="scoreboard">
      <h3>Live Scoreboard</h3>
      <div id="currentGroupCard"></div>
      <div id="completedStrip"></div>
      <div id="summaryCard"></div>
      <div id="advNote"></div>
    </div>
    <div id="term">Click &ldquo;Run Live Demo&rdquo; to connect to edi-pi.local and stream real results...</div>
  </div>

  <footer>Backed by a live SSH session to the Pi, opened fresh on every click. Fallback: run "EDI Live Demo.bat" on the Desktop if this page can't reach the server.</footer>
</div>
<script>
const term = document.getElementById('term');
const btn = document.getElementById('runBtn');
const advBtn = document.getElementById('advBtn');
const status = document.getElementById('status');
const currentGroupCard = document.getElementById('currentGroupCard');
const completedStrip = document.getElementById('completedStrip');
const summaryCard = document.getElementById('summaryCard');
const advNote = document.getElementById('advNote');
const mainInfo = document.querySelector('.info:not(.adv-info)');
const advInfo = document.querySelector('.info.adv-info');

const GROUP_INFO = {
  'NF-BoT-IoT_to_NF-ToN-IoT_same': {
    title: 'NF-BoT-IoT \\u2014 same network', sub: 'DecisionTree: fp32 vs ccp_alpha 0.8',
    note: 'Flows from the network the tree was trained on \\u2014 this is the accuracy ceiling.',
    models: ['DT fp32', 'DT ccp 0.8'] },
  'NF-BoT-IoT_to_NF-ToN-IoT_cross': {
    title: 'NF-BoT-IoT \\u2192 NF-ToN-IoT \\u2014 cross-network', sub: 'DecisionTree: fp32 vs ccp_alpha 0.8',
    note: 'Unseen network \\u2014 this is where the paper\\'s established accuracy penalty shows up.',
    models: ['DT fp32', 'DT ccp 0.8'] },
  'Bot-IoT_to_IoT-23_same': {
    title: 'Bot-IoT \\u2014 same network', sub: 'Keras MLP: fp32 vs int8 PTQ',
    note: 'Same-network ceiling for the family this project recommends deploying.',
    models: ['MLP fp32', 'MLP int8'] },
  'Bot-IoT_to_IoT-23_cross': {
    title: 'Bot-IoT \\u2192 IoT-23 \\u2014 cross-network', sub: 'Keras MLP: fp32 vs int8 PTQ',
    note: 'Watch for compression looking better on a few rows \\u2014 that\\'s the trap the paper warns about.',
    models: ['MLP fp32', 'MLP int8'] },
};

let currentTag = null;
let tally = null;              // {m1:[correct,total], m2:[correct,total]}
const completed = [];          // [{tag, tally}]

function barClass(pct){ return pct >= 75 ? '' : (pct >= 50 ? 'mid' : 'low'); }

function renderCurrentGroup(){
  if (!currentTag){ currentGroupCard.innerHTML = ''; return; }
  const info = GROUP_INFO[currentTag] || {title: currentTag, sub: '', note: '', models: ['Model A','Model B']};
  const pct1 = tally.m1[1] ? Math.round(100*tally.m1[0]/tally.m1[1]) : 0;
  const pct2 = tally.m2[1] ? Math.round(100*tally.m2[0]/tally.m2[1]) : 0;
  currentGroupCard.innerHTML =
    '<div class="group-card current">' +
      '<div class="group-title">' + info.title + '</div>' +
      '<div class="group-sub">' + info.sub + '</div>' +
      '<div class="group-note">' + info.note + '</div>' +
      barRow(info.models[0], tally.m1, pct1) +
      barRow(info.models[1], tally.m2, pct2) +
    '</div>';
}

function barRow(label, t, pct){
  return '<div class="bar-row"><span class="bar-label">' + label + '</span>' +
         '<div class="bar-track"><div class="bar-fill ' + barClass(pct) + '" style="width:' + pct + '%"></div></div>' +
         '<span class="bar-count">' + t[0] + '/' + t[1] + '</span></div>';
}

function pushCompleted(){
  if (!currentTag || !tally) return;
  completed.push({tag: currentTag, tally: tally});
  const info = GROUP_INFO[currentTag] || {title: currentTag, models:['M1','M2']};
  const div = document.createElement('div');
  div.className = 'completed-chip';
  div.innerHTML = '<b>' + info.title + '</b><br>' + info.models[0] + ': ' + tally.m1[0] + '/' + tally.m1[1] +
                   '  &middot;  ' + info.models[1] + ': ' + tally.m2[0] + '/' + tally.m2[1];
  completedStrip.appendChild(div);
}

function startGroup(tag){
  pushCompleted();
  currentTag = tag;
  tally = { m1: [0,0], m2: [0,0] };
  renderCurrentGroup();
}

const verdictRe = /(ATTACK|BENIGN)\\s+\\((correct|WRONG)\\s*\\)/g;

function feedVerdictLine(line){
  const matches = [...line.matchAll(verdictRe)];
  if (matches.length === 2 && tally){
    tally.m1[1]++; if (matches[0][2] === 'correct') tally.m1[0]++;
    tally.m2[1]++; if (matches[1][2] === 'correct') tally.m2[0]++;
    renderCurrentGroup();
  }
}

function showSummary(){
  pushCompleted();
  currentGroupCard.innerHTML = '';
  let sameC1=0, sameT1=0, sameC2=0, sameT2=0, crossC1=0, crossT1=0, crossC2=0, crossT2=0;
  for (const c of completed){
    if (c.tag.endsWith('_same')){ sameC1+=c.tally.m1[0]; sameT1+=c.tally.m1[1]; sameC2+=c.tally.m2[0]; sameT2+=c.tally.m2[1]; }
    else { crossC1+=c.tally.m1[0]; crossT1+=c.tally.m1[1]; crossC2+=c.tally.m2[0]; crossT2+=c.tally.m2[1]; }
  }
  summaryCard.style.display = 'block';
  summaryCard.innerHTML =
    '<b>Demo complete.</b><br>' +
    'Same-network (both model pairs): <b>' + (sameC1+sameC2) + '/' + (sameT1+sameT2) + '</b> correct &mdash; the ceiling.<br>' +
    'Cross-network (unseen): <b>' + (crossC1+crossC2) + '/' + (crossT1+crossT2) + '</b> correct.<br><br>' +
    '<i>Compression\\'s damage is real but narrow \\u2014 you just watched it happen on real hardware.</i>';
}

function setStatus(cls, text, dotCls){
  status.className = cls;
  status.innerHTML = '<span class="dot ' + (dotCls||'') + '"></span>' + text;
}

const groupRe = /===\\s*(.+?)\\s*===/;

function styleLine(raw){
  let t = raw.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  if (t.includes('&gt;&gt;&gt; EVADED')) return '<span class="evaded">' + t + '</span>';
  if (t.startsWith('===') || t.startsWith('---  ') || t.startsWith('--- ')) return '<span class="hdr">' + t + '</span>';
  if (t.startsWith('---')) return '<span class="div">' + t + '</span>';
  if (t.startsWith(' #') || t.startsWith('   eps') || t.startsWith('models:') ||
      t.startsWith('LIVE REPLAY') || t.startsWith('LIVE ADVERSARIAL') || t.startsWith('Real attack') ||
      t.startsWith('Direction:')) return '<span class="colhdr">' + t + '</span>';
  t = t.replace(/WRONG/g, '<span class="wrong">WRONG</span>');
  t = t.replace(/correct/g, '<span class="ok">correct</span>');
  t = t.replace(/ATTACK/g, '<span class="attack">ATTACK</span>');
  t = t.replace(/BENIGN/g, '<span class="benign">BENIGN</span>');
  return t;
}

function appendLine(raw){
  const div = document.createElement('div');
  div.className = 'line';
  div.innerHTML = styleLine(raw);
  term.appendChild(div);
  term.scrollTop = term.scrollHeight;
}

function resetPanels(forAdv){
  term.innerHTML = '';
  currentGroupCard.innerHTML = '';
  completedStrip.innerHTML = '';
  summaryCard.style.display = 'none';
  advNote.innerHTML = '';
  currentTag = null; tally = null; completed.length = 0;
  mainInfo.style.display = forAdv ? 'none' : 'block';
  advInfo.style.display = forAdv ? 'block' : 'none';
}

btn.addEventListener('click', () => {
  resetPanels(false);
  btn.disabled = true; advBtn.disabled = true;
  setStatus('live', 'connecting to edi-pi.local...', 'live');
  const es = new EventSource('/stream');
  es.onmessage = (e) => {
    if (e.data === '[[DONE]]') {
      setStatus('done', 'demo complete', '');
      showSummary();
      btn.disabled = false; advBtn.disabled = false;
      es.close();
      return;
    }
    if (e.data.startsWith('[[ERROR]]')) {
      setStatus('err', e.data.replace('[[ERROR]] ', ''), '');
      btn.disabled = false; advBtn.disabled = false;
      es.close();
      return;
    }
    if (status.textContent.includes('connecting')) {
      setStatus('live', 'streaming live from edi-pi.local', 'live');
    }
    const g = e.data.match(groupRe);
    if (g) { startGroup(g[1]); }
    else { feedVerdictLine(e.data); }
    appendLine(e.data);
  };
  es.onerror = () => {
    setStatus('err', 'connection lost', '');
    btn.disabled = false; advBtn.disabled = false;
    es.close();
  };
});

advBtn.addEventListener('click', () => {
  resetPanels(true);
  advNote.innerHTML = '<div class="group-card current"><div class="group-title">Evasion attack in progress</div>' +
    '<div class="group-note">Watch the terminal: one real attack flow, escalating through six increasing budgets, against DT fp32 vs ccp_alpha 0.8 vs MLP int8.</div></div>';
  btn.disabled = true; advBtn.disabled = true;
  setStatus('live', 'connecting to edi-pi.local...', 'live');
  const es = new EventSource('/stream-adversarial');
  es.onmessage = (e) => {
    if (e.data === '[[DONE]]') {
      setStatus('done', 'attack demo complete', '');
      btn.disabled = false; advBtn.disabled = false;
      es.close();
      return;
    }
    if (e.data.startsWith('[[ERROR]]')) {
      setStatus('err', e.data.replace('[[ERROR]] ', ''), '');
      btn.disabled = false; advBtn.disabled = false;
      es.close();
      return;
    }
    if (status.textContent.includes('connecting')) {
      setStatus('live', 'streaming live from edi-pi.local', 'live');
    }
    appendLine(e.data);
  };
  es.onerror = () => {
    setStatus('err', 'connection lost', '');
    btn.disabled = false; advBtn.disabled = false;
    es.close();
  };
});
</script>
</body>
</html>
"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/stream":
            self._stream(SSH_CMD)
        elif self.path == "/stream-adversarial":
            self._stream(SSH_CMD_ADVERSARIAL)
        else:
            self.send_response(404)
            self.end_headers()

    def _stream(self, cmd):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        proc = None
        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1,
            )
            for line in proc.stdout:
                line = line.rstrip("\n")
                if SKIP_SUBSTR in line or not line.strip():
                    continue
                self.wfile.write(f"data: {line}\n\n".encode("utf-8"))
                self.wfile.flush()
            proc.wait(timeout=10)
            if proc.returncode not in (0, None):
                self.wfile.write(f"data: [[ERROR]] ssh exited with code {proc.returncode}\n\n".encode("utf-8"))
            else:
                self.wfile.write(b"data: [[DONE]]\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            if proc is not None:
                proc.terminate()
        except Exception as e:
            try:
                self.wfile.write(f"data: [[ERROR]] {e}\n\n".encode("utf-8"))
                self.wfile.flush()
            except Exception:
                pass

    def log_message(self, fmt, *args):
        print("  " + (fmt % args))


class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    server = ThreadingServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print("=" * 60)
    print("  EDI Live Demo web server")
    print(f"  Open: {url}")
    print("  Press Ctrl+C to stop.")
    print("=" * 60)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
