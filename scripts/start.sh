#!/bin/bash
set -e

echo "1. Checking abctl..."
if ! command -v abctl &> /dev/null; then
    echo "abctl is not installed. Installing..."
    curl -LsfS https://get.airbyte.com | bash -
fi

echo "2. Starting Airbyte in Docker..."
abctl local install --values ./infra/airbyte/values.yaml

echo "3. Retrieving credentials:"
abctl local credentials