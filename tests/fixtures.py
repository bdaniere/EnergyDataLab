import json
import logging
import re
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import requests
import yaml
from airbyte_cdk.models import (
    ConfiguredAirbyteCatalog,
    ConfiguredAirbyteStream,
    DestinationSyncMode,
    SyncMode,
    Type,
)
from airbyte_cdk.sources.declarative.concurrent_declarative_source import (
    ConcurrentDeclarativeSource,
)
from airbyte_cdk.sources.declarative.interpolation.jinja import _ENVIRONMENT

ROOT = Path(__file__).resolve().parents[1]
LOGGER = logging.getLogger(__name__)


class Eco2mixFixtures(unittest.TestCase):
    def setUp(self):
        """Create quarter-hourly measurements and reset simulated API settings."""
        self.start = datetime(2026, 10, 25, tzinfo=UTC)
        self.today = self.start + timedelta(days=30)
        self.rows = [
            {
                "date_heure": (self.start + timedelta(minutes=15 * i)).isoformat(),
                "consommation": i,
            }
            for i in range(31 * 96)
        ]
        self.requests = []
        self.fail_offset = None
        self.page_size = "30"

    def response(self, session, request, **kwargs):
        """Simulate a filtered, paginated API response or a configured page error.

        Record the requested bounds and offset so tests can inspect them.
        """
        query = parse_qs(urlparse(request.url).query)
        bounds = re.findall(r"'([^']+)'", query["where"][0])
        lower, upper = [datetime.fromisoformat(value) for value in bounds]
        offset = int(query.get("offset", ["0"])[0])
        limit = int(query["limit"][0])
        self.requests.append((lower, upper, offset))
        rows = [
            row
            for row in self.rows
            if lower <= datetime.fromisoformat(row["date_heure"]) <= upper
        ]
        response = requests.Response()
        response.request = request
        response.url = request.url
        response.status_code = 400 if offset == self.fail_offset else 200
        response.headers["Content-Type"] = "application/json"
        response._content = json.dumps(
            {"total_count": len(rows), "results": rows[offset : offset + limit]}
            if response.status_code == 200
            else {"error": "deliberate test failure"}
        ).encode()
        return response

    def read(self, today, state=None, fixed_window=True):
        """Run an incremental sync against the simulated API and return messages.

        Use the supplied state for resumption. Unless fixed_window is false,
        set the cursor window to the 30 complete UTC days before today.
        """
        manifest_path = ROOT / "airbyte/eco2mix/manifest_incremental.yaml"
        manifest = yaml.safe_load(manifest_path.read_text())
        cursor = manifest["streams"][0]["incremental_sync"]
        if fixed_window:
            cursor["start_datetime"] = (today - timedelta(days=30)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
            cursor["end_datetime"] = (today - timedelta(seconds=1)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
        config = {"limit": self.page_size}
        source = ConcurrentDeclarativeSource(
            source_config=manifest, config=config, state=state
        )
        stream = source.discover(LOGGER, config).streams[0]
        self.assertIn(SyncMode.incremental, stream.supported_sync_modes)
        catalog = ConfiguredAirbyteCatalog(
            streams=[
                ConfiguredAirbyteStream(
                    stream=stream,
                    sync_mode=SyncMode.incremental,
                    destination_sync_mode=DestinationSyncMode.append,
                    cursor_field=["date_heure"],
                )
            ]
        )
        with patch.object(
            requests.Session, "send", autospec=True, side_effect=self.response
        ):
            messages = list(source.read(LOGGER, config, catalog, state))
        return messages

    def records_and_state(self, messages):
        """Extract records and the last checkpoint after checking for sync errors."""
        errors = [
            message.trace.error
            for message in messages
            if message.type == Type.TRACE and message.trace.error
        ]
        self.assertEqual(errors, [])
        records = [
            message.record.data for message in messages if message.type == Type.RECORD
        ]
        states = [message.state for message in messages if message.type == Type.STATE]
        self.assertTrue(states, "No checkpoint was emitted")
        return records, [states[-1]]


class OpenMeteoFixtures(unittest.TestCase):
    def setUp(self):
        """Create a sample weather response and reset simulated API settings."""
        self.requests = []
        self.status_code = 200
        self.payload = {
            "latitude": 45.8,
            "longitude": 4.83,
            "timezone": "GMT",
            "utc_offset_seconds": 0,
            "hourly_units": {"time": "iso8601", "temperature_2m": "°C"},
            "hourly": {
                "time": ["2024-01-31T00:00", "2024-01-31T01:00"],
                "temperature_2m": [3.5, None],
                "wind_speed_10m": [4.1, 5.2],
                "shortwave_radiation": [0.0, 0.0],
            },
        }

    def response(self, session, request, **kwargs):
        """Record request parameters and return the configured weather response."""
        self.requests.append(parse_qs(urlparse(request.url).query))
        response = requests.Response()
        response.request = request
        response.url = request.url
        response.status_code = self.status_code
        response.headers["Content-Type"] = "application/json"
        response._content = json.dumps(self.payload).encode()
        return response

    def read(self, clock):
        """Run a full-refresh sync with a controlled UTC clock and simulated API.

        Return the Airbyte messages emitted by the source.
        """
        manifest_path = ROOT / "airbyte/open_meteo/manifest.yaml"
        manifest = yaml.safe_load(manifest_path.read_text())
        config = {}
        with patch.dict(_ENVIRONMENT.globals, {"now_utc": clock}):
            source = ConcurrentDeclarativeSource(source_config=manifest, config=config)
            stream = source.discover(LOGGER, config).streams[0]
            self.assertIn(SyncMode.full_refresh, stream.supported_sync_modes)
            catalog = ConfiguredAirbyteCatalog(
                streams=[
                    ConfiguredAirbyteStream(
                        stream=stream,
                        sync_mode=SyncMode.full_refresh,
                        destination_sync_mode=DestinationSyncMode.overwrite,
                    )
                ]
            )
            with patch.object(
                requests.Session, "send", autospec=True, side_effect=self.response
            ):
                return list(source.read(LOGGER, config, catalog))
