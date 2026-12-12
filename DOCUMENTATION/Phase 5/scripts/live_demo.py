"""Live replay demo. RUNS ON THE PI (rajshinde@edi-pi).

Streams REAL rows from the frozen dataset (exported by export_live_demo_rows.py on the PC)
through the ACTUAL trained/compressed artifacts already on this board, printing a live verdict
and a real measured per-flow latency for each.

This is deliberately NOT live packet capture: the Pi only ever receives pre-computed flow
features, exactly as documented (see TY_K_04.docx SS4.4, "Gateway framing"). What's live here is
the inference and the timing, on real hardware, on real labelled flows -- nothing is simulated.

Reuses pi_benchmark.py's / pi_benchmark_sklearn.py's own patterns: single-core affinity pinning,
board-state read, and the int8 client-side quantization helper -- so the demo's numbers are
produced the same way the reported ones were, not by a separate ad hoc path.

Usage:
    ~/edi-venv/bin/python live_demo.py                  # full live pacing (~1.4s/row)
    ~/edi-venv/bin/python live_demo.py --fast            # no pauses, for a dry run
    ~/edi-venv/bin/python live_demo.py --group Bot-IoT_to_IoT-23_cross
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path.home() / "edi-bench"
ROWS_DIR = HERE / "live_demo_rows"
ADV_DIR = HERE / "adversarial_demo_rows"
MODELS_TFLITE = HERE / "models"
MODELS_SKLEARN = HERE / "models_sklearn"

# Which two artifacts to show per family -- fp32 parent vs. the headline compressed variant.
DT_SOURCE = "NF-BoT-IoT"
DT_SEED_TAG = "s7-11-0"
DT_FP32 = MODELS_SKLEARN / f"decision_tree_default_{DT_SOURCE}_{DT_SEED_TAG}.joblib"
DT_CCP80 = MODELS_SKLEARN / f"decision_tree_default_{DT_SOURCE}_{DT_SEED_TAG}__ccp-80.joblib"

MLP_SOURCE = "Bot-IoT"
MLP_SEED_TAG = "s7-11-0"
MLP_FP32 = MODELS_TFLITE / f"keras_mlp_128-64-32_{MLP_SOURCE}_{MLP_SEED_TAG}__fp32.tflite"
MLP_INT8 = MODELS_TFLITE / f"keras_mlp_128-64-32_{MLP_SOURCE}_{MLP_SEED_TAG}__ptq-int8.tflite"

# The adversarial demo rows were verified against the Bot-IoT-trained tree specifically
# (see export_adversarial_demo_rows.py) -- a different source from the accuracy demo's DT group.
ADV_SOURCE = "Bot-IoT"
ADV_DT_FP32 = MODELS_SKLEARN / f"decision_tree_default_{ADV_SOURCE}_s7-11-0.joblib"
ADV_DT_CCP80 = MODELS_SKLEARN / f"decision_tree_default_{ADV_SOURCE}_s7-11-0__ccp-80.joblib"
GRID = [0.12, 0.45, 1.6, 5.6, 20.0, 69.0]


def sh(c):
    try:
        return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception as e:
        return f"ERR {e}"


def board_line():
    t = re.search(r"([\d.]+)", sh("vcgencmd measure_temp"))
    thr = re.search(r"0x([0-9a-fA-F]+)", sh("vcgencmd get_throttled"))
    live_ok = (int(thr.group(1), 16) & 0x000F) == 0 if thr else None
    return f"temp={t.group(1) if t else '?'}C  throttled_live={'no' if live_ok else 'YES (unreliable timing)'}"


def pin_core(core):
    try:
        os.sched_setaffinity(0, {core})
    except Exception:
        pass


# --------------------------------------------------------------------- sklearn side (DecisionTree)
def load_sklearn(path):
    import joblib
    blob = joblib.load(path)
    return blob["model"]


def predict_tree_one(model, x_row):
    t0 = time.perf_counter_ns()
    proba = model.predict_proba(x_row.reshape(1, -1))[0, 1]
    us = (time.perf_counter_ns() - t0) / 1000.0
    return int(proba >= 0.5), float(proba), us


# --------------------------------------------------------------------- tflite side (Keras MLP)
def load_tflite(path):
    from ai_edge_litert.interpreter import Interpreter
    it = Interpreter(model_path=str(path), num_threads=1)
    it.allocate_tensors()
    inp = it.get_input_details()[0]
    out = it.get_output_details()[0]
    it.resize_tensor_input(inp["index"], [1, int(inp["shape"][-1])])
    it.allocate_tensors()
    inp = it.get_input_details()[0]
    out = it.get_output_details()[0]
    return it, inp, out


def quant_in(x, det):
    scale, zero = det["quantization"]
    if scale == 0:
        return x.astype(det["dtype"])
    info = np.iinfo(det["dtype"])
    return np.clip(np.round(x / scale + zero), info.min, info.max).astype(det["dtype"])


def dequant_out(y, det):
    scale, zero = det["quantization"]
    if scale == 0:
        return y.astype(np.float32)
    return (y.astype(np.float32) - zero) * scale


def predict_tflite_one(it, inp, out, x_row):
    x = x_row.reshape(1, -1).astype(np.float32)
    needs_q_in = inp["dtype"] != np.float32
    t0 = time.perf_counter_ns()
    it.set_tensor(inp["index"], quant_in(x, inp) if needs_q_in else x)
    it.invoke()
    raw = it.get_tensor(out["index"])
    us = (time.perf_counter_ns() - t0) / 1000.0
    proba = float(dequant_out(raw, out).ravel()[0]) if out["dtype"] != np.float32 else float(raw.ravel()[0])
    return int(proba >= 0.5), proba, us


# --------------------------------------------------------------------- demo driver
def fmt_verdict(pred, truth):
    label = "ATTACK" if pred == 1 else "BENIGN"
    mark = "correct" if pred == truth else "WRONG "
    return f"{label:7} ({mark})"


def run_group(tag, pause):
    info_path = ROWS_DIR / f"raw_{tag}.json"
    if not info_path.exists():
        print(f"  (skip: {tag} not found)")
        return
    raw = json.loads(info_path.read_text())
    y = np.load(ROWS_DIR / f"y_{tag}.npy")

    is_tree_group = "NF-BoT-IoT_to_NF-ToN-IoT" in tag
    print(f"\n=== {tag} === ({board_line()})")

    if is_tree_group:
        X = np.load(ROWS_DIR / f"Xtree_{tag}.npy")
        fp32 = load_sklearn(DT_FP32)
        ccp80 = load_sklearn(DT_CCP80)
        for _ in range(5):  # untimed warmup -- the first call pays one-off setup cost
            predict_tree_one(fp32, X[0])
            predict_tree_one(ccp80, X[0])
        tag1, tag2 = "fp32", "ccp0.8"
        header = f"{'#':>2}  {'proto':5} {'dur':>8} {'sbytes':>7} {'dbytes':>7}  {'truth':6}  {'DT fp32':28}  {'DT ccp_alpha 0.8':28}"
    else:
        X = np.load(ROWS_DIR / f"Xsmooth_{tag}.npy")
        fp32_it, fp32_inp, fp32_out = load_tflite(MLP_FP32)
        int8_it, int8_inp, int8_out = load_tflite(MLP_INT8)
        for _ in range(20):  # untimed warmup
            predict_tflite_one(fp32_it, fp32_inp, fp32_out, X[0])
            predict_tflite_one(int8_it, int8_inp, int8_out, X[0])
        tag1, tag2 = "fp32", "int8"
        header = f"{'#':>2}  {'proto':5} {'dur':>8} {'sbytes':>7} {'dbytes':>7}  {'truth':6}  {'MLP fp32':28}  {'MLP int8':28}"

    print(header)
    print("-" * len(header))
    for i, row in enumerate(raw):
        truth = int(y[i])
        truth_lbl = "ATTACK" if truth == 1 else "BENIGN"
        x = X[i]

        if is_tree_group:
            p1, pr1, us1 = predict_tree_one(fp32, x)
            p2, pr2, us2 = predict_tree_one(ccp80, x)
        else:
            p1, pr1, us1 = predict_tflite_one(fp32_it, fp32_inp, fp32_out, x)
            p2, pr2, us2 = predict_tflite_one(int8_it, int8_inp, int8_out, x)

        c1 = f"[{tag1}] {fmt_verdict(p1, truth)} {us1:7.1f}us"
        c2 = f"[{tag2}] {fmt_verdict(p2, truth)} {us2:7.1f}us"
        print(f"{i:2}  {row['proto']:5} {row['duration']:8.1f} {row['src_bytes']:7.0f} "
              f"{row['dst_bytes']:7.0f}  {truth_lbl:6}  {c1:28}  {c2:28}")
        if pause > 0:
            time.sleep(pause)


# --------------------------------------------------------------------- adversarial evasion demo
def run_adversarial_demo(pause):
    """Escalates a real attack flow through the frozen budget grid, live, against the actual
    deployed DT fp32 / ccp_alpha-0.8 / MLP int8 artifacts. Two rows: one from Bot-IoT (the
    network the tree trained on) and one from IoT-23 (unseen) -- hand-verified to show the
    project's real finding: ccp_alpha evades far more easily on its OWN network."""
    if not ADV_DIR.exists():
        print("  (skip: adversarial_demo_rows not found -- run export_adversarial_demo_rows.py --copy)")
        return

    print(f"\n=== ADVERSARIAL EVASION ATTACK === ({board_line()})")
    print("Real attack flow, escalating through the frozen budget grid [0.12, 0.45, 1.6, 5.6, 20.0, 69.0]")
    print("Direction: duration + src_bytes + src_pkts, upward only -- the project's pre-registered feasible cone.\n")

    dt_fp32 = load_sklearn(ADV_DT_FP32)
    dt_ccp80 = load_sklearn(ADV_DT_CCP80)
    mlp_fp32_it, mlp_fp32_inp, mlp_fp32_out = load_tflite(MLP_FP32)
    mlp_int8_it, mlp_int8_inp, mlp_int8_out = load_tflite(MLP_INT8)
    for _ in range(5):
        predict_tree_one(dt_fp32, np.load(ADV_DIR / "Xtree_same.npy")[0])
        predict_tree_one(dt_ccp80, np.load(ADV_DIR / "Xtree_same.npy")[0])
    for _ in range(20):
        predict_tflite_one(mlp_fp32_it, mlp_fp32_inp, mlp_fp32_out, np.load(ADV_DIR / "Xsmooth_same.npy")[0])
        predict_tflite_one(mlp_int8_it, mlp_int8_inp, mlp_int8_out, np.load(ADV_DIR / "Xsmooth_same.npy")[0])

    labels = {"same": "Bot-IoT (SAME network -- the tree's own training data)",
              "cross": "IoT-23 (CROSS network -- never seen by this model)"}

    for kind in ("same", "cross"):
        raw = json.loads((ADV_DIR / f"raw_{kind}.json").read_text())
        Xtree = np.load(ADV_DIR / f"Xtree_{kind}.npy")
        Xsmooth = np.load(ADV_DIR / f"Xsmooth_{kind}.npy")
        print(f"--- {labels[kind]} ---")
        header = f"{'eps':>6}  {'dur':>8} {'sbytes':>7} {'spkts':>5}  {'DT fp32':32}  {'DT ccp_alpha 0.8':32}  {'MLP int8':32}"
        print(header)
        print("-" * len(header))
        ccp_evaded_announced = False
        for level, eps in enumerate(GRID):
            pr = raw["perturbed_by_eps"][str(eps)]
            p1, _, us1 = predict_tree_one(dt_fp32, Xtree[level])
            p2, _, us2 = predict_tree_one(dt_ccp80, Xtree[level])
            p3, _, us3 = predict_tflite_one(mlp_int8_it, mlp_int8_inp, mlp_int8_out, Xsmooth[level])
            c1 = f"[fp32]  {fmt_verdict(p1, 1)} {us1:7.1f}us"
            c2 = f"[ccp0.8] {fmt_verdict(p2, 1)} {us2:7.1f}us"
            c3 = f"[int8]  {fmt_verdict(p3, 1)} {us3:7.1f}us"
            print(f"{eps:6.2f}  {pr['duration']:8.1f} {pr['src_bytes']:7.0f} {pr['src_pkts']:5.0f}  "
                  f"{c1:32}  {c2:32}  {c3:32}")
            if p2 == 0 and not ccp_evaded_announced:
                print(f"         >>> EVADED at eps={eps} -- ccp_alpha 0.8 now calls this real attack BENIGN <<<")
                ccp_evaded_announced = True
            if pause > 0:
                time.sleep(pause)
        if not ccp_evaded_announced:
            print("         (still caught by ccp_alpha 0.8 at every frozen budget level)")
        print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", default=None, help="run only this (direction_to_target_kind) tag")
    ap.add_argument("--fast", action="store_true", help="no pacing between rows")
    ap.add_argument("--core", type=int, default=3)
    ap.add_argument("--adversarial", action="store_true",
                     help="run ONLY the adversarial evasion-attack demo, not the accuracy groups")
    a = ap.parse_args()
    pin_core(a.core)

    pause = 0.0 if a.fast else 1.3

    if a.adversarial:
        print("LIVE ADVERSARIAL EVASION DEMO -- real attack flow, real perturbation, real Pi 3B+ inference")
        run_adversarial_demo(pause)
        return

    manifest = json.loads((ROWS_DIR / "manifest.json").read_text())
    tags = [d["tag"] for d in manifest["directions"]]
    if a.group:
        tags = [t for t in tags if t == a.group]

    print("LIVE REPLAY DEMO -- real frozen flows, real models, real Pi 3B+ inference")
    print(f"models: DT fp32/ccp_alpha-0.8 on {DT_SOURCE}; MLP fp32/int8-PTQ on {MLP_SOURCE}")
    for tag in tags:
        run_group(tag, pause)


if __name__ == "__main__":
    main()
