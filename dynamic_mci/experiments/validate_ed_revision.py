"""Run every unittest module and save credential-free validation evidence.

test_direct.py is a top-level OSMnx manual graph script, not a unittest module.
Native solver console output stays in a separate local file and is never read.
"""
import argparse
import contextlib
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
import time
import unittest

BASE = Path(__file__).resolve().parents[1]


def run(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / 'software_test_evidence.json'
    if target.exists():
        raise FileExistsError(target)
    sys.path.insert(0, str(BASE / 'tests'))
    modules = [p.stem for p in sorted((BASE / 'tests').glob('test_*.py'))
               if p.stem != 'test_direct']
    console = directory / 'software_tests_native_console.log'
    started = time.perf_counter()
    with console.open('x', encoding='utf-8') as stream, contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        suite = unittest.defaultTestLoader.loadTestsFromNames(modules)
        test_ids = []
        def visit(group):
            for test in group:
                if isinstance(test, unittest.TestSuite): visit(test)
                else: test_ids.append(test.id())
        visit(suite)
        result = unittest.TextTestRunner(stream=io.StringIO(), verbosity=2).run(suite)
    evidence = {
        'status': 'PASS' if result.wasSuccessful() and not result.skipped and not result.expectedFailures else 'FAIL',
        'tests_run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors),
        'skipped': len(result.skipped), 'expected_failures': len(result.expectedFailures),
        'unexpected_successes': len(result.unexpectedSuccesses), 'test_ids': test_ids,
        'modules': modules, 'runtime_seconds': time.perf_counter() - started,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'command': 'python -B -m experiments.validate_ed_revision RUN_DIRECTORY',
        'manual_script_excluded': 'tests/test_direct.py executes a manual OSMnx graph query at import and contains no unittest tests.',
        'native_solver_console': 'Retained locally, unread and excluded from publication.',
        'code_sha256': {p.relative_to(BASE).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for folder in ('simulation', 'experiments', 'reporting', 'tests')
                        for p in sorted((BASE / folder).glob('*.py'))},
    }
    target.write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: evidence[k] for k in ('status', 'tests_run', 'failures', 'errors', 'skipped', 'expected_failures', 'runtime_seconds')}))
    if evidence['status'] != 'PASS':
        raise AssertionError('Software suite failed; inspect failing test identifiers without exposing native console output.')
    return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    run(parser.parse_args().directory)
