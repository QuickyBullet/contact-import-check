'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { submitLead } = require('./receipt');
const { startDemo } = require('./server');
const sample = { submissionId: 'lead-417', email: 'example@example.test', message: 'Test enquiry' };

test('a matching successful receipt confirms exactly one lead', async () => {
  const d = await startDemo();
  try {
    assert.deepEqual(await submitLead(d.base + '/lead', sample), { state: 'confirmed', receiptId: 'R-1' });
    assert.equal(d.records.size, 1);
  } finally { await d.close(); }
});
test('an error after save stays uncertain; retry confirms without another row', async () => {
  const d = await startDemo();
  try {
    const url = d.base + '/demo-fail-after-save';
    assert.equal((await submitLead(url, sample)).state, 'uncertain');
    assert.equal(d.records.size, 1);
    assert.deepEqual(await submitLead(url, sample), { state: 'confirmed', receiptId: 'R-1' });
    assert.equal(d.records.size, 1);
  } finally { await d.close(); }
});
test('wrong submission ID on a 200 response cannot mean success', async () => {
  const d = await startDemo();
  try {
    assert.equal((await submitLead(d.base + '/demo-wrong-receipt', sample)).state, 'uncertain');
    assert.equal(d.records.size, 1);
  } finally { await d.close(); }
});
test('invalid input is rejected, not counted', async () => {
  const d = await startDemo();
  try {
    assert.equal((await submitLead(d.base + '/lead', { ...sample, email: 'bad' })).state, 'rejected');
    assert.equal(d.records.size, 0);
  } finally { await d.close(); }
});
test('same ID with changed content returns conflict and preserves original', async () => {
  const d = await startDemo();
  try {
    await submitLead(d.base + '/lead', sample);
    assert.equal((await submitLead(d.base + '/lead', { ...sample, message: 'Different request' })).state, 'conflict');
    assert.equal(d.records.size, 1);
    assert.equal(d.records.get(sample.submissionId).details, JSON.stringify([sample.email, sample.message]));
  } finally { await d.close(); }
});
test('two concurrent identical requests return the same receipt', async () => {
  const d = await startDemo();
  try {
    const result = await Promise.all([submitLead(d.base + '/lead', sample), submitLead(d.base + '/lead', sample)]);
    assert.deepEqual(result[0], result[1]);
    assert.equal(d.records.size, 1);
  } finally { await d.close(); }
});
test('non-JSON receipt, connection failure, wrong receipt type and non-2xx are uncertain', async () => {
  const fixtures = [
    async () => { throw Error('network'); },
    async () => new Response('<html>Error</html>', { status: 200 }),
    async () => new Response(JSON.stringify({ submissionId: 'lead-417', receiptId: '' }), { status: 200 }),
    async () => new Response('{}', { status: 502 }),
  ];
  for (const mock of fixtures) assert.equal((await submitLead('http://localhost/', sample, mock)).state, 'uncertain');
});
