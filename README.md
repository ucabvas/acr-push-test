# docker-py push() silently swallows registry errors

## The problem

When a registry-side error occurs mid-push (e.g. token expiry), the Docker daemon has already committed to HTTP 200 on the streaming response. The error is reported only as a `{"error": ...}` JSON event in the response body. `docker-py`'s `push()` does not raise an exception — callers that discard the return value will never know the push failed.

## Prerequisites

```bash
pip install -r requirements.txt
export APOLLO_USER=<your-service-user>
export APOLLO_TOKEN=<your-oauth2-token>
# optional overrides:
export APOLLO_REGISTRY=vendor-eng-dev-1.palantirapollo.com
export APOLLO_REPO=com.docker.test/platform/push-test
export APOLLO_TAG=v1.0.0
```

## Test sequence

Run all three tests in order. Bump `APOLLO_TAG` between runs so each push has fresh layers.

---

### Test 1: Silent failure (token revoked, no error reported)

Proves that `push()` returns successfully even when the registry rejects layers mid-push.

```bash
export APOLLO_TAG=v0.0.1
./test_prep.sh
python test_push_no_error.py
```

1. Wait for output to show the push has started.
2. Revoke the token on Apollo's OAuth2 provider.
3. Observe the script prints **"SUCCESS: Image pushed with no errors reported."**
4. Get a new token and verify the image does **not** exist in the registry:

```bash
export NEW_TOKEN=<your-new-token>
curl -s -o /dev/null -w "%{http_code}" \
  -H "Accept: application/vnd.oci.image.manifest.v1+json" \
  -H "Authorization: Bearer $NEW_TOKEN" \
  "https://$APOLLO_REGISTRY/v2/$APOLLO_REPO/manifests/$APOLLO_TAG"
```

Expected: **404** (or 401/MANIFEST_UNKNOWN) — the image was never pushed, but the script said it was.

---

### Test 2: Detected failure (token revoked, error raised)

Proves that streaming + error checking catches the registry error.

```bash
export APOLLO_TAG=v0.0.2
export APOLLO_TOKEN=<fresh-token>
./test_prep.sh
python test_push_error.py
```

1. Wait for `STREAM:` lines to appear showing layer uploads in progress.
2. Revoke the token on Apollo's OAuth2 provider.
3. Observe the script raises **`RuntimeError: Push failed: ...`**

No curl needed — the error is caught and surfaced.

---

### Test 3: Successful push (no revocation, image arrives)

Proves the happy path works and the verification curl confirms the image landed.

```bash
export APOLLO_TAG=v0.0.3
export APOLLO_TOKEN=<fresh-token>
./test_prep.sh
python test_push_error.py
```

1. Let the push complete without revoking the token.
2. Observe **"Push completed without error."**
3. Verify the image exists in the registry:

```bash
curl -s -o /dev/null -w "%{http_code}" \
  -H "Accept: application/vnd.oci.image.manifest.v1+json" \
  -H "Authorization: Bearer $APOLLO_TOKEN" \
  "https://$APOLLO_REGISTRY/v2/$APOLLO_REPO/manifests/$APOLLO_TAG"
```

Expected: **200** — the image is there.

---

## The fix

Always consume the push stream and check for error events:

```python
resp = client.images.push(repo, tag=tag, stream=True, decode=True)
for event in resp:
    error_detail = event.get("errorDetail", {}).get("message")
    if error_detail:
        raise RuntimeError(f"Push failed: {error_detail}")
```
