"""Read-only regression checks for the three-part arm report."""
import argparse
import json
import math
import sys
from pathlib import Path


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def finite(x, name):
    require(type(x) in (float, int) and math.isfinite(x) and x >= 0, name)
    return x


def motion_json(path):
    text = path.read_text(encoding='utf-8-sig')
    # The native library can print diagnostic lines before test_motion's JSON.
    for line, row in enumerate(text.splitlines()):
        if row.strip() == '{' or row.lstrip().startswith('{"'):
            return json.loads('\n'.join(text.splitlines()[line:]))
    raise ValueError('missing motion JSON')


def check(arms, motion, unchanged=None, seam_limit=0.002, length_limit=0.03):
    require(motion['failed'] == [], 'motion test reported failures')
    require(finite(motion['reset_error'], 'reset') <= 1e-5, 'motion reset error')
    stages = ['key_poses', 'interpolated_poses', 'motion_frames']
    for k, count in zip(stages, (486, 210, 360)):
        require(type(arms[k]) is int and arms[k] >= count, 'insufficient '+k)
    require(arms['samples'] == sum(arms[k] for k in stages), 'inconsistent sample count')
    require(finite(arms['max_seam'], 'seam') < finite(seam_limit, 'seam limit'), 'open seam')
    require(0.1 < finite(arms['min_area_ratio'], 'min area') <=
            finite(arms['max_area_ratio'], 'max area'), 'mesh collapse or inverted area range')
    require(finite(arms['max_wrist_length_error'], 'length') <= finite(length_limit, 'length limit'),
            'wrist distortion')
    require(finite(arms['neutral_error'], 'neutral') < 1e-4, 'neutral drift')
    require(finite(arms['physics_residual'], 'physics') < 0.01, 'physics drift')
    for side in 'LR':
        pieces = [name+side for name in ('UpperArm', 'Forearm', 'Hand')]
        for i, part in enumerate(('Shoulder', 'Elbow', 'Wrist')):
            joint = part+side
            require(finite(arms['physics_peak'][joint], joint) > 0.02, joint+' inactive physics')
            moved = motion['vertex_motion']['Param'+joint]
            require(isinstance(moved, list) and sorted(moved) == sorted(pieces[i:]),
                    joint+' missing or unintended mesh motion')
    compared = arms.get('unchanged_drawables')
    if unchanged is not None or compared is not None or 'other_mesh_delta' in arms:
        require(isinstance(compared, list) and all(isinstance(x, str) and x for x in compared)
                and len(set(compared)) == len(compared) > 0, 'missing or repeated control meshes')
        if unchanged is not None:
            require(len(compared) == unchanged, 'control mesh count')
        require(finite(arms['other_mesh_delta'], 'other meshes') < 1e-6, 'other mesh changed')
    return dict(samples=arms['samples'], joint_channels=6, max_seam=arms['max_seam'],
                max_wrist_length_error=arms['max_wrist_length_error'],
                compared_meshes=len(compared) if compared else None)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report', type=Path)
    p.add_argument('motion_log', type=Path)
    p.add_argument('--unchanged', type=int)
    p.add_argument('--seam-limit', type=float, default=0.002)
    p.add_argument('--length-limit', type=float, default=0.03)
    args = p.parse_args()
    try:
        data = json.loads(args.report.read_text(encoding='utf-8-sig'))
        result = check(data, motion_json(args.motion_log), args.unchanged,
                       args.seam_limit, args.length_limit)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        sys.exit('FAIL: '+str(exc))
