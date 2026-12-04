import sys
import unittest
from pathlib import Path

from coverage import Coverage


ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
SOURCE_PATHS = [
    ROOT / "auth-service" / "app",
    ROOT / "catalog-service" / "app",
    ROOT / "warehouse-service" / "app",
    ROOT / "reports-service" / "app",
    ROOT / "api-gateway",
]


def main() -> int:
    coverage = Coverage(
        source=[str(path) for path in SOURCE_PATHS],
        omit=[str(ROOT / "api-gateway" / "tests" / "*")],
        data_file=None,
        config_file=False,
    )
    coverage.start()
    try:
        suite = unittest.defaultTestLoader.discover(
            start_dir=str(TESTS),
            pattern="test_*.py",
            top_level_dir=str(TESTS),
        )
        result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    finally:
        coverage.stop()

    total = result.testsRun
    unsuccessful = (
        len(result.failures)
        + len(result.errors)
        + len(result.skipped)
    )
    passed = total - unsuccessful
    functional_percentage = (passed / total * 100) if total else 0.0
    line_percentage = coverage.report(
        file=sys.stdout,
        precision=2,
        show_missing=False,
        skip_empty=True,
    )
    final_percentage = (functional_percentage + line_percentage) / 2

    print()
    print(
        "Functional requirement checks: "
        f"{passed}/{total} passed ({functional_percentage:.2f}%)"
    )
    print(f"Line coverage: {line_percentage:.2f}%")
    print(
        "FINAL COVERAGE: "
        f"{final_percentage:.2f}% "
        "(average of functional check pass rate and line coverage)"
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
