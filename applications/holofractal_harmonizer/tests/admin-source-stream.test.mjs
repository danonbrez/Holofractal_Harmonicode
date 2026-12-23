import test from 'node:test';
import assert from 'node:assert/strict';
import { Blob } from 'node:buffer';
import { readFileSync } from 'node:fs';
import { stageBrowserFile, continueStagedLane5Candidate, readStagedSource, replayStagedLane5Handoff } from '../src/admin-source-stream.mjs';

test('file streaming uses slices and never entire-file arrayBuffer', async () => {
  const source = new Blob([Uint8Array.from({length: 1459}, (_, i) => i % 256)]);
  source.name = 'foreign.unknown';
  source.arrayBuffer = () => { throw new Error('whole-file materialization forbidden'); };
  let offset = 0, requests = 0;
  const responses = [];
  const mockFetch = async (url, init) => {
    requests++;
    assert.equal(init.credentials, 'same-origin');
    assert.ok(!init.headers || !('x-owner-id' in init.headers));
    let result;
    if (url.endsWith('/uploads')) {
      assert.equal(JSON.parse(init.body).source_name, 'foreign.unknown');
      result = { upload_id: 'test-uuid', received_bytes: 0 };
    } else if (url.includes('?offset=')) {
      const supplied = Number(url.split('offset=')[1]);
      assert.equal(supplied, offset);
      assert.ok(init.body instanceof Blob);
      assert.ok(init.body.size <= 648);
      offset += init.body.size;
      result = { received_bytes: offset };
    } else {
      assert.equal(offset, source.size);
      result = { state: 'STAGED', received_bytes: offset, source_sha256: 'a'.repeat(64), canonical_hash216_admitted: false };
    }
    responses.push(url);
    return { ok: true, json: async () => result };
  };
  const result = await stageBrowserFile(source, { fetchImpl: mockFetch, chunkBytes: 648 });
  assert.equal(result.status, 'STAGED_NONCANONICAL');
  assert.equal(result.received_bytes, 1459);
  assert.equal(requests, 5);
  assert.ok(responses[0].endsWith('/uploads'));
  assert.ok(responses.at(-1).endsWith('/finalize'));
});

test('rejects host-denied authentication without sending any bytes', async () => {
  const source = new Blob(['secret']);
  source.name = 'private.txt';
  let count = 0;
  await assert.rejects(stageBrowserFile(source, {fetchImpl: async () => {
    count++;
    return {ok: false, json: async () => ({detail:'HHS_ADMIN_STREAM_TRUSTED_PRINCIPAL_REQUIRED'})};
  }}), /HHS_ADMIN_STREAM_TRUSTED_PRINCIPAL_REQUIRED/);
  assert.equal(count, 1);
});

test('rejects fabricated canonical receipt and offset drift', async () => {
  const source = new Blob(['xyz']);
  source.name = 'x';
  let n = 0;
  await assert.rejects(stageBrowserFile(source, {fetchImpl: async () => {
    n++;
    return {ok:true,json:async()=>n===1?{upload_id:'x',received_bytes:0}:{received_bytes:20}};
  }}), /OFFSET_CORRUPT/);
});

test('existing IDE retains conventional controls and offers separate administrator staging', () => {
  const code = readFileSync(new URL('../src/project-lifecycle.mjs', import.meta.url), 'utf8');
  assert.match(code, /Stage \+ Lane 5 \(Admin\)/);
  assert.match(code, /stageBrowserFile\(file,\s*\{\s*capabilityToken:\s*capabilityToken\.trim\(\)\s*\}\)/);
  for (const preserved of ['ide-import-folder', 'ide-build-project', 'ide-export-project', 'ide-create-path']) {
    assert.ok(code.includes(preserved), preserved);
  }
  assert.match(code, /STAGED ·/);
  assert.match(code, /VM81 admission pending/);
  assert.match(code, /replayStagedLane5Handoff\(receipt,/);
});

test('signed Pass190 credential is forwarded to every transport request, never in URL or body', async () => {
  const source = new Blob(['exact source bytes']);
  source.name = 'signed-source.bin';
  const credential = 'fake-fixture-capability-not-a-real-secret';
  const destinations = [];
  let offset = 0;
  const mock = async (url, options) => {
    destinations.push(url);
    assert.equal(options.headers?.Authorization, 'HHS-Capability ' + credential);
    assert.ok(!url.includes(credential));
    assert.ok(!String(options.body).includes(credential));
    if (options.method === 'POST' && url.endsWith('/uploads')) {
      return {ok:true,json:async()=>({upload_id:'stream-id',received_bytes:0})};
    }
    if (options.method === 'PATCH') {
      offset += options.body.size;
      return {ok:true,json:async()=>({received_bytes:offset})};
    }
    return {ok:true,json:async()=>({
      state:'STAGED',received_bytes:source.size,source_sha256:'b'.repeat(64),
      canonical_hash216_admitted:false,
    })};
  };
  const status = await stageBrowserFile(source,{fetchImpl:mock,capabilityToken:credential,chunkBytes:6});
  assert.equal(status.status,'STAGED_NONCANONICAL');
  assert.equal(status.received_bytes,source.size);
  assert.ok(destinations.length > 3);
});

test('native continuation checks signed credential and rejects fabricated authority', async () => {
  const uploadId = '11111111-2222-4333-8444-555555555555';
  let calls = 0;
  const candidateFetch = async (url, opts) => {
    calls++;
    assert.equal(opts.method, 'POST');
    assert.equal(opts.headers.Authorization, 'HHS-Capability verified-fixture');
    assert.equal(url, '/api/runtime/admin-source-stream/uploads/' + uploadId + '/candidate');
    return {ok:true,json:async()=>({
      upload_id:uploadId, canonical_hash216_admitted:false,
      signed_vm81_admission_required:true,
      native_candidate_receipt:{candidate_only:true,workload_byte_count:1234},
    })};
  };
  const receipt = await continueStagedLane5Candidate(uploadId, {
    capabilityToken:'verified-fixture',fetchImpl:candidateFetch,
  });
  assert.equal(receipt.native_candidate_receipt.workload_byte_count,1234);
  assert.equal(calls,1);
  await assert.rejects(continueStagedLane5Candidate(uploadId, {
    fetchImpl:async()=>({ok:true,json:async()=>({
      upload_id:uploadId,canonical_hash216_admitted:true,
      signed_vm81_admission_required:false,
      native_candidate_receipt:{candidate_only:false},
    })}),
  }),/CANDIDATE_AUTHORITY_INVALID/);
});

test('authenticated streaming source egress retains binary bytes without whole-file buffers', async () => {
  const uploadId = '11111111-2222-4333-8444-555555555555';
  const bytes = Uint8Array.from({length: 1709}, (_, i) => i % 256);
  const parts = [bytes.subarray(0, 7), bytes.subarray(7, 1390), bytes.subarray(1390)];
  const observed = [];
  const writable = new WritableStream({
    write(chunk) { observed.push(Uint8Array.from(chunk)); },
  });
  let index = 0;
  const body = new ReadableStream({
    pull(controller) {
      if (index === parts.length) return controller.close();
      controller.enqueue(parts[index++]);
    },
  });
  const fetchImpl = async (url, options) => {
    assert.equal(url, '/api/runtime/admin-source-stream/uploads/' + uploadId + '/source');
    assert.equal(options.headers.Authorization, 'HHS-Capability fixture');
    assert.equal(options.cache, 'no-store');
    return {
      ok: true,
      headers: new Headers({
        'X-HHS-Source-SHA256': 'a'.repeat(64),
        'X-HHS-Canonical-Hash216-Admitted': 'false',
        'Content-Length': String(bytes.length),
      }),
      body,
    };
  };
  const receipt = await readStagedSource(uploadId, writable, {fetchImpl, capabilityToken:'fixture'});
  assert.equal(receipt.received_bytes, bytes.length);
  assert.equal(receipt.canonical_hash216_admitted, false);
  assert.deepEqual(Buffer.concat(observed), Buffer.from(bytes));
});

test('staged egress rejects canonical claims before writing any bytes', async () => {
  let writes = 0;
  const destination = new WritableStream({write() {writes++;}});
  const response = {
    ok: true,
    headers: new Headers({
      'X-HHS-Source-SHA256': 'b'.repeat(64),
      'X-HHS-Canonical-Hash216-Admitted': 'true',
      'Content-Length': '2',
    }),
    body: new ReadableStream({start(controller) {controller.enqueue(Uint8Array.of(1,2));controller.close();}}),
  };
  await assert.rejects(readStagedSource('11111111-2222-4333-8444-555555555555', destination,
    {fetchImpl:async()=>response}), /EGRESS_RECEIPT_INVALID/);
  assert.equal(writes, 0);
});

test('destination write failure cancels staged-source response before releasing reader', async () => {
  const uploadId = '11111111-2222-4333-8444-555555555555';
  let cancelled = false;
  let abortCount = 0;
  const body = new ReadableStream({
    start(controller) { controller.enqueue(Uint8Array.of(1, 2, 3)); },
    cancel() { cancelled = true; },
  });
  const sink = new WritableStream({
    write() { throw new Error('DISK_FULL_FIXTURE'); },
    abort() { abortCount++; },
  });
  const fetchImpl = async () => ({
    ok: true,
    headers: new Headers({
      'X-HHS-Source-SHA256': 'a'.repeat(64),
      'X-HHS-Canonical-Hash216-Admitted': 'false',
      'Content-Length': '1024',
    }),
    body,
  });
  await assert.rejects(
    readStagedSource(uploadId, sink, { fetchImpl }),
    /DISK_FULL_FIXTURE/,
  );
  assert.equal(cancelled, true, 'upstream response must be cancelled');
  assert.ok(abortCount <= 1, 'writer abort remains best effort');
});

const staged = {
  status: 'STAGED_NONCANONICAL', upload_id: '00000000-1111-2222-3333-444444444444',
  source_sha256: 'a'.repeat(64), received_bytes: 732, canonical_hash216_admitted: false,
};
const handoff = {
  schema: 'HHS_ADMIN_SQL_LANE5_CANDIDATE_HANDOFF_V1', handoff_sha256: 'b'.repeat(64),
  upload_id: staged.upload_id, source_sha256: staged.source_sha256, source_bytes: staged.received_bytes,
  candidate_only: true, admission: 'OPEN', replayed: false,
  selected_address: '52997587477710177336649846412830979380427195274413701607375100872885477640439',
  route_receipt_signature64: '16279117826933173623', matched_pillar: null,
  core_inventory_complete: true, typed_frame_recognized: false,
  candidate_association_sha256: null, native_uqcel_validated: false,
  source_to_witness_authorized_provenance: false,
  signed_vm81_admission_performed: false, canonical_hash216_admitted: false,
  preflight: {
    upload_id: staged.upload_id, source_sha256: staged.source_sha256, received_bytes: staged.received_bytes,
    authorized_parent_hash216_bound: false, typed_source_constructor_bound: false,
    signed_vm81_admission_performed: false, canonical_hash216_admitted: false, environment_state: 1,
  },
};

test('IDE reads the owner handoff again and preserves exact large integers and fresh preflight', async () => {
  const calls = [];
  const fetchImpl = async (url, init) => {
    assert.equal(init.cache, 'no-store');
    assert.equal(init.headers.Authorization, 'HHS-Capability example');
    assert.equal(init.credentials, 'same-origin');
    const creating = calls.length === 0;
    calls.push([init.method, url]);
    assert.equal(init.body, creating ? '{}' : undefined);
    return {ok: true, json: async () => ({
      ...handoff, replayed: !creating, preflight: {...handoff.preflight, environment_state: calls.length},
    })};
  };
  const result = await replayStagedLane5Handoff(staged, {fetchImpl, capabilityToken: 'example'});
  const base = '/api/runtime/admin-source-stream/uploads/' + staged.upload_id + '/handoffs';
  assert.deepEqual(calls, [['POST', base], ['GET', base + '/' + handoff.handoff_sha256]]);
  assert.equal(result.preflight.environment_state, 2);
  assert.equal(result.selected_address, handoff.selected_address);
  assert.equal(result.route_receipt_signature64, handoff.route_receipt_signature64);
});

test('IDE rejects replay substitution, rounded addresses and unearned authority', async () => {
  for (const change of [
    {replayed: false}, {handoff_sha256: 'c'.repeat(64)}, {upload_id: 'other'},
    {source_sha256: '0'.repeat(64)}, {source_bytes: 731},
    {selected_address: Number(handoff.selected_address)}, {route_receipt_signature64: '0'},
    {canonical_hash216_admitted: true}, {signed_vm81_admission_performed: true},
    {preflight: {...handoff.preflight, authorized_parent_hash216_bound: true}},
    {preflight: {...handoff.preflight, source_sha256: '0'.repeat(64)}},
    {native_uqcel_validated: true}, {matched_pillar: 'NARRATIVE_COGNITION'},
  ]) {
    const fetchImpl = async (_, init) => ({
      ok: true, json: async () => init.method === 'POST' ? handoff : {...handoff, replayed: true, ...change},
    });
    await assert.rejects(replayStagedLane5Handoff(staged, {fetchImpl}), /HHS_LANE5_HANDOFF_/);
  }
});
