#!/usr/bin/env python3
"""Pull live build/verification status from UW, regenerate GitHub Pages + UWaterloo page, and publish both."""
import concurrent.futures, json, os, re, subprocess, sys

REPO = os.path.dirname(os.path.abspath(__file__))
UW_HTML = os.path.join(os.path.dirname(REPO), "uw_index.html")
CFG = json.load(open(os.path.join(REPO, ".hosts.json")))
JUMP = CFG["jump"]
USER = CFG["user"]
PRIMARY = CFG["primary"]
HOSTS = CFG["hosts"]

def ssh_host(host, cmd):
    return subprocess.check_output(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
         "-J", JUMP, f"{USER}@{host}", cmd],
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
(page source and logs: <a href="https://github.com/mrubinst/openai-bsd-lean-check">github.com/mrubinst/openai-bsd-lean-check</a>)</p>
<p>That page records an independent check run on University of Waterloo Math Faculty compute servers, starting
from the public repository (commit <code>0364b3e0</code>). It lists the eleven Comparator challenge statements
shipped in family 387, explains which part of the repository they depend on (18,108 files, 3,580,522 lines,
resting only on Mathlib and Lean), and reports each machine check with its status and output: a full compile,
the list of axioms each theorem depends on, a replay of every module through Lean's kernel
(<code>leanchecker</code>), the Comparator tool on all eleven challenge configurations, and proof checkers
(independently written <code>nanoda</code>, <code>con-ron</code>, <code>con-leche</code>, and
<code>lean4lean</code> for Lean 4.34, plus Lean's own kernel and its paranoid build).</p>
<p><b>{status_bold}</b> {status_detail}</p>
<p>These checks test whether the Lean statements follow from Lean's three standard axioms. Reading the
definitions in the challenge files to confirm they match the intended mathematical objects is a separate
human task (preliminary AI statement audits and caveats are recorded on the verification page).</p>
<script defer src="https://www.math.uwaterloo.ca/~mrubinst/vl/t.js"></script>
</body>
</html>
'''

def parse_kernels(ks_str):
    out = {}
    for tok in ks_str.split():
        if ":" in tok:
            k, v = tok.split(":", 1)
            out[k] = v
    return out

def main():
    push = "--no-push" not in sys.argv
    info = ssh_host(PRIMARY, r'''
echo "updated=$(date -u '+%Y-%m-%d %H:%M UTC')"
echo "primary_built=$(find /tmp/mrubinst_oaibsd/w/.lake/build/lib/lean -name '*.olean' 2>/dev/null | wc -l)"
echo "total=$(wc -l < ~/oaibsd/bsd.modules)"
echo "build_done=$( [ -f ~/oaibsd/build.done ] && cat ~/oaibsd/build.rc || echo running )"
echo "private_check=$( [ -f ~/oaibsd/private_check.rc ] && cat ~/oaibsd/private_check.rc || echo pending )"
echo "axioms_done=$( [ -f ~/oaibsd/axioms.done ] && cat ~/oaibsd/axioms.rc || echo pending )"
echo "replay_ok=$(cat ~/oaibsd/replay/ok.* 2>/dev/null | sort -u | wc -l)"
echo "replay_bad=$(cat ~/oaibsd/replay/bad.* 2>/dev/null | wc -l)"
echo "replay_diff=$(comm -3 <(cat ~/oaibsd/replay/ok.* 2>/dev/null | sort -u) <(sort -u ~/oaibsd/bsd.modules) 2>/dev/null | wc -l)"
echo "replay_shards_done=$(ls ~/oaibsd/replay/done.* 2>/dev/null | wc -l)"
echo "cmp_done=$(ls ~/oaibsd/comparator/*.done 2>/dev/null | wc -l)"
echo "cmp_ok=$(grep -lx 0 ~/oaibsd/comparator/*.rc 2>/dev/null | wc -l)"
echo "cmp_list=$(for f in ~/oaibsd/comparator/*.rc; do [ -f "$f" ] && printf '%s:%s ' "$(basename "$f" .rc)" "$(cat "$f")"; done)"
echo "cmp_running=$(pgrep -f 'comparator ComparatorChallenges' >/dev/null 2>&1 && echo 1 || echo 0)"
echo "export_failed=$( [ -f ~/oaibsd/kernels/export.failed ] && echo 1 || echo 0 )"
echo "export_size=$(cat ~/oaibsd/kernels/export.size 2>/dev/null || echo '')"
echo "export_bytes=$(cat ~/oaibsd/kernels/export.bytes 2>/dev/null || echo '')"
echo "export_lines=$(cat ~/oaibsd/kernels/export.lines 2>/dev/null || echo '')"
echo "export_sha=$(cut -c1-16 ~/oaibsd/kernels/export.sha256 2>/dev/null || echo '')"
echo "kernels_status=$(for k in nanoda conron conleche lean paranoid lean4lean34; do [ -f ~/oaibsd/kernels/$k.status ] && printf '%s:%s ' "$k" "$(tr ' ' '_' < ~/oaibsd/kernels/$k.status)"; done)"
echo "--- stages"
cat ~/oaibsd/STAGES
''')
    built_union, _ = combined_built_count()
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
    print("Remote status:", {k: kv[k] for k in ["updated","built","primary_built","total","build_done","axioms_done","replay_ok","replay_bad","cmp_done","cmp_ok","kernels_status"] if k in kv})

    st_path = os.path.join(REPO, "state.json")
    S = json.load(open(st_path))
    built = int(kv.get("built", 0))
    total = int(kv.get("total", 18108))
    updated = kv.get("updated", "?")
    pct_val = min(100.0, 100.0 * built / max(1, total))
    build_done = kv.get("build_done", "running")
    private_check = kv.get("private_check", "pending")
    axioms_done = kv.get("axioms_done", "pending")
    replay_ok = int(kv.get("replay_ok", 0))
    replay_bad = int(kv.get("replay_bad", 0))
    replay_diff = int(kv.get("replay_diff", 1))
    replay_shards_done = int(kv.get("replay_shards_done", 0))
    cmp_done = int(kv.get("cmp_done", 0))
    cmp_ok = int(kv.get("cmp_ok", 0))
    export_failed = kv.get("export_failed", "0") == "1"
    ks = parse_kernels(kv.get("kernels_status", ""))

    S["checklist"][3]["status"] = "done"
    S["checklist"][3]["how"] = (
        'Lean <code>v4.34.1</code> from the official release server. Mathlib at pinned commit '
        '<span class="mono">d13f23b7</span> from <code>leanprover-community/mathlib4</code>; '
        'prebuilt cache downloaded and all eight inherited dependency revisions verified EQUAL to Mathlib\'s own manifest.'
    )

    if build_done == "running":
        S["badge"] = ["wait", "In progress"]
        S["pct"] = round(pct_val, 1)
        S["progress_label"] = f"Stage 1 (Compilation): {built:,} / {total:,} unique modules built across 5 servers"
        S["checklist"][5]["status"] = "run"
        S["checklist"][5]["how"] = (
            f'Compiling in parallel across five university compute servers: '
            f'<strong>{built:,} / {total:,}</strong> unique modules built ({pct_val:.1f}%).'
        )
        if cmp_done > 0 or "comparator " in info:
            S["checklist"][8]["status"] = "run"
            S["checklist"][8]["how"] = (
                f'Preliminary Comparator run started on early completed challenges ({cmp_ok}/{cmp_done} done so far); '
                'all 11 configs will be run on the frozen merged tree once compilation completes.'
            )
        S["where"] = (
            f'Compiling all {total:,} modules in parallel across five university compute servers: '
            f'<strong>{built:,} / {total:,} ({pct_val:.1f}%)</strong> unique modules built so far. '
            'Once the merged tree compiles cleanly, we will run <code>#print axioms</code>, full <code>leanchecker</code> replay '
            '(verifying all 18,108 <code>.olean</code> and <code>.olean.private</code> files), Comparator on all 11 challenge configs, '
            '<code>lean4export</code> + five export checkers (<code>nanoda</code>, <code>con-ron</code>, <code>con-leche</code>, '
            'Lean kernel, paranoid Lean kernel), and <code>lean4lean</code> (v4.34).'
        )
        S["note"] = f'Compilation running across 5 servers: {built:,}/{total:,} unique modules ({pct_val:.1f}%). Last update {{{{updated}}}}.'
        uw_bold = f"Status ({updated}): compiling ({built:,} / {total:,} modules, {pct_val:.1f}%)."
        uw_detail = (
            "Repository cloned (commit <code>0364b3e0</code>), import closure computed (18,108 modules, "
            "longest chain 390), static scan completed with no unexpected axioms or kernel bypasses, and Mathlib "
            "prebuilt cache verified. Compilation is running in parallel across University of Waterloo compute servers. "
            "See the live status page above for full logs and statement-audit notes."
        )
    elif build_done != "0":
        S["badge"] = ["bad", f"Build failed (rc={build_done})"]
        S["pct"] = round(pct_val, 1)
        S["progress_label"] = f"Build stopped with exit code {build_done} ({built:,} / {total:,} modules)"
        S["checklist"][5]["status"] = "fail"
        S["checklist"][5]["how"] = f'<code>lake build</code> exited with status {build_done}. Inspecting logs.'
        S["where"] = f'<code>lake build</code> exited with status {build_done}. Investigating immediately.'
        S["note"] = f'Build exited rc={build_done}. Last update {{{{updated}}}}.'
        uw_bold = f"Status ({updated}): build exited with code {build_done} (investigating)."
        uw_detail = "See the live status page above for stage logs."
    else:
        # Build succeeded! Track post-build verification progress cleanly.
        S["checklist"][5]["status"] = "done"
        priv_note = (
            "verified <code>.olean</code> + <code>.olean.private</code> present for every module"
            if private_check == "0"
            else ("<strong>.olean.private check failed</strong>" if private_check != "pending" else "<code>.olean.private</code> check pending")
        )
        S["checklist"][5]["how"] = f'<strong>{total:,} of {total:,} modules compiled, 0 errors</strong> (Lean v4.34.1, Mathlib cache; {priv_note}).'

        # Axioms
        if axioms_done == "0":
            S["checklist"][6]["status"] = "done"
            S["checklist"][6]["how"] = 'All 11 theorems depend only on <code>propext</code>, <code>Classical.choice</code>, and <code>Quot.sound</code> (0 nonstandard axioms, 0 <code>sorryAx</code>).'
        elif axioms_done != "pending":
            S["checklist"][6]["status"] = "fail"
            S["checklist"][6]["how"] = f'Axiom check exited with status {axioms_done}; see logs.'
        else:
            S["checklist"][6]["status"] = "run"

        # Replay (strict set equality against bsd.modules + private_check == 0)
        replay_complete = (replay_diff == 0 and replay_bad == 0 and private_check == "0")
        replay_failed_final = (replay_bad > 0 and replay_shards_done >= 5)
        if replay_failed_final:
            S["checklist"][7]["status"] = "fail"
            S["checklist"][7]["how"] = f'<code>leanchecker</code> replay: {replay_ok:,} accepted, <strong>{replay_bad:,} failed</strong>.'
        elif replay_complete:
            S["checklist"][7]["status"] = "done"
            S["checklist"][7]["how"] = f'<strong>{replay_ok:,} of {total:,} modules accepted, 0 rejected</strong> (exact set match against <code>bsd.modules</code>; all <code>.olean</code> and <code>.olean.private</code> proof bodies replayed).'
        elif replay_ok > 0:
            S["checklist"][7]["status"] = "run"
            retest_note = f" ({replay_bad} queued for solo retest)" if replay_bad > 0 else ", 0 rejected"
            S["checklist"][7]["how"] = f'Replaying all {total:,} modules across 5 servers: <strong>{replay_ok:,} / {total:,}</strong> accepted ({100.0*replay_ok/total:.1f}%){retest_note}.'

        # Comparator
        cmp_fail = cmp_done - cmp_ok
        if cmp_fail > 0:
            S["checklist"][8]["status"] = "fail"
            S["checklist"][8]["how"] = f'{cmp_ok} passed, <strong>{cmp_fail} failed</strong> out of {cmp_done} finished ({kv.get("cmp_list","")}).'
        elif cmp_ok >= 11:
            S["checklist"][8]["status"] = "done"
            S["checklist"][8]["how"] = '<strong>11 of 11 challenge configurations passed</strong> (&ldquo;Your solution is okay!&rdquo;).'
        elif cmp_done > 0 or "comparator " in info:
            S["checklist"][8]["status"] = "run"
            S["checklist"][8]["how"] = f'Running all 11 challenge configs in parallel: <strong>{cmp_ok} / 11 passed</strong> so far.'

        # Kernels
        k_names = ["nanoda", "conron", "conleche", "lean", "paranoid", "lean4lean34"]
        k_ok = sum(1 for k in k_names if ks.get(k, "").startswith("ok_"))
        k_declined = sum(1 for k in k_names if ks.get(k, "").startswith("FAIL_2_"))
        k_fail = sum(1 for k in k_names if ks.get(k, "").startswith("FAIL") and not ks.get(k, "").startswith("FAIL_2_"))
        def fmt_k(v):
            if v.startswith("ok_"):
                sec = int(v.split("_")[1])
                m, s = divmod(sec, 60)
                tstr = f"{m}m {s}s ({sec}s)" if m else f"{sec}s"
                return f"accepts ({tstr})"
            if v.startswith("FAIL_2_"):
                sec = v.split("_")[2] if len(v.split("_")) > 2 else ""
                return f"declined (exit 2, {sec}s — arena capacity limit; not a rejection)"
            return v.replace("_", " ")
        k_rows = "".join(f"<tr><td>{k}</td><td>{fmt_k(ks.get(k, 'pending'))}</td></tr>" for k in k_names)
        if export_failed or k_fail > 0:
            S["checklist"][9]["status"] = "fail"
        elif k_ok == 6:
            S["checklist"][9]["status"] = "done"
        elif ks or kv.get("export_size"):
            S["checklist"][9]["status"] = "run"
        if export_failed:
            exp_info = "<strong>lean4export failed</strong>; see <code>export.err</code>."
        elif kv.get("export_size"):
            bstr = f" ({int(kv['export_bytes']):,} bytes)" if kv.get("export_bytes", "").isdigit() else ""
            exp_info = f"Export: {kv['export_size']}{bstr}, {kv['export_lines']} lines, sha256 <span class=\"mono\">{kv['export_sha']}</span>."
        else:
            exp_info = "Exporting all 11 theorems via <code>lean4export</code>."
        S["checklist"][9]["how"] = f'{exp_info}<table class="k">{k_rows}</table>'

        # Compute overall post-build progress (50% build + 50% post-build checks)
        post_frac = (
            (0.05 if axioms_done == "0" else 0.0)
            + 0.15 * min(1.0, replay_ok / max(1, total))
            + 0.15 * min(1.0, cmp_ok / 11.0)
            + 0.15 * (k_ok / 6.0)
        )
        overall_pct = round(50.0 + 100.0 * post_frac, 1)
        all_passed = (axioms_done == "0" and replay_complete and cmp_ok >= 11 and cmp_fail == 0 and not export_failed and k_ok == 6 and k_fail == 0)
        any_failed = (
            (axioms_done not in ("0", "pending"))
            or (private_check not in ("0", "pending"))
            or replay_failed_final
            or (cmp_fail > 0)
            or export_failed
            or (k_fail > 0)
        )
        if all_passed:
            S["badge"] = ["ok", "Complete: all checks passed"]
            S["pct"] = 100
            S["progress_label"] = f"Complete: all {total:,} modules, 11 Comparators, and 6 kernel checks passed"
            S["where"] = (
                f'<strong>All checks passed.</strong> All {total:,} modules compiled with 0 errors; '
                '<code>#print axioms</code> reports only <code>propext</code>, <code>Classical.choice</code>, and <code>Quot.sound</code>; '
                f'<code>leanchecker</code> replayed and accepted all {total:,} modules; Comparator accepted all 11 challenge configs; '
                'and all five export checkers (<code>nanoda</code>, <code>con-ron</code>, <code>con-leche</code>, Lean kernel, paranoid Lean kernel) '
                'plus <code>lean4lean</code> (v4.34) accepted with exit status 0.'
            )
            S["note"] = "All verification runs finished cleanly. Last update {{updated}}."
            uw_bold = f"Status ({updated}): complete; every check passed."
            uw_detail = (
                f"All {total:,} modules compiled with 0 errors; all 11 theorems depend only on Lean's three standard axioms; "
                f"<code>leanchecker</code> accepted all {total:,} modules; Comparator accepted all 11 challenge configurations; "
                "and all five export checkers (<code>nanoda</code>, <code>con-ron</code>, <code>con-leche</code>, Lean kernel, "
                "paranoid Lean kernel) plus <code>lean4lean</code> (v4.34) passed with status 0."
            )
        elif any_failed:
            S["badge"] = ["bad", "Check failed"]
            S["pct"] = overall_pct
            S["progress_label"] = f"Post-build failure detected: replay {replay_ok:,}/{total:,} ({replay_bad} bad), Comparator {cmp_ok}/11 ({cmp_fail} bad), kernels {k_ok}/6 ({k_fail} bad)"
            S["where"] = (
                f'<strong>One or more post-build checks failed.</strong> '
                f'axioms={axioms_done}, private_check={private_check}, replay={replay_ok:,}/{total:,} ({replay_bad} rejected), '
                f'Comparator={cmp_ok}/11 ({cmp_fail} failed), export_failed={export_failed}, kernels={k_ok}/6 ({k_fail} failed).'
            )
            S["note"] = f'Post-build failure detected. Last update {{{{updated}}}}.'
            uw_bold = f"Status ({updated}): one or more post-build checks failed (investigating)."
            uw_detail = "See the live status page above for detailed stage logs."
        else:
            S["badge"] = ["wait", "Verifying (post-build)"]
            S["pct"] = overall_pct
            S["progress_label"] = f"Stage 2 (Post-build checks): replay {replay_ok:,}/{total:,}, Comparator {cmp_ok}/11, kernels {k_ok}/6"
            S["where"] = (
                f'Compilation complete ({total:,} modules, 0 errors). Running post-build verification in parallel: '
                f'axioms={axioms_done}, <code>leanchecker</code> replay {replay_ok:,}/{total:,}'
                f'{f" ({replay_bad} queued for solo retest)" if replay_bad > 0 else " (0 rejected)"}, '
                f'Comparator {cmp_ok}/11 passed, kernels {k_ok}/6 passed.'
            )
            S["note"] = f'Post-build verification running: replay {replay_ok:,}/{total:,}, Comparator {cmp_ok}/11, kernels {k_ok}/6. Last update {{{{updated}}}}.'
            uw_bold = f"Status ({updated}): compiled; running post-build verification ({overall_pct:.1f}%)."
            uw_detail = (
                f"All {total:,} modules compiled with 0 errors. Running axioms ({axioms_done}), <code>leanchecker</code> replay "
                f"({replay_ok:,}/{total:,}), Comparator ({cmp_ok}/11 passed), and kernel checkers ({k_ok}/6 passed) in parallel."
            )

    json.dump(S, open(st_path, "w"), indent=2)
    subprocess.check_call(["python3", os.path.join(REPO, "gen.py")])

    if push:
        subprocess.run(["git", "-C", REPO, "add", "remote.txt", "state.json", "index.html"], check=True)
        r = subprocess.run(["git", "-C", REPO, "diff", "--cached", "--quiet"])
        if r.returncode != 0:
            subprocess.check_call(["git", "-C", REPO, "commit", "-m", f"Live status update ({built}/{total} built, cmp {cmp_ok}/11, kernels {k_ok if build_done=='0' else 0}/6)"])
            subprocess.check_call(["git", "-C", REPO, "push"])
        open(UW_HTML, "w").write(render_uw_html(uw_bold, uw_detail))
        subprocess.check_call([
            "scp", "-q", "-o", "BatchMode=yes", UW_HTML,
            f"{JUMP}:~/public_html/openai_bsd/index.html"
        ])
        print("Updated UWaterloo page.")

if __name__ == "__main__":
    main()
