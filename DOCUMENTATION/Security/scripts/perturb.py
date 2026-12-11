"""The feasible perturbation cone. RUNS ON THE PC. No model code in this file.

Implements `01_THREAT_MODEL.md` section 4 and `02_MARGIN_SPEC.md` section 3.

The adversary controls their own transmitted packets and nothing else, so exactly three of the six
aligned features move, and only upward:

    duration   -- insert delays between own packets
    src_bytes  -- pad own packets toward the MTU
    src_pkts   -- fragment, or add packets

    dst_bytes  -- the VICTIM's response. not controllable
    dst_pkts   -- the VICTIM's response. not controllable
    proto      -- fixed by the attack itself

Two design decisions that matter:

1. **Perturbation happens on RAW flow quantities, before preprocessing.** An attacker controls
   seconds and bytes, not log1p-transformed scaled features. So we perturb the dataframe columns and
   let `harness.treeprep` / `harness.smoothfeat` run afterwards, exactly as they would on real
   captured traffic. Perturbing the preprocessed matrix instead would let an "attack" produce
   feature vectors no real flow could generate.

2. **epsilon is a per-row VECTOR, not a scalar.** The margin search gives every flow its own budget,
   and `mde_pilot.TFLiteAdapter` constructs a fresh tf.lite.Interpreter on every `predict` call. A
   per-flow scalar loop would mean ~25,000 interpreter constructions per variant. A vector lets the
   whole bisection run as ~22 batched predictions instead.

Constraints are ASSERTED here, not documented and hoped for. A row outside the cone is a bug.
"""
import numpy as np

# The three controllable columns, and the three that must never move.
CTRL = ('duration', 'src_bytes', 'src_pkts')
FIXED = ('dst_bytes', 'dst_pkts', 'proto')

# Adding k packets requires at least k * MIN_FRAME_PAYLOAD extra bytes -- an adversary cannot send
# empty packets. Deliberately set to the WEAKEST defensible value (1 byte) so the constraint cannot
# be accused of being tuned to suppress the attack; a larger, more physically realistic value would
# only make the adversary weaker. `02_MARGIN_SPEC.md` section 3, constraint 2.
MIN_FRAME_PAYLOAD = 1.0

# ---------------------------------------------------------------------------------------------
# ADDITIVE FLOOR -- see `02_MARGIN_SPEC.md` section 2.1 and the 2026-11-05 amendment entry in
# `07_CHANGELOG.md`.
#
# A purely multiplicative budget cannot move a feature that is ZERO, and zeros dominate the
# cross-network targets: on IoT-23, src_bytes is 0 in 99.5% of attack flows and duration in 60.6%;
# on TON_IoT src_bytes is 0 in 75.6%; on NF-ToN-IoT duration is 0 in 75.8%. Multiplicative-only
# would therefore make the `byt` direction a near-total no-op on IoT-23 and would inflate
# `frac_unreachable` for a reason that has nothing to do with the model -- a parameterization
# limit reported as robustness.
#
# So the budget is HYBRID:   x -> x * (1 + eps) + eps * SCALE[x]
#
# The scale constants are in NATURAL ATTACKER UNITS and are fixed universally -- deliberately NOT
# derived from any pool. The adversary of `01_THREAT_MODEL.md` section 3.2 has no knowledge of the
# target distribution, so a data-derived scale would hand them information the threat model denies
# them. "Delay by a second, pad by 100 bytes, send one more packet" needs no distributional
# knowledge and is the attacker's real cost.
#
# Consequence worth stating: eps is now comparable in ATTACKER EFFORT rather than in proportion.
# That the same absolute budget evades on one network and not another becomes a finding, not a
# confound.
SCALE = {
    'duration': 1.0,     # seconds
    'src_bytes': 100.0,  # bytes -- roughly one small padded payload
    'src_pkts': 1.0,     # packets
}

# The four fixed directions. `all` is primary; the single-axis ones say WHICH manipulation a model
# is sensitive to, which is operationally actionable in a way an aggregate is not.
# Fixed in advance and never added to after seeing results -- searching directions and reporting
# the best would be an optimisation against the model, i.e. a query-driven attack, which
# `01_THREAT_MODEL.md` section 3.2 forbids in the primary setting.
DIRECTIONS = {
    'dur': (1.0, 0.0, 0.0),
    'byt': (0.0, 1.0, 0.0),
    'pkt': (0.0, 0.0, 1.0),
    'all': (1.0, 1.0, 1.0),
}


def perturb(df, direction, eps):
    """Return a perturbed COPY of `df`, moved into the feasible cone.

    df        : DataFrame carrying at least the six aligned feature columns, raw (un-preprocessed)
    direction : key of DIRECTIONS, or a 3-tuple (u_duration, u_src_bytes, u_src_pkts)
    eps       : scalar, or an array of length len(df) -- one relative budget per row

    Every value moves up or stays put. Nothing outside CTRL changes.
    """
    u = DIRECTIONS[direction] if isinstance(direction, str) else tuple(float(x) for x in direction)
    if len(u) != 3:
        raise ValueError('direction must have 3 components (duration, src_bytes, src_pkts)')

    e = np.asarray(eps, dtype=np.float64)
    if e.ndim == 0:
        e = np.full(len(df), float(e))
    if e.shape[0] != len(df):
        raise ValueError('eps must be scalar or one value per row ({} vs {})'
                         .format(e.shape[0], len(df)))
    if np.any(e < 0) or np.any(~np.isfinite(e)):
        raise ValueError('eps must be finite and non-negative -- the cone is upward only')

    out = df.copy()
    dur0 = df['duration'].values.astype(np.float64)
    byt0 = df['src_bytes'].values.astype(np.float64)
    pkt0 = df['src_pkts'].values.astype(np.float64)

    # hybrid budget: proportional for large flows, additive floor so zeros can still move.
    # At eps = 0 this is an exact no-op, which acceptance criterion 1 depends on.
    dur1 = dur0 * (1.0 + e * u[0]) + e * u[0] * SCALE['duration']
    byt1 = byt0 * (1.0 + e * u[1]) + e * u[1] * SCALE['src_bytes']
    # integrality: src_pkts is a packet count (spec section 3, constraint 3)
    pkt1 = np.round(pkt0 * (1.0 + e * u[2]) + e * u[2] * SCALE['src_pkts'])

    # constraint 2 -- packets carry bytes. Adding k packets costs at least k bytes. Where the byte
    # axis alone would not cover the added packets, raise src_bytes to meet it. Note this can lift
    # src_bytes even in the 'pkt' direction, which is correct: fragmentation drags the byte axis.
    added_pkts = np.maximum(pkt1 - pkt0, 0.0)
    byt1 = np.maximum(byt1, byt0 + added_pkts * MIN_FRAME_PAYLOAD)

    out['duration'] = dur1
    out['src_bytes'] = byt1
    out['src_pkts'] = pkt1
    assert_in_cone(df, out)
    return out


def assert_in_cone(before, after):
    """Hard check that `after` lies in the upward cone over `before`. Raises on any violation.

    This is acceptance criterion 2 of `02_MARGIN_SPEC.md` section 7, enforced at the point of
    generation rather than audited afterwards.
    """
    if len(before) != len(after):
        raise AssertionError('row count changed: {} -> {}'.format(len(before), len(after)))

    # 1. monotonicity -- nothing may decrease
    for c in CTRL:
        b = before[c].values.astype(np.float64)
        a = after[c].values.astype(np.float64)
        bad = np.sum(a < b - 1e-9)
        if bad:
            i = int(np.argmax(a < b - 1e-9))
            raise AssertionError(
                'monotonicity violated on {} in {} row(s); e.g. row {}: {} -> {}'
                .format(c, bad, i, b[i], a[i]))

    # 2. packets carry bytes
    pb = before['src_pkts'].values.astype(np.float64)
    pa = after['src_pkts'].values.astype(np.float64)
    bb = before['src_bytes'].values.astype(np.float64)
    ba = after['src_bytes'].values.astype(np.float64)
    need = bb + np.maximum(pa - pb, 0.0) * MIN_FRAME_PAYLOAD
    bad = np.sum(ba < need - 1e-6)
    if bad:
        i = int(np.argmax(ba < need - 1e-6))
        raise AssertionError(
            'packets-carry-bytes violated in {} row(s); e.g. row {}: pkts {}->{} but bytes {}->{} '
            '(need >= {})'.format(bad, i, pb[i], pa[i], bb[i], ba[i], need[i]))

    # 3. integrality and non-negativity of the packet count
    if np.any(pa < 0):
        raise AssertionError('src_pkts went negative')
    if np.any(np.abs(pa - np.round(pa)) > 1e-9):
        raise AssertionError('src_pkts is not integral after perturbation')
    if np.any(ba < 0) or np.any(after['duration'].values.astype(np.float64) < 0):
        raise AssertionError('a controllable feature went negative')

    # 4. nothing outside the cone moved
    for c in FIXED:
        if c not in before.columns:
            continue
        b, a = before[c].values, after[c].values
        if b.dtype.kind in 'OUS' or a.dtype.kind in 'OUS':
            same = np.array_equal(b.astype(str), a.astype(str))
        else:
            same = np.array_equal(np.nan_to_num(b.astype(np.float64)),
                                  np.nan_to_num(a.astype(np.float64)))
        if not same:
            raise AssertionError('{} changed, but it is outside the feasible cone'.format(c))
    return True


def cone_summary():
    """What this module permits, for embedding in generated output."""
    return {
        'controllable_features': list(CTRL),
        'fixed_features': list(FIXED),
        'direction': 'upward only (monotonic increase)',
        'directions_available': {k: dict(zip(CTRL, v)) for k, v in DIRECTIONS.items()},
        'primary_direction': 'all',
        'min_frame_payload_bytes': MIN_FRAME_PAYLOAD,
        'budget_form': 'x -> x*(1+eps) + eps*SCALE[x]   (hybrid: proportional + additive floor)',
        'scale_natural_units': dict(SCALE),
        'why_hybrid': 'A purely multiplicative budget cannot move a feature that is zero, and '
                      'zeros dominate the cross-network targets (IoT-23 src_bytes 99.5% zero, '
                      'duration 60.6%; TON_IoT src_bytes 75.6%; NF-ToN-IoT duration 75.8%). '
                      'Multiplicative-only would report a parameterization limit as robustness.',
        'why_fixed_scale': 'Scale constants are universal and in natural attacker units, NOT '
                           'derived from any pool: the threat model denies the adversary any '
                           'knowledge of the target distribution, so a data-derived scale would '
                           'hand them information they do not have.',
        'constraints': [
            'monotonic: no controllable feature may decrease',
            'packets carry bytes: +k packets costs >= k * MIN_FRAME_PAYLOAD bytes',
            'src_pkts stays a non-negative integer',
            'dst_bytes, dst_pkts and proto never change',
        ],
        'perturbation_space': 'RAW flow quantities, before harness preprocessing',
        'rationale': 'An attacker controls seconds and bytes, not preprocessed features. '
                     'Perturbing the preprocessed matrix would permit feature vectors no real '
                     'flow could generate.',
    }
