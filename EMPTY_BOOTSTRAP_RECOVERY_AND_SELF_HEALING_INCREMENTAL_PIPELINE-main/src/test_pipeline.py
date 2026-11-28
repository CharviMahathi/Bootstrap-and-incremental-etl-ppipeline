
import unittest
from unittest.mock import patch

from main import run_pipeline


class TestSelfHealingPipeline(unittest.TestCase):

    # ---------------------------------------------
    # TEST 1: EMPTY BOOTSTRAP
    # ---------------------------------------------

    @patch("main.check_pipeline_health")
    def test_empty_bootstrap(self, mock_health):

        mock_health.return_value = {
            "pipeline_state": "EMPTY_BOOTSTRAP"
        }

        result = run_pipeline()

        self.assertEqual(
            result["status"],
            "EMPTY_BOOTSTRAP"
        )

    # ---------------------------------------------
    # TEST 2: SUCCESSFUL INCREMENTAL PROCESSING
    # ---------------------------------------------

    @patch("main.process_incremental_data")
    @patch("main.check_pipeline_health")
    def test_successful_processing(
        self,
        mock_health,
        mock_incremental
    ):

        mock_health.return_value = {
            "pipeline_state": "NEW_DATA_AVAILABLE"
        }

        mock_incremental.return_value = {
            "status": "SUCCESS",
            "records_processed": 5,
            "last_record_id": 37
        }

        result = run_pipeline()

        self.assertEqual(
            result["status"],
            "SUCCESS"
        )

        self.assertEqual(
            result["records_processed"],
            5
        )

    # ---------------------------------------------
    # TEST 3: FAILURE TRIGGERS RECOVERY
    # ---------------------------------------------

    @patch("main.recover_pipeline")
    @patch("main.process_incremental_data")
    @patch("main.check_pipeline_health")
    def test_failure_triggers_recovery(
        self,
        mock_health,
        mock_incremental,
        mock_recovery
    ):

        mock_health.return_value = {
            "pipeline_state": "NEW_DATA_AVAILABLE"
        }

        mock_incremental.side_effect = Exception(
            "Simulated pipeline failure"
        )

        mock_recovery.return_value = {
            "status": "RECOVERED",
            "records_reprocessed": 3,
            "latest_record_id": 35
        }

        result = run_pipeline()

        self.assertEqual(
            result["status"],
            "RECOVERED"
        )

        mock_recovery.assert_called_once()

    # ---------------------------------------------
    # TEST 4: RECOVERY FAILURE
    # ---------------------------------------------

    @patch("main.recover_pipeline")
    @patch("main.check_pipeline_health")
    def test_recovery_failure(
        self,
        mock_health,
        mock_recovery
    ):

        mock_health.return_value = {
            "pipeline_state": "CHECKPOINT_INVALID"
        }

        mock_recovery.side_effect = Exception(
            "Recovery failed"
        )

        result = run_pipeline()

        self.assertEqual(
            result["status"],
            "RECOVERY_FAILED"
        )

    # ---------------------------------------------
    # TEST 5: NO NEW DATA
    # ---------------------------------------------

    @patch("main.process_incremental_data")
    @patch("main.check_pipeline_health")
    def test_no_new_data(
        self,
        mock_health,
        mock_incremental
    ):

        mock_health.return_value = {
            "pipeline_state": "HEALTHY"
        }

        mock_incremental.return_value = {
            "status": "NO_NEW_DATA",
            "records_processed": 0
        }

        result = run_pipeline()

        self.assertEqual(
            result["status"],
            "NO_NEW_DATA"
        )

    # ---------------------------------------------
    # TEST 6: INVALID CHECKPOINT RECOVERY
    # ---------------------------------------------

    @patch("main.recover_pipeline")
    @patch("main.check_pipeline_health")
    def test_invalid_checkpoint_recovery(
        self,
        mock_health,
        mock_recovery
    ):

        mock_health.return_value = {
            "pipeline_state": "CHECKPOINT_INVALID"
        }

        mock_recovery.return_value = {
            "status": "RECOVERED",
            "records_reprocessed": 2,
            "latest_record_id": 38
        }

        result = run_pipeline()

        self.assertEqual(
            result["status"],
            "RECOVERED"
        )

        mock_recovery.assert_called_once()


# ---------------------------------------------
# TEST EXECUTION
# ---------------------------------------------

if __name__ == "__main__":

    unittest.main(verbosity=2)
