#!/usr/bin/env bash
set -euo pipefail

REGISTRY="${APOLLO_REGISTRY:-vendor-eng-dev-1.palantirapollo.com}"
REPO="${APOLLO_REPO:-com.docker.test/platform/push-test}"
TAG="${APOLLO_TAG:-v1.0.0}"
FULL_IMAGE="${REGISTRY}/${REPO}:${TAG}"
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Generating 10 x 10MB layer files - Fresh ones every time to avoid docker caching ==="
for i in $(seq -w 1 10); do
    f="${DIR}/layer${i}"
    dd if=/dev/urandom of="$f" bs=1M count=10 2>/dev/null
    echo "  layer${i} created"
done

echo "=== Building ${FULL_IMAGE} ==="
docker build -t "${FULL_IMAGE}" "${DIR}"
echo "=== Build complete ==="
echo "Image ready: ${FULL_IMAGE}"
