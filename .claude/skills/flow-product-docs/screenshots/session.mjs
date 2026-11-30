// Open a signed-in browser on a branch-demo preview as the seeded test user.
//   import { open } from "./session.mjs";
//   const { browser, page, front } = await open("pr-1234", { dsf: 2 });
// Hosts resolve through public DNS: a freshly redeployed preview can stay cached as
// missing on this machine for a while after the old one was reaped.
import { chromium } from "playwright";
import { execSync } from "node:child_process";

const ip = (host) => execSync(`dig +short @1.1.1.1 ${host}`).toString().split("\n")[0].trim();

export async function open(preview, { dsf = 2, width = 1440, height = 900 } = {}) {
  const front = `${preview}.preview.theeng.co`, api = `${preview}.api.preview.theeng.co`;
  const browser = await chromium.launch({ args: [`--host-resolver-rules=MAP ${front} ${ip(front)}, MAP ${api} ${ip(api)}`] });
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: dsf, colorScheme: "light", locale: "en-US" });
  // Previews accept the e2e test identities; this is the session the app's OIDC client reads.
  await ctx.addInitScript(() => {
    const authority = "https://cognito-idp.eu-west-2.amazonaws.com/test-pool-id", clientId = "test-client-id";
    const now = Math.floor(Date.now() / 1000), token = "fake-test-token";
    localStorage.setItem(`oidc.user:${authority}:${clientId}`, JSON.stringify({
      access_token: token, id_token: token, token_type: "Bearer", scope: "openid email", expires_at: now + 86400,
      profile: { sub: "test-cognito-id", email: "test@example.com", email_verified: true, iss: authority, aud: clientId, iat: now, exp: now + 86400 },
    }));
  });
  const page = await ctx.newPage();
  return { browser, ctx, page, front: `https://${front}` };
}
