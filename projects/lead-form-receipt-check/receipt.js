'use strict';

// The client treats only a matching, valid receipt as success.
async function submitLead(url, submission, fetchImpl = fetch) {
  try {
    const response = await fetchImpl(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(submission),
      signal: AbortSignal.timeout(2500),
    });
    if (response.status === 409) return { state: 'conflict', reason: 'Submission ID was already used with different details.' };
    if (response.status === 422) return { state: 'rejected', reason: 'The server explicitly rejected the submission.' };
    if (!response.ok) return { state: 'uncertain', reason: 'No successful receipt. Keep the original submission ID for retry.' };
    const receipt = await response.json();
    if (!receipt || receipt.submissionId !== submission.submissionId ||
        typeof receipt.receiptId !== 'string' || !/^R-[0-9]+$/.test(receipt.receiptId)) {
      return { state: 'uncertain', reason: 'The receipt is missing or does not identify this submission.' };
    }
    return { state: 'confirmed', receiptId: receipt.receiptId };
  } catch {
    return { state: 'uncertain', reason: 'A connection or response error prevented confirmation.' };
  }
}

module.exports = { submitLead };
