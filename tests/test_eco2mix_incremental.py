import unittest
from datetime import UTC, datetime, timedelta
from unittest.mock import patch

from airbyte_cdk.sources.declarative.interpolation.jinja import _ENVIRONMENT
from airbyte_cdk.utils.traced_exception import AirbyteTracedException

if __package__:
    from .fixtures import Eco2mixFixtures
else:
    from fixtures import Eco2mixFixtures


class IncrementalTest(Eco2mixFixtures):
    def test_initial_then_next_day_rereads_corrections(self):
        """
        Verify the initial backfill and next-day incremental lookback.

        Check that pagination retrieves 30 days of unique measurements, then
        saved state limits the next read while including a corrected measurement.
        """

        records, state = self.records_and_state(self.read(self.today))
        self.assertEqual(len(records), 2880)
        self.assertEqual(len({row["date_heure"] for row in records}), 2880)
        corrected = self.rows[29 * 96]
        corrected["consommation"] = -123
        self.requests.clear()
        records, _ = self.records_and_state(
            self.read(self.today + timedelta(days=1), state)
        )
        self.assertEqual(len(records), 385)
        self.assertIn(corrected, records)
        self.assertEqual(
            min(row["date_heure"] for row in records),
            self.rows[27 * 96 - 1]["date_heure"],
        )
        self.assertTrue(
            all(upper < self.today + timedelta(days=1) for _, upper, _ in self.requests)
        )
        self.assertTrue(any(offset > 0 for _, _, offset in self.requests))

    def test_failed_page_replays_from_acknowledged_state(self):
        """
        Verify recovery from a paginated API request failure.

        Require an explicit error, then retry from the last successful sync's
        state and check that all expected measurement timestamps are recovered.
        """

        _, state = self.records_and_state(self.read(self.today))
        self.fail_offset = 30
        with self.assertRaises(AirbyteTracedException):
            self.read(self.today + timedelta(days=1), state)
        self.fail_offset = None
        records, _ = self.records_and_state(
            self.read(self.today + timedelta(days=1), state)
        )
        self.assertEqual(len({row["date_heure"] for row in records}), 385)

    def test_same_day_replay_and_empty_terminal_pages(self):
        """
        Verify pagination termination and lookback replay on the same day.

        Use a page size that requires an empty terminal page, then check that
        reusing saved state rereads only the inclusive three-day lookback.
        """

        self.page_size = "24"
        _, state = self.records_and_state(self.read(self.today))
        self.assertTrue(any(offset == 96 for _, _, offset in self.requests))
        records, _ = self.records_and_state(self.read(self.today, state))
        self.assertEqual(len(records), 289)
        self.assertEqual(len({row["date_heure"] for row in records}), 289)

    def test_real_date_expressions_exclude_current_utc_day(self):
        """
        Verify the manifest's dynamic date expressions against a fixed UTC clock.

        Keep the original expressions and check that request bounds cover the
        previous 30 complete UTC days without including the current day.
        """

        before = datetime.now(UTC)
        with patch.dict(_ENVIRONMENT.globals, {"now_utc": lambda: before}):
            records, _ = self.records_and_state(self.read(before, fixed_window=False))
        midnight = before.replace(hour=0, minute=0, second=0, microsecond=0)
        self.assertTrue(self.requests)
        self.assertEqual(
            min(lower for lower, _, _ in self.requests), midnight - timedelta(days=30)
        )
        self.assertEqual(
            max(upper for _, upper, _ in self.requests), midnight - timedelta(seconds=1)
        )
        self.assertTrue(
            all(datetime.fromisoformat(row["date_heure"]) < midnight for row in records)
        )


if __name__ == "__main__":
    unittest.main()
