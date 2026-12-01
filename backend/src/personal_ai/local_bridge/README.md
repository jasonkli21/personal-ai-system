# Local ChatGPT account controls and synthetic inference bridge

`python -m personal_ai.local_bridge` opens the local account controller. It supports `sign-in`, `reauth CONNECTION`, `status`, `sign-out CONNECTION`, and `quit`. Sign-in and reauthorization request identity scopes and use an ephemeral callback on `127.0.0.1`. Status reports local account state and a safe account label. Sign-out clears credentials locally before it attempts remote revocation and reports whether revocation was confirmed. The optional `--directory` selects a private POSIX directory outside any repository. [Manage your ChatGPT account](https://chatgpt.com/), [ChatGPT plan and app usage controls](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites).

Live plan inference is disabled. The account controller starts no execution listener, and local configuration files confer no execution authority. PAS's normal execution options exclude the SIWC text profile. The standalone loopback app and the Responses client are exercised with injected transports in tests.

The synthetic composition admits one local PAS chat installation. Trusted code pins an exact loopback origin, host and runtime, issuer and signing key, PAS owner, actor and workspace, and an approved OpenAI registration and revision. PAS's issuer signs one foreground, source-free package after shared context assembly and canonical reservation checks. The grant may cover active conversation history. App-source context, inherited source dependencies, memory and background use are outside this profile.

A separate private application test composition uses the same local execution and protected receipt store with a v2 envelope. It pins one installed app registration, owner, actor, workspace, exact requesting client, origin, host, runtime, connection and selected account. Its authenticated in-process handoff checks a content-free proof before accepting the package. The standalone loopback factory rejects these app-bound runtimes. [Application plan contract](../../../../docs/context-inference-integration/user-owned-application-inference.md).

The bridge checks the exact account-visible model for every grant, including a grant carrying a routing root. A root UUID never waives selected-account model discovery. Rooted grants also require an injected current root authority at admission and again under the durable send-start lock; without that authority, dispatch is denied. The local fixture has no live PAS-to-host revocation channel, so this seam establishes only the synthetic boundary and keeps E2 blocked.

A successful stream requires a matching Responses terminal and a durable receipt. Reconciliation returns safe status without response text. Acknowledged or expired receipts compact to non-resend fences. When authorization changes after the local commit, a request may already reach the transport. An uncertain outcome retains its fence and receives no automatic resend or fallback.

An HTTP error is a definite rejection only when its provider error code and HTTP status match the closed documented mapping. A documented code with a contradictory status is unknown, retains the `send_started` fence, and cannot be retried under the same dispatch identity. Account labels are rechecked against stored credential and account identifiers whenever status is projected, including restored older state.

The isolated local plan join keeps its preview in the prepared state until the owner confirms the original key and digest. Confirmation claims the routing root before issuing the signed send proof. Its protected receipt carries an issuer-signed record binding the original key, root, package, paired runtime and connection revision, registration, terminal outcome and bounded output digest. Recovery status uses a fresh exact local pairing and the retained receipt; it performs no provider discovery or send. Completion of a joined turn requires the matching successful terminal record. This local signature is not provider attestation.

See the [integration boundary](../../../../docs/context-inference-integration/chatgpt-integration-boundaries.md#execution-direction-connected-app-inference) and [synthetic verification](../../../../docs/context-inference-integration/evidence/2026-11-18-synthetic-local-chatgpt-inference.md).


An explicit foreground fixture can capture a single selected model from
authorized account discovery. The observation is registration- and
caller-bound and expires after 60 seconds. Offer inspection reads protected
metadata without a token refresh or discovery. Confirmation binds the
selected observation and local context budget. The send path rechecks the
account catalog and preserves the existing text-only serializer.
