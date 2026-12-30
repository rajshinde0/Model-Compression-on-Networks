"""Check wrapper identity on a saved MLP without fitting, weight assignment or prediction."""
import os,sys
from pathlib import Path
out=Path(__file__).resolve().parent
assert not out.is_relative_to(Path.cwd())
for var in 'TF_NUM_INTEROP_THREADS TF_NUM_INTRAOP_THREADS OMP_NUM_THREADS OPENBLAS_NUM_THREADS MKL_NUM_THREADS NUMEXPR_NUM_THREADS'.split(): os.environ[var]='1'
os.environ.update(TF_USE_LEGACY_KERAS='1',CUDA_VISIBLE_DEVICES='-1',KERAS_HOME=str(out/'keras'),MPLCONFIGDIR=str(out/'mpl'),TF_CPP_MIN_LOG_LEVEL='2',PYTHONDONTWRITEBYTECODE='1',TEMP=str(out),TMP=str(out))
import tensorflow as tf
import tensorflow_model_optimization as tfmot
p=Path('DOCUMENTATION/Phase 1/models/keras_mlp_128-64-32_Bot-IoT_s7-11-0.keras')
model=tf.keras.models.load_model(p,compile=False)
print(sys.version,tf.__version__,tfmot.__version__,p.name)
print('parent trainable variables',len(model.trainable_variables))
for i in [.2,.4]:
    wrapper=tfmot.sparsity.keras.prune_low_magnitude(model,pruning_schedule=tfmot.sparsity.keras.ConstantSparsity(i,0))
    print('level',i,'shared trainable variables',sum(any(v is w for w in wrapper.trainable_variables) for v in model.trainable_variables))
    stripped=tfmot.sparsity.keras.strip_pruning(wrapper)
    print('after stripping',sum(any(v is w for w in stripped.trainable_variables) for v in model.trainable_variables))

