"""Applies the corrections to a work copy of the project code. Every replacement must match exactly once."""
import sys,json,hashlib,time
W=sys.argv[1];D=f'/tmp/ed/{W}/DOCUMENTATION/'
def edit(p,*prs):
    s=open(D+p,encoding='utf-8').read()
    for a,b in prs:
        assert s.count(a)==1,(p,s.count(a),a[:90]);s=s.replace(a,b)
    open(D+p,'w',encoding='utf-8').write(s)
# ---------- duration: a source whose duration was removed can never see it, whatever an attacker does to the raw flow
edit('Phase 1/scripts/harness.py',
("def trivial_baseline(y):","""def duration_removed(source):
    \"\"\"True if `duration` is withheld from every model trained on `source` (see MANIFEST.json).\"\"\"
    return source in json.load(open(FROZEN / 'MANIFEST.json')).get('duration_removed_for_sources', [])


def prep_for(source, base):
    \"\"\"Preprocessing for a model trained on `source`. Where duration is removed it is pinned to 0 here as well
    as in the data. Without this, a perturbed duration would reach input weights that training never touched.\"\"\"
    if not duration_removed(source):
        return base

    def prep(d):
        return base(d.assign(duration=0.0))
    return prep


def trivial_baseline(y):"""),
("    base_model_id = make_base_model_id(family, source_name, architecture, seeds)\n    scaler = None\n","""    base_model_id = make_base_model_id(family, source_name, architecture, seeds)
    scaler = None
    if duration_removed(source_name):
        assert not df.duration.any(), 'duration is marked removed but is still in the source pool'
"""),
("                       prep_fn=prep_fn, scaler=scaler, calib_threshold=calib_threshold,","                       prep_fn=prep_for(source_name, prep_fn), scaler=scaler, calib_threshold=calib_threshold,"))
# ---------- thresholds for trees and logistic regression; split seed taken from the variant, not from a constant
SK="""                'source_calibrated_threshold': sklearn_threshold(%s, ctx),
"""
edit('Phase 2/scripts/compression_sweep.py',
("def load_mlp_context(source, seed, cfg_key='mlp'):","def load_mlp_context(source, seed, cfg_key='mlp', split=None):"),
("    arch = CONFIG[cfg_key]['architecture']\n","    split = SPLIT_SEED if split is None else split\n    arch = CONFIG[cfg_key]['architecture']\n"),
("    seeds = {'sample': SAMPLE_SEED, 'split': SPLIT_SEED, 'model': seed}\n    base_id = h.make_base_model_id('keras_mlp'","    seeds = {'sample': SAMPLE_SEED, 'split': split, 'model': seed}\n    base_id = h.make_base_model_id('keras_mlp'"),
("                                        random_state=SPLIT_SEED, stratify=y)\n    d_tr, d_cal","                                        random_state=split, stratify=y)\n    d_tr, d_cal"),
("def load_sklearn_context(family, source, seed):\n    seeds = {'sample': SAMPLE_SEED, 'split': SPLIT_SEED, 'model': seed}","def load_sklearn_context(family, source, seed, split=None):\n    split = SPLIT_SEED if split is None else split\n    seeds = {'sample': SAMPLE_SEED, 'split': split, 'model': seed}"),
("    idx_tr, _ = train_test_split(idx, test_size=h.CALIB_FRACTION,\n                                  random_state=SPLIT_SEED, stratify=y)\n    d_tr = df.iloc[idx_tr]\n    return {'base_id'","    idx_tr, idx_cal = train_test_split(idx, test_size=h.CALIB_FRACTION,\n                                        random_state=split, stratify=y)\n    d_tr = df.iloc[idx_tr]\n    return {'family': family, 'd_calib': df.iloc[idx_cal], 'y_calib': y[idx_cal],\n            'base_id'"),
("def sweep_lr(records):","""def sklearn_threshold(model, ctx):
    \"\"\"Source-calibrated threshold on THIS variant's own outputs, as variant_threshold() does for the MLPs.
    These rows used to be written without one, and the loaders then fell back to 0.5 without saying so.\"\"\"
    if ctx['family'] == 'decision_tree':
        X = h.treeprep(ctx['d_calib'])
    else:
        X = ctx['scaler'].transform(h.smoothfeat(ctx['d_calib']))
    return round(h.source_calibrated_threshold(ctx['y_calib'], h.predict_proba(model, ctx['family'], X)), 4)


def sweep_lr(records):"""),
("                'file_bytes_note': 'joblib container; dominated by pickle overhead, not weights',\n","                'file_bytes_note': 'joblib container; dominated by pickle overhead, not weights',\n"+SK%'model'),
("                'quant_scale': float(scale),\n","                'quant_scale': float(scale),\n"+SK%'qmodel'),
("                'ccp_alpha': 0.0, 'node_reduction_measured': 0.0,\n","                'ccp_alpha': 0.0, 'node_reduction_measured': 0.0,\n"+SK%'parent'),
("                    'node_reduction_measured': round(float(red), 6),\n","                    'node_reduction_measured': round(float(red), 6),\n    "+SK%'tree'))
OLD="""    thr = v.get('source_calibrated_threshold')
    if thr is None or (isinstance(thr, float) and np.isnan(thr)):
        thr = 0.5
"""
NEW="""    thr = v.get('source_calibrated_threshold')
    if thr is None or (isinstance(thr, float) and np.isnan(thr)):
        raise ValueError('no source-calibrated threshold stored for {}'.format(v['variant_id']))
"""
edit('Phase 3/scripts/phase3_crosseval.py',(OLD,NEW),
("def mlp_ctx(source, seed, cfg_key):\n    k = (source, seed, cfg_key)\n","def mlp_ctx(source, seed, cfg_key, split):\n    k = (source, seed, cfg_key, split)\n"),
("cs.load_mlp_context(source, seed, cfg_key)","cs.load_mlp_context(source, seed, cfg_key, split)"),
("mlp_ctx(src, seeds['model'], cfg_key)","mlp_ctx(src, seeds['model'], cfg_key, seeds['split'])"),
("        model=model, prep_fn=prep, scaler=scaler,","        model=model, prep_fn=h.prep_for(src, prep), scaler=scaler,"))
edit('Security/scripts/margin_driver.py',(OLD,NEW),
("def mlp_ctx(source, seed, cfg_key):\n    k = (source, seed, cfg_key)\n","def mlp_ctx(source, seed, cfg_key, split):\n    k = (source, seed, cfg_key, split)\n"),
("cs.load_mlp_context(source, seed, cfg_key)","cs.load_mlp_context(source, seed, cfg_key, split)"),
("mlp_ctx(src, seeds['model'], cfg)","mlp_ctx(src, seeds['model'], cfg, seeds['split'])"),
("                        model=model, prep_fn=prep, scaler=scaler,","                        model=model, prep_fn=h.prep_for(src, prep), scaler=scaler,"))
# ---------- gap tables: one row per unseen network, instead of keeping only the last one
NOTE="    # one row per UNSEEN network. Keying by source alone kept only one of Bot-IoT's two.\n"
edit('Security/scripts/evasion_analyse.py',
("""    by = defaultdict(dict)
    for c in cells:
        by[(c['family'], c['architecture'], c['technique'], c['level'],
            c['source'], c['threshold'])][c['kind']] = c
    out = []
    for k, kinds in by.items():
        if 'same' not in kinds or 'cross' not in kinds:
            continue
        s_, x = kinds['same'], kinds['cross']
""",NOTE+"""    same, cross = {}, []
    for c in cells:
        k = (c['family'], c['architecture'], c['technique'], c['level'], c['source'], c['threshold'])
        if c['kind'] == 'same':
            same[k] = c
        else:
            cross.append((k, c))
    out = []
    for k, x in cross:
        if k not in same:
            continue
        s_ = same[k]
"""))
edit('Security/scripts/margin_analyse.py',
("""    by = defaultdict(dict)
    for c in cells:
        by[(c['family'], c['architecture'], c['technique'], c['level'],
            c['source'], c['direction'], c['threshold'])][c['kind']] = c
    out = []
    for key, kinds in by.items():
        if 'same' not in kinds or 'cross' not in kinds:
            continue
        s_, x = kinds['same'], kinds['cross']
""",NOTE+"""    same, cross = {}, []
    for c in cells:
        key = (c['family'], c['architecture'], c['technique'], c['level'],
               c['source'], c['direction'], c['threshold'])
        if c['kind'] == 'same':
            same[key] = c
        else:
            cross.append((key, c))
    out = []
    for key, x in cross:
        if key not in same:
            continue
        s_ = same[key]
"""),
("""    by = defaultdict(dict)
    for c in paired_cells_list:
        key = (c['family'], c['architecture'], c['technique'], c['level'],
               c['source'], c['direction'], c['threshold'])
        by[key][c['kind']] = c
    out = []
    for key, kinds in by.items():
        if 'same' not in kinds or 'cross' not in kinds:
            continue
        s, x = kinds['same'], kinds['cross']
""",NOTE+"""    same, cross = {}, []
    for c in paired_cells_list:
        key = (c['family'], c['architecture'], c['technique'], c['level'],
               c['source'], c['direction'], c['threshold'])
        if c['kind'] == 'same':
            same[key] = c
        else:
            cross.append((key, c))
    out = []
    for key, x in cross:
        if key not in same:
            continue
        s = same[key]
"""))
# ---------- data manifest
if W=='original':print('original patched, data untouched');sys.exit()
M=D+'Phase 0/frozen/MANIFEST.json';j=json.load(open(M));j['version']={'removed':'v2.2-duration-removed','repaired':'v2.2-duration-repaired'}[W]
if W=='removed':j['duration_removed_for_sources']=['NF-BoT-IoT','NF-ToN-IoT']
j['derived_from']='v2.1-2026-09-06';j['duration_note']={'removed':'duration set to 0 in all NF-* pools, then source pools deduplicated again','repaired':'duration > 4000 s replaced by 4294.967296 - duration in all NF-* pools (assumes a 32-bit wrap)'}[W]
import glob,os
j['file_sha256']={os.path.basename(f):hashlib.sha256(open(f,'rb').read()).hexdigest() for f in sorted(glob.glob(D+'Phase 0/frozen/*.parquet'))}
json.dump(j,open(M,'w'),indent=1)
c=D+'Phase 2/scripts/sweep_config.json';s=open(c).read();assert s.count('"data_version_expected": "v2.1-2026-09-06"')==1;open(c,'w').write(s.replace('"data_version_expected": "v2.1-2026-09-06"',f'"data_version_expected": "{j["version"]}"'))
print(W,'patched')
