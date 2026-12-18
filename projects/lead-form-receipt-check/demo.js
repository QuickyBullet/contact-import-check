'use strict';
const { startDemo } = require('./server');
const { submitLead } = require('./receipt');

async function main() {
  const demo = await startDemo();
  try {
    const sample = { submissionId: 'lead-417', email: 'example@example.test', message: 'Fictional quote request' };
    const url = demo.base + '/demo-fail-after-save';
    const first = await submitLead(url, sample);
    console.log(`First attempt: ${first.state}; records saved: ${demo.records.size}`);
    const retry = await submitLead(url, sample);
    console.log(`Retry same request: ${retry.state}; receipt: ${retry.receiptId}; records saved: ${demo.records.size}`);
    const wrong = await submitLead(demo.base + '/demo-wrong-receipt', sample);
    console.log(`Wrong receipt: ${wrong.state}; records saved: ${demo.records.size}`);
    if (first.state !== 'uncertain' || retry.state !== 'confirmed' ||
        wrong.state !== 'uncertain' || demo.records.size !== 1) throw Error('Unexpected demo result');
  } finally {
    await demo.close();
  }
}
main().catch(err => { console.error(err.message); process.exitCode = 1; });
