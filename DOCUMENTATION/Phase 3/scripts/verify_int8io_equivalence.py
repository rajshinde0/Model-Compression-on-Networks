"""One-off: does ptq_int8_io (int8 input/output) agree with its float-I/O sibling ptq_int8?

Phase 3 excluded int8_io and ATTRIBUTED its accuracy to the float-I/O sibling. Phase 4 will
benchmark the int8_io artifact. If they disagree, Phase 4 would pair latency measured on one
artifact with accuracy measured on another. This checks the attribution.
"""
import os
os.environ['TF_USE_LEGACY_KERAS'] = '1'
import sys, json
from pathlib import Path
import numpy as np
import tensorflow as tf

ROOT = Path(r"G:\Rajwardhan Shinde\VIT\TY\Sem 5\EDI")
sys.path.insert(0, str(ROOT / "DOCUMENTATION/Phase 1/scripts"))
sys.path.insert(0, str(ROOT / "DOCUMENTATION/Phase 2/scripts"))
import harness as h
import compression_sweep as cs
from mde_pilot import TFLiteAdapter

ZOO = ROOT / "DOCUMENTATION/Phase 2/models"


class Int8IOAdapter:
    """Quantizes input and dequantizes output using the graph's own scale/zero_point."""
    def __init__(self, b):
        self.b = b
    def predict(self, X, verbose=0):
        X = np.asarray(X, dtype=np.float32)
        it = tf.lite.Interpreter(model_content=self.b)
        inp, outd = it.get_input_details()[0], it.get_output_details()[0]
        it.resize_tensor_input(inp['index'], list(X.shape)); it.allocate_tensors()
        s, z = inp['quantization']
        q = np.clip(np.round(X / s + z), np.iinfo(inp['dtype']).min,
                    np.iinfo(inp['dtype']).max).astype(inp['dtype'])
        it.set_tensor(inp['index'], q); it.invoke()
        raw = it.get_tensor(outd['index']).astype(np.float32)
        so, zo = outd['quantization']
        return ((raw - zo) * so).reshape(-1, 1)


def tm_for(path, adapter, src, seed, arch='128,64,32', cfg='mlp'):
    ctx = cs.load_mlp_context(src, seed, cfg)
    return h.TrainedModel(family='keras_mlp', source=src, architecture=arch,
                          seeds={'sample': 7, 'split': 11, 'model': seed},
                          base_model_id=path.stem, n_params=0,
                          model=adapter(path.read_bytes()), prep_fn=h.smoothfeat,
                          scaler=ctx['scaler'], calib_threshold=0.5,
                          data_version='v2.1-2026-09-06')

CASES = [('Bot-IoT', 'IoT-23', 0), ('Bot-IoT', 'TON_IoT', 0), ('NF-BoT-IoT', 'NF-ToN-IoT', 3)]
out = []
for src, tgt, seed in CASES:
    stem = f"keras_mlp_128-64-32_{src}_s7-11-{seed}"
    pf = ZOO / f"{stem}__ptq-int8.tflite"
    pi = ZOO / f"{stem}__ptq-int8-io.tflite"
    if not (pf.exists() and pi.exists()):
        print(f"SKIP {src}->{tgt} seed {seed}: missing {pf.name if not pf.exists() else pi.name}")
        continue
    a = h.evaluate(tm_for(pf, TFLiteAdapter, src, seed), tgt)
    b = h.evaluate(tm_for(pi, Int8IOAdapter, src, seed), tgt)
    row = dict(direction=f"{src}->{tgt}", seed=seed,
               f1_float_io=a['macro_f1_at_0.5'], f1_int8_io=b['macro_f1_at_0.5'],
               roc_float_io=a['roc_auc'], roc_int8_io=b['roc_auc'])
    row['d_f1'] = row['f1_int8_io'] - row['f1_float_io']
    row['d_roc'] = row['roc_int8_io'] - row['roc_float_io']
    out.append(row)
    print(f"{row['direction']:24} seed {seed} | F1 {row['f1_float_io']:.6f} -> {row['f1_int8_io']:.6f} "
          f"(d={row['d_f1']:+.6f}) | ROC {row['roc_float_io']:.6f} -> {row['roc_int8_io']:.6f} "
          f"(d={row['d_roc']:+.6f})")

if out:
    worst_f1 = max(abs(r['d_f1']) for r in out)
    worst_roc = max(abs(r['d_roc']) for r in out)
    print(f"\nmax |dF1| = {worst_f1:.6f} | max |dROC| = {worst_roc:.6f}")
    print("VERDICT:", "EQUIVALENT (attribution valid)" if worst_f1 < 1e-4 and worst_roc < 1e-4
          else "NOT EQUIVALENT — Phase 3 attribution needs revisiting")
    json.dump(out, open(Path(__file__).parent / 'results_int8io_equivalence.json', 'w'), indent=1)
