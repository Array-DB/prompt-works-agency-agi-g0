/**
 * PromptWorks Agency (Node.js) -> AGI-G0 (Python) JSON bridge.
 * Does not assign tools, execute candidate code, or grant permissions.
 * Requires the Python package installed in the selected Python interpreter.
 */
import {spawn} from 'node:child_process';

const MAX_BYTES = 256_000;

export async function callCognitiveResearch(request, {
  python = process.env.PWAGIG0_PYTHON || 'python3', timeoutMs = 10_000,
} = {}) {
  if (!request || typeof request !== 'object' || Array.isArray(request)) {
    throw new TypeError('Expected JSON request object');
  }
  if (typeof timeoutMs !== 'number' || timeoutMs < 1 || timeoutMs > 60_000) {
    throw new RangeError('Timeout must be 1..60000 ms');
  }
  const payload = JSON.stringify(request);
  if (Buffer.byteLength(payload) > MAX_BYTES) throw new RangeError('Request too large');
  return await new Promise((resolve, reject) => {
    const child = spawn(python, ['-m', 'pwagig0.bridge'], {
      shell: false, windowsHide: true,
      stdio: ['pipe', 'pipe', 'pipe'],
      env: process.env,
    });
    let output = '';
    let error = '';
    let settled = false;
    const fail = err => {
      if (!settled) { settled = true; reject(err); }
      child.kill();
    };
    const timer = setTimeout(() => fail(new Error('Cognitive bridge timed out')), timeoutMs);
    child.on('error', fail);
    child.stdout.on('data', chunk => {
      output += chunk.toString('utf8');
      if (Buffer.byteLength(output) > MAX_BYTES) fail(new Error('Bridge response too large'));
    });
    child.stderr.on('data', chunk => {
      error += chunk.toString('utf8');
      if (error.length > 4096) error = error.slice(-4096);
    });
    child.on('close', code => {
      clearTimeout(timer);
      if (settled) return;
      try {
        const response = JSON.parse(output.trim());
        if (!response.ok || code !== 0) throw new Error(response.error || error || `Bridge exited ${code}`);
        settled = true;
        resolve(response.result);
      } catch (err) {
        settled = true;
        reject(err);
      }
    });
    child.stdin.on('error', fail);
    child.stdin.end(payload);
  });
}
