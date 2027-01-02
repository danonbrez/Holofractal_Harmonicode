#!/usr/bin/env bash
set -Eeuo pipefail
umask 027

ROOT=${1:-$(pwd)}
PYTHON=${HHS_VALIDATE_PYTHON:-python3}
NATIVE=${HHS_VALIDATE_NATIVE:-1}
NODE_TESTS=${HHS_VALIDATE_NODE_TESTS:-1}
BOOT=${HHS_VALIDATE_BOOT:-1}
PORT=${HHS_CANDIDATE_PORT:-18080}
STAGE_TIMEOUT=${HHS_VALIDATE_STAGE_TIMEOUT_SECONDS:-900}
BOOT_TIMEOUT=${HHS_CANDIDATE_BOOT_TIMEOUT_SECONDS:-120}
LOG_FILE=${HHS_CANDIDATE_LOG_FILE:-/tmp/hhs-candidate-${PORT}.log}
PASS205_DB=${HHS_PASS205_CANDIDATE_DB:-/tmp/hhs-pass205-candidate-${PORT}.sqlite3}
PASS205_EVIDENCE=${HHS_PASS205_CANDIDATE_EVIDENCE:-/tmp/PASS205_PRODUCTION_VALIDATION_RECEIPT.json}
CANDIDATE_STATE_ROOT=${HHS_CANDIDATE_STATE_ROOT:-}
FILESYSTEM_LEDGER=${HHS_FILESYSTEM_LEDGER_CANDIDATE_PATH:-}
CANDIDATE_STATE_ROOT_OWNED=0
BUNDLE_MODE=${HHS_RUNTIME_OS_BUNDLE_MODE:-auto}
BUNDLE_SHA=${HHS_RUNTIME_OS_BUNDLE_SHA:-}
BUNDLE_ROOT=${HHS_RUNTIME_OS_BUNDLE_ROOT:-/var/lib/hhs/runtime-os}
BUNDLE_TOOL=${HHS_RUNTIME_OS_BUNDLE_TOOL:-$ROOT/deployment/digitalocean/guarded_auto_update/runtime-os-bundle.py}
RUNTIME_OS_ROOT=""
PRODUCTION_GATEWAY_ENTRYPOINT=hhs_backend.production_visual_server:app
APPLICATION_AUTHORITY_ENTRYPOINT=hhs_backend.runtime_os_application_server:app

cd "$ROOT"

run_stage() {
  local name=$1
  shift
  printf '==> %s\n' "$name"
  timeout --signal=TERM --kill-after=30s "$STAGE_TIMEOUT" "$@"
}

git diff --check
git status --short

run_stage "shell syntax" bash -n \
  deployment/digitalocean/guarded_auto_update/hhs-guarded-update.sh \
  deployment/digitalocean/guarded_auto_update/build-runtime-os.sh \
  deployment/digitalocean/guarded_auto_update/preserve-host-drift.sh \
  deployment/digitalocean/guarded_auto_update/validate-candidate.sh \
  deployment/digitalocean/guarded_auto_update/install.sh

python_files=(
  deployment/digitalocean/guarded_auto_update/runtime-os-bundle.py
  deployment/digitalocean/guarded_auto_update/normalize-service-permissions.py
)
for path in \
  hhs_backend/runtime_os_projection.py \
  hhs_backend/runtime_os_visual_server.py \
  hhs_backend/runtime_os_application_server.py \
  hhs_backend/runtime_os_application_server_full.py \
  hhs_backend/production_visual_server.py \
  hhs_backend/application_ide_server.py \
  hhs_backend/production_ide_server.py \
  hhs_backend/api/repository_history_routes.py \
  hhs_backend/api/pass205_continuation_routes.py \
  hhs_backend/runtime/hhs_pass205_continuation_runtime_v1.py \
  hhs_backend/runtime/hhs_pass205_accelerator_translation_v1.py \
  hhs_python/runtime/hhs_pass205_continuation_bridge.py \
  scripts/pass205_production_validation.py \
  tests/test_runtime_os_production_root.py \
  tests/test_hhs_pass205_continuation_runtime_v1.py; do
  [[ -f "$path" ]] && python_files+=("$path")
done
run_stage "python compilation" "$PYTHON" -m py_compile "${python_files[@]}"

if [[ "$NATIVE" == "1" && -f bin/post_compile ]]; then
  run_stage "native authority build" bash bin/post_compile
  [[ -s hhs_runtime/builds/libhhs_runtime.so ]] || {
    echo "native runtime library was not produced" >&2
    exit 1
  }
fi

if [[ -f hhs_runtime/c/hhs_pass205_continuation.c ]]; then
  run_stage "Pass 205 native continuation build" "$PYTHON" -c \
    'from hhs_python.runtime.hhs_pass205_native_linked_build_v1 import build_pass205_native_linked_library; print(build_pass205_native_linked_library(force=True))'
  [[ -s hhs_runtime/builds/libhhs_pass205_continuation.so ]] || {
    echo "Pass 205 continuation library was not produced" >&2
    exit 1
  }
fi

pytest_targets=()
for path in \
  tests/test_hhs_guarded_auto_update_contract_v1.py \
  tests/test_hhs_production_service_permissions_v2.py \
  tests/test_hhs_full_application_ide_root_v1.py \
  tests/test_hhs_repository_history_surface_v1.py \
  tests/test_hhs_pass205_continuation_runtime_v1.py; do
  [[ -f "$path" ]] && pytest_targets+=("$path")
done
if ((${#pytest_targets[@]})); then
  run_stage "production integration tests" "$PYTHON" -m pytest -q "${pytest_targets[@]}"
fi

if [[ -f scripts/pass205_production_validation.py ]]; then
  rm -f "$PASS205_DB" "$PASS205_DB-wal" "$PASS205_DB-shm" "$PASS205_EVIDENCE"
  run_stage \
    "Pass 205 deterministic production receipt" \
    env PYTHONPATH="$ROOT" HHS_PASS205_DB="$PASS205_DB" \
    "$PYTHON" scripts/pass205_production_validation.py \
      --db "$PASS205_DB" \
      --evidence "$PASS205_EVIDENCE"
  grep -Fq 'HHS_PASS_205_DETERMINISTIC_MULTIMODAL_CONTINUATION_RUNTIME_VERIFIED' "$PASS205_EVIDENCE"
  grep -Fq '1259712' "$PASS205_EVIDENCE"
fi

if [[ "$NODE_TESTS" == "1" && -d applications/holofractal_harmonizer && -x "$(command -v node || true)" ]]; then
  pushd applications/holofractal_harmonizer >/dev/null
  node_files=(
    src/application-templates.mjs
    src/application-studio.mjs
    src/deployable-app-compiler.mjs
    src/integrated-assistant.mjs
    src/integrated-workbench.mjs
    src/intuitive-ide.mjs
  )
  for path in "${node_files[@]}"; do
    [[ -f "$path" ]] && run_stage "node syntax $path" node --check "$path"
  done
  node_tests=()
  for path in \
    tests/application.studio.test.mjs \
    tests/intuitive.ide.test.mjs \
    tests/integrated.workbench.test.mjs \
    tests/project.lifecycle.test.mjs; do
    [[ -f "$path" ]] && node_tests+=("$path")
  done
  if ((${#node_tests[@]})); then
    run_stage "inherited application studio tests" node --test "${node_tests[@]}"
  fi
  popd >/dev/null
fi

candidate_sha=$(git rev-parse HEAD)
case "$BUNDLE_MODE" in
  prebuilt)
    [[ -n "$BUNDLE_SHA" ]] || { echo "HHS_RUNTIME_OS_BUNDLE_SHA is required in prebuilt mode" >&2; exit 1; }
    [[ "$BUNDLE_SHA" == "$candidate_sha" ]] || {
      echo "Runtime OS bundle SHA does not match candidate: $BUNDLE_SHA != $candidate_sha" >&2
      exit 1
    }
    [[ -f "$BUNDLE_TOOL" ]] || { echo "Runtime OS bundle tool missing: $BUNDLE_TOOL" >&2; exit 1; }
    incoming="$BUNDLE_ROOT/incoming/$BUNDLE_SHA"
    archive="$incoming/runtime-os.tar.gz"
    manifest="$incoming/manifest.json"
    [[ -s "$archive" && -s "$manifest" ]] || {
      echo "prebuilt Runtime OS bundle missing for $BUNDLE_SHA under $incoming" >&2
      exit 1
    }
    printf '==> verified prebuilt Runtime OS bundle\n'
    RUNTIME_OS_ROOT=$(
      "$PYTHON" "$BUNDLE_TOOL" stage \
        --root "$BUNDLE_ROOT" \
        --archive "$archive" \
        --manifest "$manifest" \
        --expected-sha "$BUNDLE_SHA"
    )
    "$PYTHON" "$BUNDLE_TOOL" verify --root "$BUNDLE_ROOT" --expected-sha "$BUNDLE_SHA" >/dev/null
    ;;
  auto|source)
    run_stage \
      "canonical Runtime OS source build" \
      bash deployment/digitalocean/guarded_auto_update/build-runtime-os.sh "$ROOT"
    RUNTIME_OS_ROOT="$ROOT/hhs_gui/dist"
    ;;
  *)
    echo "unsupported HHS_RUNTIME_OS_BUNDLE_MODE: $BUNDLE_MODE" >&2
    exit 1
    ;;
esac

[[ -s "$RUNTIME_OS_ROOT/index.html" && -d "$RUNTIME_OS_ROOT/assets" ]] || {
  echo "validated Runtime OS root is incomplete: $RUNTIME_OS_ROOT" >&2
  exit 1
}
grep -Fq 'HHS Visual Runtime OS Workspace' "$RUNTIME_OS_ROOT/index.html"
printf 'HHS_RUNTIME_OS_CANDIDATE_ASSET_ROOT=%s\n' "$RUNTIME_OS_ROOT"

if [[ "$BOOT" == "1" ]]; then
  if [[ -z "$CANDIDATE_STATE_ROOT" ]]; then
    CANDIDATE_STATE_ROOT=$(mktemp -d "/tmp/hhs-candidate-state-${PORT}-XXXXXX")
    CANDIDATE_STATE_ROOT_OWNED=1
  else
    install -d -m 0700 "$CANDIDATE_STATE_ROOT"
  fi
  if [[ -z "$FILESYSTEM_LEDGER" ]]; then
    FILESYSTEM_LEDGER="$CANDIDATE_STATE_ROOT/hhs_filesystem_ledger.json"
  fi

  repo_root_abs=$("$PYTHON" -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$ROOT")
  filesystem_ledger_abs=$("$PYTHON" -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$FILESYSTEM_LEDGER")
  case "$filesystem_ledger_abs" in
    "$repo_root_abs"|"$repo_root_abs"/*)
      echo "candidate filesystem ledger must be external to repository checkout: $filesystem_ledger_abs" >&2
      [[ "$CANDIDATE_STATE_ROOT_OWNED" == "1" ]] && rm -rf "$CANDIDATE_STATE_ROOT"
      exit 1
      ;;
  esac
  install -d -m 0700 "$(dirname "$filesystem_ledger_abs")"

  TRACKED_FILESYSTEM_LEDGER="$ROOT/data/runtime/hhs_filesystem_ledger.json"
  if [[ -e "$TRACKED_FILESYSTEM_LEDGER" ]]; then
    tracked_filesystem_ledger_before="present:$(git hash-object "$TRACKED_FILESYSTEM_LEDGER")"
  else
    tracked_filesystem_ledger_before="absent"
  fi

  : >"$LOG_FILE"
  env -u HHS_RUNTIME_OS_ROOT \
    HHS_RUNTIME_OS_ASSET_ROOT="$RUNTIME_OS_ROOT" \
    HHS_PASS205_DB="$PASS205_DB" \
    HHS_FILESYSTEM_LEDGER_PATH="$filesystem_ledger_abs" \
    "$PYTHON" -m uvicorn "$PRODUCTION_GATEWAY_ENTRYPOINT" \
      --host 127.0.0.1 --port "$PORT" --workers 1 --log-level info \
      >"$LOG_FILE" 2>&1 &
  server_pid=$!
  cleanup() {
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    if [[ "$CANDIDATE_STATE_ROOT_OWNED" == "1" ]]; then
      rm -rf "$CANDIDATE_STATE_ROOT"
    fi
  }
  fail_with_log() {
    cat "$LOG_FILE" >&2 || true
    cleanup
    exit 1
  }
  trap cleanup EXIT

  ready=0
  for _ in $(seq 1 "$BOOT_TIMEOUT"); do
    if curl --max-time 10 --fail --silent "http://127.0.0.1:${PORT}/api/system/status" >/tmp/hhs-candidate-status.json 2>/dev/null; then
      ready=1
      break
    fi
    if ! kill -0 "$server_pid" 2>/dev/null; then
      break
    fi
    sleep 1
  done
  [[ "$ready" == "1" ]] || fail_with_log

  curl --max-time 10 --fail --silent "http://127.0.0.1:${PORT}/" >/tmp/hhs-candidate-root.html || fail_with_log
  grep -Fq 'HHS Visual Runtime OS Workspace' /tmp/hhs-candidate-root.html || fail_with_log
  # Probe bounded application liveness before aggregate diagnostic/status surfaces.
  curl --max-time 10 --fail --silent "http://127.0.0.1:${PORT}/api/health" >/tmp/hhs-candidate-health.json || fail_with_log
  # Verify final public-root authority before slower product/pass probes.
  curl --max-time 10 --fail --silent "http://127.0.0.1:${PORT}/api/interface/status" >/tmp/hhs-candidate-interface.json || fail_with_log
  curl --max-time 15 --fail --silent "http://127.0.0.1:${PORT}/api/product/health" >/tmp/hhs-candidate-product-health.json || fail_with_log
  curl --max-time 30 --fail --silent "http://127.0.0.1:${PORT}/api/v1/pass174/status" >/tmp/hhs-candidate-pass174.json || fail_with_log
  curl --max-time 10 --fail --silent "http://127.0.0.1:${PORT}/api/runtime/repository/health" >/tmp/hhs-candidate-repository.json || fail_with_log
  curl --max-time 10 --fail --silent "http://127.0.0.1:${PORT}/api/runtime/workspace/session" >/tmp/hhs-candidate-workspace.json || fail_with_log
  curl --max-time 30 --fail --silent "http://127.0.0.1:${PORT}/api/runtime/continuation/status" >/tmp/hhs-candidate-pass205.json || fail_with_log
  curl --max-time 30 --fail --silent "http://127.0.0.1:${PORT}/api/runtime/continuation/studio" >/tmp/hhs-candidate-pass205-studio.html || fail_with_log

  EXPECTED_RUNTIME_OS_ASSET_ROOT="$RUNTIME_OS_ROOT" "$PYTHON" - <<'PY'
import json
import os
from pathlib import Path
for path in (
    "/tmp/hhs-candidate-status.json",
    "/tmp/hhs-candidate-health.json",
    "/tmp/hhs-candidate-product-health.json",
    "/tmp/hhs-candidate-pass174.json",
    "/tmp/hhs-candidate-interface.json",
    "/tmp/hhs-candidate-repository.json",
    "/tmp/hhs-candidate-workspace.json",
    "/tmp/hhs-candidate-pass205.json",
):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit(f"non-object candidate response: {path}")
interface = json.loads(Path("/tmp/hhs-candidate-interface.json").read_text(encoding="utf-8"))
if interface.get("interface") != "HHS_VISUAL_RUNTIME_OS_WORKSPACE":
    raise SystemExit("candidate did not select Runtime OS interface")
if interface.get("legacy_harmonizer_is_public_root") is not False:
    raise SystemExit("candidate re-promoted legacy Harmonizer")
expected_asset_root = Path(os.environ["EXPECTED_RUNTIME_OS_ASSET_ROOT"]).resolve()
actual_asset_root = Path(str(interface.get("asset_root", ""))).resolve()
if actual_asset_root != expected_asset_root:
    raise SystemExit(
        f"candidate Runtime OS asset authority mismatch: actual={actual_asset_root} expected={expected_asset_root}"
    )
repository = json.loads(Path("/tmp/hhs-candidate-repository.json").read_text(encoding="utf-8"))
if repository.get("schema") != "HHS_REPOSITORY_HISTORY_LIVENESS_V1":
    raise SystemExit("candidate repository liveness route returned unexpected schema")
if repository.get("ok") is not True or repository.get("frontend_is_authority") is not False:
    raise SystemExit("candidate repository liveness route violated read-only authority boundary")
workspace = json.loads(Path("/tmp/hhs-candidate-workspace.json").read_text(encoding="utf-8"))
if "project" not in workspace and "objects" not in workspace:
    raise SystemExit("candidate workspace session route is not the production workspace surface")
product = json.loads(Path("/tmp/hhs-candidate-product-health.json").read_text(encoding="utf-8"))
if "runtime" not in product or "assistant" not in product:
    raise SystemExit("candidate product health route is not the production product surface")
runtime_health = product.get("runtime") or {}
assistant_health = product.get("assistant") or {}
if runtime_health.get("ok") is not True:
    raise SystemExit(f"candidate runtime authority is not online: {runtime_health}")
if assistant_health.get("ok") is not True or assistant_health.get("online") is not True:
    raise SystemExit(f"candidate assistant authority is not online: {assistant_health}")
if assistant_health.get("selected_provider_id") != "provider:hhs.local.text":
    raise SystemExit(f"candidate deployment liveness did not prove native assistant: {assistant_health}")
if assistant_health.get("deployment_liveness_scope") != "NATIVE_HHS_LOCAL_EXECUTABLE_AUTHORITY":
    raise SystemExit(f"candidate assistant liveness scope drifted: {assistant_health}")
if assistant_health.get("optional_provider_health_deferred") is not True:
    raise SystemExit(f"candidate assistant liveness reintroduced optional provider coupling: {assistant_health}")
pass174 = json.loads(Path("/tmp/hhs-candidate-pass174.json").read_text(encoding="utf-8"))
if not pass174.get("classification"):
    raise SystemExit("candidate Pass 174 status route did not return runtime classification")
pass205 = json.loads(Path("/tmp/hhs-candidate-pass205.json").read_text(encoding="utf-8"))
payload = pass205.get("payload", pass205)
if payload.get("state_bits") != 5184:
    raise SystemExit("Pass 205 hosted state width mismatch")
if payload.get("hydration_projection_count") != 1259712:
    raise SystemExit("Pass 205 hosted q-address count mismatch")
if payload.get("projection_channel_count") != 32:
    raise SystemExit("Pass 205 hosted projection channel mismatch")
studio = Path("/tmp/hhs-candidate-pass205-studio.html").read_text(encoding="utf-8")
if "VM5184 × G243" not in studio or "Advance committed state" not in studio:
    raise SystemExit("Pass 205 visual studio surface incomplete")
PY

  if [[ -e "$TRACKED_FILESYSTEM_LEDGER" ]]; then
    tracked_filesystem_ledger_after="present:$(git hash-object "$TRACKED_FILESYSTEM_LEDGER")"
  else
    tracked_filesystem_ledger_after="absent"
  fi
  if [[ "$tracked_filesystem_ledger_after" != "$tracked_filesystem_ledger_before" ]]; then
    echo "candidate validation mutated tracked filesystem ledger" >&2
    fail_with_log
  fi

  cleanup
  trap - EXIT
fi

printf 'Candidate validation passed at %s with Runtime OS %s\n' "$candidate_sha" "$RUNTIME_OS_ROOT"
