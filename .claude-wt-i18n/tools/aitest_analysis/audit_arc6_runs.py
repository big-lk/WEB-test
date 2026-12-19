"""Read-only audit of recorded arc6 batches. No API calls or participant text output."""
import argparse
import json
from collections import Counter
from pathlib import Path


def audit(data, expected_model, expected_revision=None):
    runs = data.get('runs', data)
    report = {'expected_model': expected_model, 'expected_revision': expected_revision,
              'runs': len(runs), 'complete': 0, 'incomplete': 0,
              'observed_models': {}, 'errors': [], 'analysis_model_unrecorded_turns': 0}
    models = Counter()
    for key, run in runs.items():
        turns = run.get('turns', [])
        complete = len(turns) == 6 and [t.get('t') for t in turns] == list(range(1, 7)) and bool(run.get('done', True))
        report['complete' if complete else 'incomplete'] += 1
        for turn in turns:
            n = turn.get('t')
            meta = turn.get('meta') or turn.get('aiMeta') or {}
            actual = meta.get('dialogueModel') or turn.get('model')
            models[str(actual or 'MISSING')] += 1
            if actual != expected_model:
                report['errors'].append({'run': key, 'turn': n, 'field': 'dialogueModel', 'actual': actual})
            analysis_model = meta.get('analysisModel') or turn.get('analysisModel')
            if analysis_model is None:
                report['analysis_model_unrecorded_turns'] += 1
            elif analysis_model != expected_model:
                report['errors'].append({'run': key, 'turn': n, 'field': 'analysisModel', 'actual': analysis_model})
            if expected_revision:
                revision = (meta.get('arc6') or turn.get('arc6') or {}).get('revision')
                if revision != expected_revision:
                    report['errors'].append({'run': key, 'turn': n, 'field': 'revision', 'actual': revision})
    report['observed_models'] = dict(models)
    report['recorded_fields_passed'] = not report['errors']
    report['dialogue_analysis_models_verified'] = not report['errors'] and report['analysis_model_unrecorded_turns'] == 0
    report['scope'] = 'Recorded model/revision identity only; not equivalence of sampling, judging, or participant conditions.'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path, nargs='+')
    parser.add_argument('--expected-model', required=True)
    parser.add_argument('--expected-revision')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    reports = []
    for path in args.recordings:
        result = audit(json.loads(path.read_text()), args.expected_model, args.expected_revision)
        reports.append({'file': str(path), **result})
    output = json.dumps(reports, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(output)
    print(output)
    raise SystemExit(0 if all(r['recorded_fields_passed'] for r in reports) else 1)


if __name__ == '__main__':
    main()
