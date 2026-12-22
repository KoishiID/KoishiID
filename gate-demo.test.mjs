// Tiny teaching example: two decisions about a write, not a sandbox.
import { test } from 'node:test';
import assert from 'node:assert/strict';

function decide({ approved, restricted }) {
  if (restricted) return 'deny';
  return approved ? 'allow' : 'wait';
}

// This weak check stays green even if you remove the restriction.
test('without approval the write does not go through', () => {
  assert.notEqual(decide({ approved: false, restricted: true }), 'allow');
});

for (const [approved, restricted, expected] of [
  [false, false, 'wait'],
  [true,  false, 'allow'],
  [false, true,  'deny'],
  [true,  true,  'deny'],
]) {
  test('approved=' + approved + ', restricted=' + restricted + ' -> ' + expected, () => {
    assert.equal(decide({ approved, restricted }), expected);
  });
}
