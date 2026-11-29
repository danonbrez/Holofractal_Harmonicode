"""Regression tests for byte-exact, non-buffered native HTTP ingress mediation."""
import asyncio
from hashlib import sha256
import tempfile
import unittest
from types import SimpleNamespace

from hhs_backend import lane5_ingress_gateway as gateway


class VerifyingNativeMediator:
    def __init__(self):
        self.envelopes = []

    def mediate_workload(self, envelope):
        self.envelopes.append(envelope)
        return {
            "workload_sha256": envelope.workload_sha256.hex(),
            "workload_byte_count": envelope.byte_count,
            "route_receipt_signature64": 1,
            "candidate_only": True,
            "canonical_vm81_mutation_authority": False,
            "canonical_hash216_authority": False,
            "requires_signed_environmental_vm81_admission": True,
        }


class TestNativeHTTPStream(unittest.TestCase):
    def test_native_stream_matches_exact_previous_framing(self):
        original = gateway._mediator
        stub = VerifyingNativeMediator()
        gateway._mediator = stub
        try:
            async def exercise(payload):
                app = SimpleNamespace(state=SimpleNamespace(lane5_lock=asyncio.Lock()))
                with tempfile.TemporaryFile(mode="w+b") as spool:
                    for offset in range(0, len(payload), 648):
                        spool.write(payload[offset:offset + 648])
                    spool.flush()
                    return await gateway._mediate_file_async(
                        app, spool=spool, body_bytes=len(payload),
                        transport=b"http", method=b"POST",
                        raw_path=b"/api/runtime/storage-training/files",
                        query_string=b"x=1", headers=[(b"content-type", b"application/octet-stream")],
                        provenance="regression",
                    )
            for data in (b"", b"abc", bytes(range(256)) * 3, bytes(range(256)) * 1025):
                result = asyncio.run(exercise(data))
                prior = gateway.serialize_environmental_ingress(
                    transport=b"http", method_or_opcode=b"POST",
                    raw_path=b"/api/runtime/storage-training/files",
                    query_string=b"x=1", headers=[(b"content-type", b"application/octet-stream")],
                    payload=data,
                )
                self.assertEqual(result["workload_sha256"], sha256(prior).hexdigest())
                self.assertEqual(result["workload_byte_count"], len(prior))
        finally:
            gateway._mediator = original

    def test_stream_does_not_call_request_body(self):
        import inspect
        source = inspect.getsource(gateway._http_proxy)
        self.assertIn("request.stream()", source)
        self.assertNotIn("request.body()", source)
        self.assertIn("_mediate_file_async", source)
        self.assertLess(source.index("_mediate_file_async"), source.index("http_client.send"))

    def test_native_rejection_and_runtime_failure_are_not_vm81_proofs(self):
        import httpx
        from unittest.mock import patch

        async def invoke(failure):
            gateway.app.state.lane5_lock = asyncio.Lock()
            transport = httpx.ASGITransport(app=gateway.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://example.test") as client:
                with patch.object(gateway, "_mediate_file_async", side_effect=failure):
                    return await client.post("/test", content=b"legacy payload")

        from hhs_python.runtime.hhs_pass219_lane5_unbounded_workload_scaling_bridge import (
            Lane5NativeCandidateUnresolved,
        )
        unresolved = asyncio.run(invoke(Lane5NativeCandidateUnresolved(7, 1)))
        self.assertEqual(unresolved.status_code, 503)
        self.assertEqual(unresolved.headers["x-hhs-lane5-ingress"], "routing-unresolved")
        self.assertEqual(unresolved.headers["x-hhs-lane5-native-status"], "7")
        self.assertEqual(unresolved.headers["x-hhs-vm81-admission"], "not-performed")
        self.assertNotIn("rejected", unresolved.text.lower())

        native = asyncio.run(invoke(gateway.Lane5IngressRejected("NO_CANDIDATE")))
        self.assertEqual(native.status_code, 503)
        self.assertEqual(native.headers["x-hhs-lane5-ingress"], "native-candidate-rejected")
        self.assertEqual(native.headers["x-hhs-vm81-admission"], "not-performed")

        unavailable = asyncio.run(invoke(OSError("native library unavailable")))
        self.assertEqual(unavailable.status_code, 503)
        self.assertEqual(unavailable.headers["x-hhs-lane5-ingress"], "unavailable")
        self.assertEqual(unavailable.headers["x-hhs-vm81-admission"], "not-performed")
        self.assertNotIn("rejected", unavailable.text.lower())

    def test_upstream_egress_streams_after_native_mediation(self):
        import httpx
        from unittest.mock import patch

        async def run():
            payload = bytes(range(256)) * 500
            observed = []

            async def upstream(request):
                incoming = await request.aread()
                observed.append(("forwarded", incoming, request.headers.get("host")))
                return httpx.Response(
                    206,
                    headers=[("set-cookie", "alpha=1"), ("set-cookie", "beta=2"),
                             ("content-type", "application/octet-stream")],
                    stream=httpx.ByteStream(payload),
                )

            async def native(app, **kwargs):
                observed.append(("native", kwargs["body_bytes"]))
                return {"workload_sha256": "0" * 64, "route_receipt_signature64": 1}

            old_client = getattr(gateway.app.state, "http_client", None)
            gateway.app.state.http_client = httpx.AsyncClient(
                transport=httpx.MockTransport(upstream), base_url="http://localhost"
            )
            gateway.app.state.lane5_lock = asyncio.Lock()
            try:
                transport = httpx.ASGITransport(app=gateway.app)
                async with httpx.AsyncClient(transport=transport, base_url="http://public.test") as client:
                    with patch.object(gateway, "_mediate_file_async", side_effect=native):
                        response = await client.post("/legacy", content=b"legacy binary")
                self.assertEqual(response.status_code, 206)
                self.assertEqual(response.content, payload)
                self.assertEqual(response.headers["x-hhs-lane5-ingress"], "mediated")
                self.assertEqual(response.headers.get_list("set-cookie"), ["alpha=1", "beta=2"])
                self.assertEqual(observed[0], ("native", len(b"legacy binary")))
                self.assertEqual(observed[1], ("forwarded", b"legacy binary", "public.test"))
            finally:
                await gateway.app.state.http_client.aclose()
                if old_client is not None:
                    gateway.app.state.http_client = old_client
                else:
                    del gateway.app.state.http_client

        asyncio.run(run())

    def test_staged_source_preserves_declared_length_through_gateway(self):
        import httpx
        from unittest.mock import patch

        async def run():
            payload = b"abc"

            async def upstream(request):
                await request.aread()
                return httpx.Response(
                    200,
                    headers={
                        "content-length": str(len(payload)),
                        "content-type": "application/octet-stream",
                        "x-hhs-source-sha256": sha256(payload).hexdigest(),
                        "x-hhs-canonical-hash216-admitted": "false",
                    },
                    content=payload,
                )

            async def native(app, **kwargs):
                return {"workload_sha256": "0" * 64, "route_receipt_signature64": 1}

            prior = getattr(gateway.app.state, "http_client", None)
            gateway.app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
            gateway.app.state.lane5_lock = asyncio.Lock()
            try:
                transport = httpx.ASGITransport(app=gateway.app)
                async with httpx.AsyncClient(transport=transport, base_url="http://public.test") as client:
                    with patch.object(gateway, "_mediate_file_async", side_effect=native):
                        result = await client.get("/api/runtime/admin-source-stream/uploads/fixture/source")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.content, payload)
                self.assertEqual(result.headers["content-length"], "3")
                self.assertEqual(result.headers["x-hhs-source-sha256"], sha256(payload).hexdigest())
                self.assertEqual(result.headers["x-hhs-canonical-hash216-admitted"], "false")
            finally:
                await gateway.app.state.http_client.aclose()
                if prior is not None:
                    gateway.app.state.http_client = prior
                else:
                    del gateway.app.state.http_client

        asyncio.run(run())

    def test_response_uses_incremental_upstream_iterator(self):
        import inspect
        source = inspect.getsource(gateway._http_proxy)
        self.assertIn("upstream.aiter_bytes(", source)
        self.assertIn("StreamingResponse(", source)
        self.assertNotIn("upstream.aread()", source)
        self.assertIn("asyncio.to_thread(spool.write, block)", source)

    def test_request_payload_frame_width(self):
        self.assertEqual(81 * 64 // 8, 648)


if __name__ == "__main__":
    unittest.main()
