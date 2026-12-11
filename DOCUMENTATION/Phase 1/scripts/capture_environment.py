"""Capture the environment that actually executed Phase 1's training, to results_environment.json.

Exists because the single most load-bearing environment fact in this project — *which Keras
actually ran* — was nowhere on disk. `CLAUDE.md` lists both Keras 3.15.1 and tf-keras 2.21.0 as
installed, and `harness.py` sets TF_USE_LEGACY_KERAS=1 before importing tensorflow, but nothing
recorded which one `tf.keras` then resolved to at training time. That is CLAUDE.md's #1
"silently breaks this project" item (TFMOT requires Keras 2; a model built under Keras 3 cannot be
quantized in Phase 2, and the failure surfaces weeks later with the zoo already trained).

Generated, not typed: re-run this script rather than editing the JSON or restating its values.

Note it captures BOTH states deliberately - what `tf.keras` resolves to with the shim on (what
Phase 1 actually did) and the standalone `keras` version present in the venv (what it would have
resolved to without the shim).
"""
import json
import os
import platform
import sys
from pathlib import Path

os.environ['TF_USE_LEGACY_KERAS'] = '1'

import tensorflow as tf

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results_environment.json'


def version_of(mod_name):
    try:
        mod = __import__(mod_name)
        return getattr(mod, '__version__', 'present, no __version__')
    except Exception as e:
        return f'NOT AVAILABLE ({type(e).__name__})'


def main():
    # what tf.keras actually resolves to with the legacy shim active
    tf_keras_module = getattr(tf.keras, '__name__', str(type(tf.keras)))
    legacy_active = 'tf_keras' in tf_keras_module

    env = {
        'captured_by': 'capture_environment.py — regenerate, do not hand-edit',
        'python': sys.version.split()[0],
        'platform': f'{platform.system()} {platform.release()}',
        'TF_USE_LEGACY_KERAS': os.environ.get('TF_USE_LEGACY_KERAS'),
        'tensorflow': tf.__version__,
        'tf.keras_resolves_to': tf_keras_module,
        'keras_2_legacy_shim_active': legacy_active,
        'tf_keras_package_version': version_of('tf_keras'),
        'keras_standalone_version_installed': version_of('keras'),
        'tensorflow_model_optimization': version_of('tensorflow_model_optimization'),
        'sklearn': version_of('sklearn'),
        'pandas': version_of('pandas'),
        'numpy': version_of('numpy'),
        'pyarrow': version_of('pyarrow'),
        'gpu_devices_visible': [d.name for d in tf.config.list_physical_devices('GPU')],
        'cpu_only': len(tf.config.list_physical_devices('GPU')) == 0,
    }

    json.dump(env, open(OUT, 'w'), indent=1)
    for k, v in env.items():
        print(f'{k}: {v}')
    print(f'\nwrote {OUT.name}')


if __name__ == '__main__':
    main()
