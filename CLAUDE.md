# docker-py push error test

## Purpose

Reproduce and prove that docker-py's `push()` silently swallows registry errors when a token expires mid-push. The Docker daemon commits to HTTP 200 before the push completes, so registry-side failures (401, etc.) are only reported as `{"error": ...}` JSON events in the streaming response body — not as HTTP errors or Python exceptions.

## Key findings

- `docker/api/image.py:495` — `_raise_for_status` only checks the daemon's HTTP status (always 200 once streaming starts)
- `moby/moby daemon/server/router/image/image_routes.go:233-238` — if output has been flushed, errors are written to the body via `FormatError`, not as HTTP status codes
- Callers that discard the return value of `push()` will never see registry errors

## How to run

1. `pip install -r requirements.txt`
2. Build the image: `./test_prep.sh` (generates layer files + docker build + tag)
3. Set env vars: `APOLLO_USER`, `APOLLO_TOKEN`, and optionally `APOLLO_REGISTRY`, `APOLLO_REPO`, `APOLLO_TAG`
4. `python test_push_error.py` (or `test_push_no_error.py` to see silent failure)
5. When `UPLOADING` lines appear, revoke the token on Apollo's OAuth2 provider
6. Observe error raised in `test_push_error.py`; observe false success in `test_push_no_error.py`
7. Use the printed curl (with a fresh token) to verify the image is NOT in the registry

## Files

- `test_prep.sh` — generates 10 x 10MB random layer files (fresh each run) and builds+tags the Docker image
- `test_push_error.py` — pushes with `stream=True, decode=True`, raises on error events
- `test_push_no_error.py` — pushes without inspecting the stream, declares success (demonstrates the silent failure)
- `Dockerfile` — 10-layer image to ensure push takes long enough to revoke the token mid-flight
- `requirements.txt` — python dependencies

## Fix pattern

```python
resp = client.images.push(repo, tag=tag, stream=True, decode=True)
for event in resp:
    error_detail = event.get("errorDetail", {}).get("message")
    if error_detail:
        raise RuntimeError(f"Push failed: {error_detail}")
```
