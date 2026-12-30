"""Builds the new int8 calibration recipe into a work copy. Every replacement must match exactly once."""
import sys,json
D=f'/tmp/ed/{sys.argv[1]}/DOCUMENTATION/Phase 2/scripts/'
p=D+'compression_sweep.py';s=open(p,encoding='utf-8').read()
i=s.index("def _rep_gen(X_calib):");j=s.index("def convert_tflite(")
s=s[:i]+'''def calibration_rows(ctx):
    """The flows PTQ uses to choose its int8 ranges.

    Same 200 flows as before, but each class must be present REP_MIN times. Bot-IoT has 10 benign flows in
    15,000, so the sample usually held none, the int8 range then left benign traffic out, and the converted
    network called every benign flow an attack. Missing flows come from the source's TRAINING rows, never from
    the target (rule 11) and never from rows the own-network score is computed on.
    """
    X, y = ctx['X_calib'], ctx['y_calib']
    assert X is not None and len(X) > 0, 'representative dataset is empty'
    pick = np.random.default_rng(0).choice(len(X), size=min(REP_N, len(X)), replace=False)
    rows, label = X[pick].copy(), y[pick].copy()
    rng = np.random.default_rng([SAMPLE_SEED, ctx['seeds']['split']])
    for c in (0, 1):
        need = REP_MIN - int((label == c).sum())
        if need > 0:
            extra = rng.choice(np.where(ctx['y_train'] == c)[0], size=need, replace=False)
            swap = np.where(label != c)[0][:need]
            rows[swap], label[swap] = ctx['X_train'][extra], c
    assert min((label == 0).sum(), (label == 1).sum()) >= REP_MIN, 'a class is missing from the calibration sample'
    return rows.astype(np.float32)


def _rep_gen(ctx):
    rows = calibration_rows(ctx)

    def gen():
        for r in rows:
            yield [r.reshape(1, -1)]
    return gen


'''+s[j:]
def r(a,b,n=1):
    global s;assert s.count(a)==n,(s.count(a),a);s=s.replace(a,b)
r("REP_N = CONFIG['representative_dataset']['n_samples']\n","REP_N = CONFIG['representative_dataset']['n_samples']\nREP_MIN = CONFIG['representative_dataset']['min_flows_per_class']\n")
r("def convert_tflite(model, X_calib=None, quantize","def convert_tflite(model, ctx=None, quantize")
r("converter.representative_dataset = _rep_gen(X_calib)","converter.representative_dataset = _rep_gen(ctx)")
r("convert_tflite(ctx['model'], ctx['X_calib'], quantize=True, int8_io=False)","convert_tflite(ctx['model'], ctx, quantize=True, int8_io=False)")
r("convert_tflite(ctx['model'], ctx['X_calib'], quantize=True, int8_io=True)","convert_tflite(ctx['model'], ctx, quantize=True, int8_io=True)")
r("convert_tflite(pm, ctx['X_calib'], quantize=True)","convert_tflite(pm, ctx, quantize=True)")
open(p,'w',encoding='utf-8').write(s)
p=D+'sweep_config.json';s=open(p,encoding='utf-8').read();r('"n_samples": 200,\n','"n_samples": 200,\n  "min_flows_per_class": 5,\n');r('split seed 11)"','split seed 11); if a class has fewer than min_flows_per_class, the missing flows come from the source training rows"');open(p,'w',encoding='utf-8').write(s)
print('ok',sys.argv[1])
