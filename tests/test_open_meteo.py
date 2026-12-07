import unittest
from datetime import UTC, datetime, timedelta

from airbyte_cdk.models import Type
from airbyte_cdk.utils.traced_exception import AirbyteTracedException

if __package__:
    from .fixtures import OpenMeteoFixtures
else:
    from fixtures import OpenMeteoFixtures


class OpenMeteoTest(OpenMeteoFixtures):
    def test_leap_year_window_and_raw_response(self):
        """
        Check the frozen UTC window and preservation of the raw weather arrays.
        """

        now = datetime(2024, 3, 1, 23, 59, tzinfo=UTC)
        messages = self.read(lambda: now)
        records = [m.record.data for m in messages if m.type == Type.RECORD]
        self.assertEqual(len(records), 1)
        self.assertEqual(len(self.requests), 1)
        request = self.requests[0]
        self.assertEqual(request["start_date"], ["2024-01-31"])
        self.assertEqual(request["end_date"], ["2024-02-29"])
        self.assertEqual(request["timezone"], ["UTC"])
        self.assertEqual(request["latitude"], ["45.7640"])
        self.assertEqual(request["longitude"], ["4.8357"])
        self.assertEqual(records[0]["requested_start_date"], request["start_date"][0])
        self.assertEqual(records[0]["requested_end_date"], request["end_date"][0])
        self.assertEqual(records[0]["hourly"], self.payload["hourly"])
        self.assertEqual(records[0]["utc_offset_seconds"], 0)

    def test_clock_crosses_midnight_during_sync(self):
        """
        Keep both request and record boundaries fixed when UTC midnight passes.
        """

        now = datetime(2024, 3, 1, 23, 59, tzinfo=UTC)
        records = [
            m.record.data
            for m in self.read(
                lambda: now + timedelta(minutes=2) if self.requests else now
            )
            if m.type == Type.RECORD
        ]
        self.assertEqual(self.requests[0]["start_date"], ["2024-01-31"])
        self.assertEqual(self.requests[0]["end_date"], ["2024-02-29"])
        self.assertEqual(records[0]["requested_end_date"], "2024-02-29")

    def test_api_error_fails_sync(self):
        """Surface an API error rather than emitting a successful snapshot."""
        self.status_code = 400
        with self.assertRaises(AirbyteTracedException):
            self.read(lambda: datetime(2024, 3, 1, tzinfo=UTC))


if __name__ == "__main__":
    unittest.main()
