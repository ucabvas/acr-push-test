"""
Demonstrates that discarding push() output silently swallows registry errors.

This script does NOT inspect the push stream for errors — it just calls push()
and declares success, exactly as naive callers do. Compare with test_push_error.py
to see the difference.

Setup: run ./test_prep.sh first, then set APOLLO_USER and APOLLO_TOKEN.
"""

import os
import sys
import docker

REGISTRY = os.environ.get("APOLLO_REGISTRY", "vendor-eng-dev-1.palantirapollo.com")
REPO = os.environ.get("APOLLO_REPO", "com.docker.test/platform/push-test")
TAG = os.environ.get("APOLLO_TAG", "v1.0.0")
USERNAME = os.environ.get("APOLLO_USER")
TOKEN = os.environ.get("APOLLO_TOKEN")

FULL_IMAGE = f"{REGISTRY}/{REPO}:{TAG}"


def main():
    if not USERNAME or not TOKEN:
        print("ERROR: Set APOLLO_USER and APOLLO_TOKEN environment variables")
        sys.exit(1)

    client = docker.from_env()

    print(f"Logging in to {REGISTRY}...")
    client.login(username=USERNAME, password=TOKEN, registry=REGISTRY)
    print("Login successful")

    print(f"Pushing {FULL_IMAGE}...")
    print(">>> WAIT A FEW SECONDS FOR THE FIRST LAYER TO GET UPLOADED, AND THEN REVOKE THE TOKEN <<<\n")

    client.images.push(f"{REGISTRY}/{REPO}", tag=TAG)

    print("\nPush returned successfully!")
    print("SUCCESS: Image pushed with no errors reported.")
    print("\n(But was it really pushed? Verify with the curl below.)")
    print("NOTE: You need a NEW token (the old one was revoked during the test).")
    print(f"  export NEW_TOKEN=<your-new-token>")
    print(f'  curl -H "Accept: application/vnd.oci.image.manifest.v1+json" \\')
    print(f'    -H "Authorization: Bearer $NEW_TOKEN" \\')
    print(f'    "https://{REGISTRY}/v2/{REPO}/manifests/{TAG}"')


if __name__ == "__main__":
    main()
