"""
Test to prove that docker-py push() silently swallows registry errors.

Setup:
  1. Run ./test_prep.sh to generate layers and build the image.
  2. Set APOLLO_USER and APOLLO_TOKEN env vars.
  3. Run: python test_push_error.py
  4. When you see UPLOADING lines, revoke the token on Apollo's OAuth2 provider.
  5. Observe the error event in the stream output.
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
    print(">>> REVOKE THE TOKEN ON APOLLO WHEN YOU SEE 'UPLOADING' LINES <<<\n")

    resp = client.images.push(
        f"{REGISTRY}/{REPO}",
        tag=TAG,
        stream=True,
        decode=True,
    )

    for event in resp:
        print(f"STREAM: {event}")
        error_detail = event.get("errorDetail", {}).get("message")
        if error_detail:
            raise RuntimeError(f"Push failed: {error_detail}")

    print("\nPush completed without error.")

    print("\n--- Verify whether the image actually landed in the registry ---")
    print("NOTE: You might need a NEW token if the old one was revoked during the test.")
    print(f"  export NEW_TOKEN=<your-new-token>")
    print(f'  curl -H "Accept: application/vnd.oci.image.manifest.v1+json" \\')
    print(f'    -H "Authorization: Bearer $NEW_TOKEN" \\')
    print(f'    "https://{REGISTRY}/v2/{REPO}/manifests/{TAG}"')


if __name__ == "__main__":
    main()
