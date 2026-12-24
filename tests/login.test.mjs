import test from 'node:test';
import assert from 'node:assert/strict';
import {begin, complete} from '../frontend/login.mjs';
const config = {domain:'https://login.example.invalid',client:'demo',redirect:'https://example.invalid/callback'};
test('S256, no verifier in URL, one use, origin and state validation', async () => {
  const {url, exchange} = await begin(config);
  assert.equal(url.searchParams.get('code_challenge_method'), 'S256');
  assert.equal(url.searchParams.has('code_verifier'),false);
  const response = new URL(config.redirect);
  response.searchParams.set('code','stub');
  response.searchParams.set('state',url.searchParams.get('state'));
  const payload = exchange(response);
  assert.ok(payload.get('code_verifier').length >= 43);
  assert.throws(()=>exchange(response));
  const second = await begin(config);
  assert.throws(()=>second.exchange(response));
  assert.throws(()=>complete(config,new URL('https://wrong.invalid/?state=1&code=x'),'1','example'));
});
test('insecure origins rejected',async()=>{
  await assert.rejects(begin({...config,domain:'http://login.invalid'}));
});
