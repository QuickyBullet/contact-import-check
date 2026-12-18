'use strict';
const http = require('node:http');

// A deliberately small synthetic server. Its memory is not durable.
function makeServer() {
  const records = new Map();
  const failures = new Set();
  const json = (res, status, value) => {
    res.writeHead(status, { 'content-type': 'application/json; charset=utf-8' });
    res.end(JSON.stringify(value));
  };
  const server = http.createServer(async (req, res) => {
    if (req.method !== 'POST' || !['/lead', '/demo-fail-after-save', '/demo-wrong-receipt'].includes(req.url)) {
      return json(res, 404, { error: 'Not found' });
    }
    try {
      let size = 0;
      const input = [];
      for await (const chunk of req) {
        size += chunk.length;
        if (size > 8192) return json(res, 413, { error: 'Request too large' });
        input.push(chunk);
      }
      const row = JSON.parse(Buffer.concat(input).toString('utf8'));
      if (!row || typeof row.submissionId !== 'string' ||
          !/^[A-Za-z0-9_-]{1,80}$/.test(row.submissionId) ||
          typeof row.email !== 'string' || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(row.email) ||
          typeof row.message !== 'string' || !row.message.trim() || row.message.length > 2000) {
        return json(res, 422, { error: 'Invalid input' });
      }
      const details = JSON.stringify([row.email, row.message]);
      const existing = records.get(row.submissionId);
      if (existing && existing.details !== details) {
        return json(res, 409, { error: 'Submission reused with altered details' });
      }
      const record = existing || { details, receiptId: `R-${records.size + 1}` };
      records.set(row.submissionId, record);
      if (req.url === '/demo-fail-after-save' && !failures.has(row.submissionId)) {
        failures.add(row.submissionId);
        return json(res, 503, { error: 'Simulated response failure after saving' });
      }
      if (req.url === '/demo-wrong-receipt') {
        return json(res, 200, { submissionId: 'different-lead', receiptId: record.receiptId });
      }
      return json(res, 200, { submissionId: row.submissionId, receiptId: record.receiptId });
    } catch {
      return json(res, 422, { error: 'Malformed request' });
    }
  });
  return { server, records };
}

async function startDemo() {
  const { server, records } = makeServer();
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  return { base: `http://127.0.0.1:${server.address().port}`, records,
    close: () => new Promise(resolve => server.close(resolve)) };
}

module.exports = { makeServer, startDemo };
