// Reference for a same-origin popup callback. The offline demo never contacts Cognito.
const encode = bytes => btoa(String.fromCharCode(...bytes)).replaceAll('+','-').replaceAll('/','_').replace(/=+$/, '');
const nonce = () => encode(crypto.getRandomValues(new Uint8Array(32)));

export async function begin(config) {
  const {domain, client, redirect} = config;
  const url = new URL('/oauth2/authorize', domain);
  if (url.protocol !== 'https:' || new URL(redirect).protocol !== 'https:') throw Error('HTTPS required');
  const verifier = nonce(), state = nonce();
  const digest = await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier));
  url.search = new URLSearchParams({client_id:client, redirect_uri:redirect, scope:'openid',
    response_type:'code', state, code_challenge:encode(new Uint8Array(digest)), code_challenge_method:'S256'});
  let used = false;
  return {url, exchange(callback) {
    if (used) throw Error('Already consumed');
    used = true;
    return complete(config, callback, state, verifier);
  }};
}

export function complete({client,redirect}, callback, state, verifier) {
  const expected = new URL(redirect);
  const p = callback.searchParams;
  if (callback.origin !== expected.origin || callback.pathname !== expected.pathname ||
      p.get('state') !== state || !p.get('code') || p.has('error')) throw Error('Invalid callback');
  return new URLSearchParams({client_id:client, redirect_uri:redirect, code:p.get('code'),
    grant_type:'authorization_code', code_verifier:verifier});
}
