# Security status

**Use disposable test assets only.**

## Browser replay wallet

The hosted app and default Docker wallet deploy a [Guarded smart account](../contracts/noha-guarded/README.md) for each new signer. A [public recording](datasets.md) gates browser access to the signer. Anyone with access to the same browser profile can replay it. The separate public wake recording cannot establish live consent. Trust the browser and its origin. A malicious script on that origin could use the device key or read unlocked secrets.

The vault uses a non-extractable AES-GCM device key and separately wraps random signing and helper seeds. The device key and ciphertext live in IndexedDB. Docker mirrors ciphertext to a local volume. Export a backup after account setup. Store the recovery code separately. Together they permit ML-KEM-768 recovery in another browser. Clearing site storage can lose the wallet. Deleting local data leaves exported backups and public transactions intact.

Each owner transfer requires a [fresh heartbeat](PRESENCE.md#docker-replay) and a separate authorization. An agent can pay the helper within its daily limit without a heartbeat. Agent, helper and admin keys share local storage. The demo uses software owner and guardian credentials for revocation. It provides no independent hardware factor. Use `NOHA_MOCK=1 make demo` for a network-free runtime after the simulator image is built.

## Earlier V1 account

The
[account](../contracts/noha-account/README.md) has one immutable signer and no
recovery, upgrade or key replacement route. A lost signer can strand the full
balance. A compromised signer can authorize both heartbeats and transfers
subject to the spending cap. Retire the account after any suspected compromise.

## Safe local use

These instructions apply to the native research engine and its separate testnet review.

- Keep web and engine processes on loopback. Tabs share local state. Vault state and change requests require a permitted origin and custom header. Local clients can supply both. The host and browser must be trusted.
- MOCK uses synthetic data, in-memory balances and a practice recovery code. REPLAYED uses the [cross-day vault](RECORDINGS.md) to sign local instructions. Both local wallets simulate transfers. The [receipt verifier](../services/neuro/noha/receipt.py) checks signatures independently. Supply the commitment copied at enrollment to pin the expected signer.
- The separate [Stellar screen](INTENT.md#browser-approval) binds two reviews to the same 0.01–1.00 test XLM amount and recipient. Choose the fee payer or an existing testnet G address. Native Muse replay, imported files and persistent vaults default to local signing. `NOHA_TESTNET=1` enables the separate testnet review for public replay.
- Export, deletion and replacement require an unlocked vault. Replacement creates a new signer, backup and local wallet. It keeps the existing vault if the unlock expires during enrollment. Complete any active testnet review before deleting or replacing the vault.
- The optional [browser passkey](../services/neuro/noha/passkey.py) requires an unlocked vault, user verification and `http://localhost:3000`. Once registered, payments over 100 XLM require the passkey and a separate EEG reading. The engine checks both against the same payment digest.
- Keep private recordings, summaries, credentials, receipts and backups out of Git. The [local importer](RECORDINGS.md#privacy-and-file-integrity) creates unencrypted signal files. Use a private directory on a trusted device. Use a separate directory for encrypted wallet state.
- Use only public replay or synthetic inputs for testnet payments. Review
  [recorded error counts](metrics.md) before interpreting a successful unlock.
- Treat any ledger activity as public. A key commitment saves storage. An
  authorization still discloses the public key and signature, and heartbeat
  timing can reveal usage patterns.

## Live headset sessions

The [headset wallet](LIVE.md) signs a local instruction for a selected recipient and amount. It starts with 100.00 simulated XLM per connection. No funds move on Stellar. Each signed receipt binds the address, amount, signer, timestamp and nonce. Verify the downloaded file against the signer commitment copied at enrollment. Keep the journal and receipts private.

Require the wearer's consent before connecting to the named local LSL stream. Saving a new encrypted enrollment requires a separate choice. Keep the headset computer isolated and restrict the publisher. A local process can fabricate stream metadata, timestamps and EEG samples. Hardware validation remains open.

The standalone console uses an allowed local origin and a random session identifier. The paired launcher, `make wallet-local`, also requires its private pairing value for headset requests. Keep the launch URL and terminal private. Pairing controls access to the service. The browser, local processes and publisher remain trusted. Hiding the tab requests a stop. Five seconds without a poll ends the session.

Both 30-second windows must indicate wakefulness. The monitor rechecks every two seconds during the identity reading and every half second throughout the random blink prompts and final confirmation. A drowsy, asleep or unknown reading cancels a pending review. A wake estimate alone cannot establish consent. An approval requires fresh EEG, the correct blink response and explicit confirmation.

## Before a testnet account receives assets

[Portable files](PORTABLE.md) and their codes restore an EEG-protected snapshot. Keep them separately. On the same installation, signer checkpoints block stale and retired archives. A fresh installation or a restarted memory-only engine has no previous checkpoint. Exported files survive local deletion.


1. Check the testnet passphrase, protocol support, reviewed dependency revision
   and deployed Wasm hashes against local builds. Verify the contract addresses
   independently of the deployment manifest. The constructor trusts its verifier
   and policy addresses. Uploading the account code alone creates no wallet.
2. Confirm both rules, the public-key commitment, the intended Stellar Asset
   Contract, the cap in smallest units and the period in ledgers. The V1 account
   can transfer only that asset. There is no high-value or agent path.
3. Keep the fee payer separate. Confirm transaction results on testnet before
   recording receipts. Local signatures and host tests provide no ledger evidence.

## Local research limitations

- The separate [terminal trial](AUTHENTICATION.md) keeps both factors in one process. It requires consent before opening a live inlet and verifies a one-time local identity proof. The browser adds the wake checks, payment review and final confirmation.
- The [measured results](../ml/RECOVERY.md) include successful unlocks by other participants. Do not treat repeated scores, BCH and a simulated blink as independent authentication factors.
- The [EEG testnet integration](INTENT.md) binds its two signatures to fixed calls. The SDK supplies the initial wallet, payer and ledger context. Browser review assumes a trusted host and browser. The engine checks the exact digests again.

## Before using a network signer with personal data

- Authenticate the engine caller and isolate sessions. Keep keys and local
  presence decisions inside the engine. Never accept a browser-supplied
  liveness verdict or provide a generic signing endpoint.
- Independently decode the invocation and recompute the authorization digest
  from the confirmed intent, network, account, contract, arguments, rule,
  nonce and short expiration. Confirm the recipient and amount through a
  trusted local surface. Check presence again immediately before signing.
- Never stockpile signed heartbeats. Stop new signatures and discard queued
  work on lock. Previously released signatures may remain usable until expiry.
- Validate device isolation, rollback resistance and throttling independently. Establish consent, retention and deletion procedures for biometric data.

## Experimental cross-day credentials

The [historical drift experiment](../ml/DRIFT.md) runs offline. [Public enrollments](../ml/WEIGHTED.md) use weighted pooling and an encrypted helper. Imported cap recordings have a separate cutoff. The [home headset trial](../ml/INDEPENDENT.md) produced other-person signatures on every run. Electrode labels alone cannot establish a compatible recording setup. With the correct device factor and no matcher, a test produced 52 signatures on 675 other-person probes. Even with the sealed cutoff, the joint model signed for other people in [all three runs](../ml/CROSSDAY.md). Matching and decoding share signal evidence. Recordings can be replayed. Keep these credentials isolated from network spending.

The replay engine pauses signing for 30 seconds after three failed key recoveries. It keeps the wallet in memory unless the operator configures [macOS Keychain storage](../services/neuro/noha/vault/session_store.py). A restart closes the unlock window. The ML-KEM backup and recovery key share the same session. Restore exercises signer continuity on this device. It cannot recover a lost device independently.

## Checks and reporting

Run `make setup`, `make check` and `make test`. Follow the
[account instructions](../contracts/noha-account/README.md#reproduce-locally)
for native and Wasm checks. See the [threat model](THREAT_MODEL.md) for
residual risks. Report suspected issues privately to the project owner with
the affected revision and a redacted description. Exclude keys, recordings
and identifying details.

## Secret scan

[Gitleaks](https://github.com/gitleaks/gitleaks) 8.30.1 reports 12 alerts, one in each file below. None is a credential. We compared every flagged value with its public source on December 28, 2026. The repository keeps no list of exceptions, so a new scan shows the same alerts and any new one stands out.

Scan the history and a clean export of the tree from the repository root. `--redact` keeps the values out of the reports. Gitleaks exits with 1 while alerts remain.

```sh
scan=$(mktemp -d)
gitleaks git --redact --report-path "$scan/history.json" .
mkdir "$scan/tree" && git archive HEAD | tar -x -C "$scan/tree"
(cd "$scan/tree" && gitleaks dir --redact --report-path "$scan/tree.json" .)
node -p 'process.argv.slice(1).map((f) => JSON.parse(fs.readFileSync(f)).map((a) => a.File).sort().join("\n")).join("\n\n")' "$scan"/*.json
rm -r "$scan"
```

| Flagged path | What it is |
| --- | --- |
| `deployments/console.json`, `demo-payment.json`, `eeg.json`, `expiry.json`, `first-payment.json`, `guarded.json`, `intermediate.json`, `muse-console.json` and `muse-v4-console.json` | The public address of testnet's native XLM contract. The command below derives it from the network's name. |
| `scripts/browser_proof.py` | The name of a public elliptic curve in a type check |
| `services/neuro/tests/test_live_api.py` | A list of variable names in a function call |
| `services/neuro/tests/test_vault_acvp.py` | The SHA-256 of a public NIST test file, which the test checks before it uses the file |

```sh
cd packages/sdk && node -p '
const { Asset, Networks } = require("@stellar/stellar-sdk");
const files = "console demo-payment eeg expiry first-payment guarded intermediate muse-console muse-v4-console";
files.split(" ").every((f) => require(`../../deployments/${f}.json`).token === Asset.native().contractId(Networks.TESTNET))'
```

A real credential would have to be revoked before anything else. Report one privately, without its value.

## Guarded V2 and storage controls

[Guarded V2](../contracts/noha-guarded/README.md) runs in the local host and on a separate [Stellar testnet account](../deployments/guarded.json). Its agent may spend within a fixed budget without a heartbeat. Larger delegated transfers require a fresh heartbeat and neural signature, plus the owner passkey when the everyday allowance is exceeded. The owner and guardian can permanently revoke the agent under rule 8. Revocation leaves the heartbeat and direct spending rules intact.

The local browser proof uses a [virtual authenticator](PASSKEY.md). The testnet exercise uses a synthetic ML-DSA key and disposable software factors. Neither establishes a human decision. Registration remains trusted. A compromised signer can refresh its own heartbeat. A compromised agent can spend its remaining allowance until revocation or expiry. The 24-hour recovery delay assumes the owner and guardian keys remain independent and available.

The [storage experiment](LOCAL_VAULT.md) uses private temporary files and a simulated device store. Separate backups of the file and counter, a compromised host, lost administrative keys or an invalid replacement commitment can cause loss of confidentiality or access. The native Keychain adapter remains untested. The [shape and phase model](../ml/PHASE.md) verified two of 1,125 other-person attempts per recorded run. The [sequential proof](../ml/PACED.md) also contains a wrong-person signature on its restored short probe. These results describe recorded data and local verification.
