#!/usr/bin/env python3
"""Pull live build/verification status from UW, regenerate GitHub Pages + UWaterloo page, and publish both."""
import concurrent.futures, json, os, re, subprocess, sys

REPO = os.path.dirname(os.path.abspath(__file__))
UW_HTML = os.path.join(os.path.dirname(REPO), "uw_index.html")

HOSTS = ["server", "server", "server", "server", "server"]

def ssh_host(host, cmd):
    return subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
         "-J", "mrubinst@login.math.uwaterloo.ca", f"mrubinst@{host}", cmd],
        text=True, timeout=25
    )

def combined_built_count():
    def list_oleans(h):
        try:
            out = ssh_host(h, "cd /tmp/mrubinst_oaibsd/w/.lake/build/lib/lean 2>/dev/null && find . -name '*.olean' || true")
            return set(l.strip() for l in out.splitlines() if l.strip())
        except Exception:
            return set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(HOSTS)) as ex:
        sets = list(ex.map(list_oleans, HOSTS))
    union = set()
    for s in sets:
        union |= s
    return len(union), [len(s) for s in sets]

def render_uw_html(status_bold, status_detail):
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-BBZLP8W7ZG"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());

  gtag('config', 'G-BBZLP8W7ZG');
</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>OpenAI's proof of the strong Birch and Swinnerton-Dyer conjecture</title>
<style>
 body {{ max-width: 42em; margin: 3em auto; padding: 0 1em; font-family: Georgia, "Times New Roman", serif; line-height: 1.55; color: #222; background: #fff; }}
 h1 {{ font-size: 1.45em; font-weight: normal; }}
 h2 {{ font-size: 1.1em; font-weight: normal; margin-top: 2em; }}
 .note {{ border: 1px solid #999; padding: 0.8em 1em; background: #f7f7f4; }}
 li {{ margin: 0.6em 0; }}
 a.home {{ position: absolute; top: 1em; left: 1em; text-decoration: none; font-size: 1.1em; }}
 a.home:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
<a class="home" href="../index.html" title="Michael Rubinstein's home page">&larr; Home</a>
<h1>OpenAI's proof of the strong Birch and Swinnerton-Dyer conjecture</h1>
<p class="note">On 27 December 2026 (07:10 UTC) OpenAI released eight manuscripts (dated 25 December 2026)
together with a Lean 4 formalization in its repository
<a href="https://github.com/openai/math">github.com/openai/math</a>
(<a href="https://github.com/openai/math/blob/main/lean/docs/387.md">family 387</a>).
The results claimed include the strong Birch and Swinnerton-Dyer conjecture for abelian varieties over number
fields and for elliptic curves over <b>Q</b> (both for a global minimal Weierstrass equation and in the Formal
Conjectures formulation), the Riemann hypothesis for elliptic curves over <b>Q</b>, equality of analytic ranks
for conjugate weight-two eigenforms, the equivariant BSD rank formula for Artin twists, Sato&ndash;Tate
equidistribution, &ell;-independence of connected monodromy groups, realization of prescribed <i>p</i>-primary
Tate&ndash;Shafarevich groups, and Kato's cyclotomic length formula. This page links to my independent
<a href="#check">check of the formal proof</a>.<br>&mdash; <a href="../index.html">Michael Rubinstein</a></p>

<h2 id="check">Checking the formal proof</h2>
<p><a href="https://mrubinst.github.io/openai-bsd-lean-check/">mrubinst.github.io/openai-bsd-lean-check</a>
(scripts and logs: <a href="https://github.com/mrubinst/openai-bsd-lean-check">github.com/mrubinst/openai-bsd-lean-check</a>)</p>
<p>That page records an independent check run on University of Waterloo Math Faculty compute servers, starting
from the public repository (commit <code>0364b3e0</code>). It lists the eleven Comparator challenge statements
shipped in family 387, explains which part of the repository they depend on (18,108 files, 3,580,522 lines,
resting only on Mathlib and Lean), and reports each machine check with its status and output: a full compile,
the list of axioms each theorem depends on, a replay of every module through Lean's kernel
(<code>leanchecker</code>), the Comparator tool on all eleven challenge configurations, and independently written
proof checkers (<code>nanoda</code>, <code>con-ron</code>, <code>con-leche</code>, Lean's kernel, the paranoid
build of Lean's kernel, and <code>lean4lean</code> for Lean 4.34).</p>
<p><b>{status_bold}</b> {status_detail}</p>
<p>These checks test whether the Lean statements follow from Lean's three standard axioms. Reading the
definitions in the challenge files to confirm they match the intended mathematical objects is a separate
human task.</p>
<script defer src="https://www.math.uwaterloo.ca/~mrubinst/vl/t.js"></script>
</body>
</html>
'''

def main():
    push = "--no-push" not in sys.argv
    info = ssh_host("server", r'''
echo "updated=$(date -u '+%Y-%m-%d %H:%M UTC')"
echo "primary_built=$(find /tmp/mrubinst_oaibsd/w/.lake/build/lib/lean -name '*.olean' 2>/dev/null | wc -l)"
echo "total=$(wc -l < ~/oaibsd/bsd.modules)"
echo "lean_procs=$(pgrep -c -x lean 2>/dev/null || echo 0)"
echo "mem_avail_gb=$(awk '/MemAvailable:/{printf "%d", $2/1024/1024}' /proc/meminfo)"
echo "build_done=$( [ -f ~/oaibsd/build.done ] && cat ~/oaibsd/build.rc || echo running )"
echo "replay_ok=$(cat ~/oaibsd/replay/ok.* 2>/dev/null | wc -l)"
echo "replay_bad=$(cat ~/oaibsd/replay/bad.* 2>/dev/null | wc -l)"
echo "cmp_done=$(ls ~/oaibsd/comparator/*.done 2>/dev/null | wc -l)"
echo "cmp_ok=$(grep -lx 0 ~/oaibsd/comparator/*.rc 2>/dev/null | wc -l)"
echo "kernels_status=$(for k in nanoda conron conleche lean paranoid lean4lean34; do [ -f ~/oaibsd/kernels/$k.status ] && printf '%s:%s ' "$k" "$(tr ' ' '_' < ~/oaibsd/kernels/$k.status)"; done)"
echo "--- stages"
cat ~/oaibsd/STAGES
''')
    built_union, per_node = combined_built_count()
    info = f"built={built_union}\n" + re.sub(r'\bcpu\d+\b', 'server', info)
    with open(os.path.join(REPO, "remote.txt"), "w") as f:
        f.write(info)

    kv = {}
    for line in info.splitlines():
        if line == "--- stages":
            break
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip()
    print("Remote status:", kv)

    st_path = os.path.join(REPO, "state.json")
    S = json.load(open(st_path))
    built = int(kv.get("built", 0))
    total = int(kv.get("total", 18108))
    updated = kv.get("updated", "?")
    pct_val = 100.0 * built / max(1, total)

    uw_bold = None
    uw_detail = None

    if kv.get("build_done") == "running":
        S["pct"] = "build"
        S["progress_label"] = f"Stage 1 (Compilation): {built:,} / {total:,} unique modules built across 5 servers"
        S["checklist"][3]["status"] = "done"
        S["checklist"][3]["how"] = (
            'Lean <code>v4.34.1</code> from the official release server. Mathlib at pinned commit '
            '<span class="mono">d13f23b7</span> from <code>leanprover-community/mathlib4</code>; '
            'prebuilt cache downloaded and all eight inherited dependency revisions verified EQUAL to Mathlib\'s own manifest.'
        )
        S["checklist"][5]["status"] = "run"
        S["checklist"][5]["how"] = (
            f'Compiling in parallel across five university compute servers: '
            f'<strong>{built:,} / {total:,}</strong> unique modules built ({pct_val:.1f}%).'
        )
        S["where"] = (
            f'Compiling all {total:,} modules in parallel across five university compute servers: '
            f'<strong>{built:,} / {total:,} ({pct_val:.1f}%)</strong> unique modules built so far. '
            'Once compilation finishes, we will run <code>#print axioms</code>, distribute <code>leanchecker</code> replay '
            'and all 11 <code>comparator</code> runs in parallel, and verify the exported proofs with all independent kernels '
            '(<code>nanoda</code>, <code>con-ron</code>, <code>con-leche</code>, Lean kernel, paranoid Lean kernel, and <code>lean4lean</code> for v4.34).'
        )
        S["note"] = (
            f'Compilation running across 5 servers: {built:,}/{total:,} unique modules ({pct_val:.1f}%). Last update {{{{updated}}}}.'
        )
        json.dump(S, open(st_path, "w"), indent=2)
        uw_bold = f"Status ({updated}): compiling ({built:,} / {total:,} modules, {pct_val:.1f}%)."
        uw_detail = (
            "Repository cloned (commit <code>0364b3e0</code>), import closure computed (18,108 modules, "
            "longest chain 390), static scan completed with no unexpected axioms or kernel bypasses, and Mathlib "
            "prebuilt cache verified. Compilation is running across University of Waterloo compute servers. "
            "See the live status page above for full logs."
        )

    subprocess.check_call(["python3", os.path.join(REPO, "gen.py")])

    if push:
        subprocess.run(["git", "-C", REPO, "add", "remote.txt", "state.json", "index.html"], check=True)
        r = subprocess.run(["git", "-C", REPO, "diff", "--cached", "--quiet"])
        if r.returncode != 0:
            subprocess.check_call(["git", "-C", REPO, "commit", "-m", f"Live status update ({built}/{total} modules built)"])
            subprocess.check_call(["git", "-C", REPO, "push"])
        if uw_bold is not None:
            open(UW_HTML, "w").write(render_uw_html(uw_bold, uw_detail))
            subprocess.check_call([
                "scp", "-q", "-o", "BatchMode=yes", UW_HTML,
                "mrubinst@login.math.uwaterloo.ca:~/public_html/openai_bsd/index.html"
            ])
            print("Updated UWaterloo page.")

if __name__ == "__main__":
    main()
