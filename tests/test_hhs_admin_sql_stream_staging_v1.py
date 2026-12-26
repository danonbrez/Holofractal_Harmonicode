"""Keep the shared SQL staging suite and all PR #914 gates in the branch workflow."""
import unittest


def load_tests(loader, tests, pattern):
    """Retain staging coverage and run PR914 gates in the authorized PR workflow."""
    from test_hhs_admin_sql_spool_v1 import TestStreamStaging
    from test_hhs_pr914_all_open_branch_integration_gate_v1 import (
        TestAllOpenBranchReconciliationGate,
    )
    from test_hhs_pr914_git_reconciliation_evidence_v1 import GitReconciliationTests
    from test_hhs_pr914_open_branch_census_v1 import CensusTests

    tests.addTests(loader.loadTestsFromTestCase(TestStreamStaging))
    tests.addTests(loader.loadTestsFromTestCase(TestAllOpenBranchReconciliationGate))
    tests.addTests(loader.loadTestsFromTestCase(CensusTests))
    tests.addTests(loader.loadTestsFromTestCase(GitReconciliationTests))
    return tests


if __name__ == "__main__":
    unittest.main()
