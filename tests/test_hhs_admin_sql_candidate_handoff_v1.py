"""Real signed client -> host Lane 5 -> admin API -> durable candidate -> replay."""
import asyncio
from hashlib import sha256
import os
from pathlib import Path
import secrets
import tempfile
import unittest
from unittest.mock import patch

from fastapi import FastAPI
import httpx

from hhs_backend import lane5_ingress_gateway as gateway
from hhs_backend.api import hhs_admin_source_stream_routes_v1 as routes
from hhs_backend.runtime.hhs_admin_sql_stream_staging_v1 import AdminStreamStaging
from hhs_backend.runtime.hhs_pass220_lane5_enrs_core_source_discovery_v1 import PILLARS
from hhs_runtime.pass219.vm81_rna_bigint_execution_binding_probe import build_execution_cases
from hhs_runtime.pass220.application_vm_control_plane import ApplicationVMControlPlane

BASE = "/api/runtime/admin-source-stream/uploads"
ROOT = Path(__file__).resolve().parents[1]
WITNESS = {
    "P": 4, "p": 3, "q": 5, "delta": 1, "A": 16, "B": 16,
    "cell81": 41, "left_basis8": 0, "right_basis8": 1, "previous_hash72": "0" * 72,
}


class TestCandidateHandoff(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(temp) / "private"
        self.enterContext(patch.dict(os.environ, {
            "HHS_APPLICATION_VM_STATE_ROOT": str(Path(temp) / "vm"),
            "HHS_PASS190_DATABASE": str(Path(temp) / "control.sqlite3"),
            "HHS_PASS190_CAPABILITY_SECRET": secrets.token_hex(48),
            "HHS_ADMIN_SQL_STAGING_ROOT": str(self.root),
        }))
        self.auth = ApplicationVMControlPlane.from_environment()
        self.enterContext(patch.object(routes, "_STAGING", None))
        self.addCleanup(lambda: routes._STAGING.close() if routes._STAGING else None)
        app = FastAPI()
        app.include_router(routes.router)
        backend = await self.enterAsyncContext(httpx.AsyncClient(transport=httpx.ASGITransport(app=app)))
        # Replace just the network hops. Both host and source mediation run native code.
        self.enterContext(patch.object(gateway.app.state, "http_client", backend, create=True))
        self.enterContext(patch.object(gateway.app.state, "lane5_lock", asyncio.Lock(), create=True))
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=gateway.app), base_url="http://localhost",
        ))
        self.headers = self.capability("owner")

    def capability(self, principal, scope="admin.source.upload"):
        token = self.auth.issue_token(principal=principal, scopes=[scope])
        return {"Authorization": "HHS-Capability " + token}

    async def request(self, method, path, expected=200, **kwargs):
        kwargs.setdefault("headers", self.headers)
        response = await self.client.request(method, path, **kwargs)
        self.assertEqual(response.status_code, expected, response.text[:200])
        self.assertEqual(response.headers["x-hhs-lane5-ingress"], "mediated")
        if "/handoffs" in path and expected == 200:
            self.assertEqual(response.headers["cache-control"], "no-store")
        return response

    async def stage(self, source):
        row = await self.request("POST", BASE, json={"source_name": "renamed.bin"})
        path = BASE + "/" + row.json()["upload_id"]
        for i in range(0, len(source), 131071):
            await self.request("PATCH", path, params={"offset": i}, content=source[i:i + 131071])
        await self.request("POST", path + "/finalize", json={"expected_sha256": sha256(source).hexdigest()})
        return path

    def restart(self):
        routes._STAGING.close()
        routes._STAGING = AdminStreamStaging(self.root)

    async def roundtrip(self, source, body):
        path = await self.stage(source)
        created = (await self.request("POST", path + "/handoffs", json=body)).json()
        self.assertFalse(created["replayed"])
        self.assertEqual(created["source_sha256"], sha256(source).hexdigest())
        self.assertEqual(created["source_bytes"], len(source))
        self.assertEqual(created["upload_id"], path.rsplit("/", 1)[1])
        self.assertIsInstance(created["selected_address"], str)
        self.assertIsInstance(created["route_receipt_signature64"], str)
        self.assertNotIn("witness", created)
        self.restart()
        saved = path + "/handoffs/" + created["handoff_sha256"]
        replay = (await self.request("GET", saved)).json()
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["admission"], "OPEN")
        self.assertTrue(replay["candidate_only"])
        self.assertFalse(replay["source_to_witness_authorized_provenance"])
        self.assertFalse(replay["preflight"]["authorized_parent_hash216_bound"])
        for record in (replay, replay["preflight"]):
            self.assertEqual(record["source_sha256"], created["source_sha256"])
            self.assertFalse(record["signed_vm81_admission_performed"])
            self.assertFalse(record["canonical_hash216_admitted"])
        for key in created.keys() - {"preflight", "replayed", "repository_file"}:
            self.assertEqual(created[key], replay[key])
        self.assertEqual((await self.request("GET", path + "/source")).content, source)
        return replay

    async def test_all_typed_frames_native_association_and_replay(self):
        cases = build_execution_cases()
        self.assertEqual(len(cases), 12)
        for case in cases:
            result = await self.roundtrip(case["raw_bytes"], {"witness": WITNESS})
            self.assertTrue(result["typed_frame_recognized"])
            self.assertTrue(result["native_uqcel_validated"])
            self.assertEqual(len(result["candidate_association_sha256"]), 64)
            self.assertIsNone(result["matched_pillar"])

    async def test_core_sources_identified_by_content_and_arbitrary_bytes_preserved(self):
        for role, rel in PILLARS:
            result = await self.roundtrip((ROOT / rel).read_bytes(), {})
            self.assertEqual(result["matched_pillar"], role)
            self.assertTrue(result["core_inventory_complete"])
            if os.environ.get("HHS_LANE5_REPOSITORY_HYDRATION_DB"):
                row = result["repository_file"]
                self.assertEqual(row["state"], "MATCHED", rel)
                self.assertEqual(len(row["file_hash216"]), 216)
                self.assertTrue(row["candidate_only"])
                self.assertFalse(row["execution_authority"])
            else:
                self.assertEqual(result["repository_file"], {"state": "UNCONFIGURED"})
            self.assertFalse(result["typed_frame_recognized"])
            self.assertFalse(result["native_uqcel_validated"])
            self.assertIsNone(result["candidate_association_sha256"])
        result = await self.roundtrip(b"\0arbitrary\xff" * 93, {})
        self.assertIsNone(result["matched_pillar"])
        self.assertEqual(result["repository_file"], {"state": "UNMATCHED"})

    async def test_no_inferred_witness_or_client_authority(self):
        pending = (await self.request("POST", BASE, json={"source_name": "frame"})).json()
        await self.request("POST", BASE + "/" + pending["upload_id"] + "/handoffs", 409, json={})
        path = await self.stage(build_execution_cases()[0]["raw_bytes"])
        for wrong in (True, 4.0, "4", 5):
            await self.request("POST", path + "/handoffs", 409, json={"witness": dict(WITNESS, P=wrong)})
        await self.request("POST", path + "/handoffs", 422, json={"authorized_parent_hash216_bound": True})
        await self.request("POST", path + "/handoffs", 403, json={}, headers={})
        self.assertEqual(routes._STAGING.db.execute("SELECT count(*) FROM candidate_handoffs").fetchone()[0], 0)
        row = (await self.request("POST", path + "/handoffs", json={})).json()
        self.assertTrue(row["typed_frame_recognized"])
        self.assertFalse(row["native_uqcel_validated"])
        self.assertIsNone(row["candidate_association_sha256"])

    async def test_custody_drift_wrong_upload_and_wrong_owner_rejected(self):
        path = await self.stage(b"same")
        other = await self.stage(b"same")
        a = (await self.request("POST", path + "/handoffs", json={})).json()
        b = (await self.request("POST", path + "/handoffs", json={})).json()
        self.assertEqual(a["handoff_sha256"], b["handoff_sha256"])
        suffix = "/handoffs/" + a["handoff_sha256"]
        await self.request("GET", other + suffix, 409)
        await self.request("GET", path + suffix, 409, headers=self.capability("other"))
        await self.request("GET", path + suffix, 403, headers=self.capability("owner", "vm.inspect"))
        await self.request("GET", path + suffix, 403, headers={})
        with routes._STAGING.db as db:
            db.execute("UPDATE candidate_handoffs SET evidence=?", (b"{}",))
        await self.request("GET", path + suffix, 409)
        await self.request("POST", path + "/handoffs", 409, json={})
        self.assertEqual((await self.request("GET", path + "/source")).content, b"same")

    async def test_replay_refuses_changed_blob_or_changed_core_match(self):
        path = await self.stage((ROOT / "AGENTS.md").read_bytes())
        a = (await self.request("POST", path + "/handoffs", json={})).json()
        replay = path + "/handoffs/" + a["handoff_sha256"]
        with patch("hhs_backend.runtime.hhs_admin_sql_candidate_handoff_v1.ROOT", self.root):
            await self.request("GET", replay, 409)
        blob = routes._STAGING.read_staged(a["upload_id"], "owner")
        blob.chmod(0o600)
        blob.write_bytes(b"X" * a["source_bytes"])
        await self.request("GET", replay, 409)
