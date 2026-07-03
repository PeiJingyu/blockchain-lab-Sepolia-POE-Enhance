# What Does Blockchain Evidence Actually Prove? Stage 14 of a Proof-of-Existence System

*Stage 14 of an ongoing blockchain development series*

---

Thirteen stages into this project, the system could hash files, register them on two testnets, encrypt them before IPFS upload, batch a thousand of them under one Merkle root, print PDF certificates, export tamper-evident packages, serve it all over an API and a dashboard, deploy its own contract, and tell you what every transaction cost.

What it could not do was answer a simple question from a skeptical stranger:

> "You handed me an evidence package. What exactly does it prove?"

That question is not rhetorical. This project lives in copyright-adjacent territory, where the distance between what a hash proves and what people *want* it to prove is exactly where trouble lives. A SHA-256 registration proves that a file existed at a point in time. It does not prove you wrote it. Anyone can hash a PDF they downloaded five minutes ago.

Stage 14 adds no new pipeline features. Instead it turns the system's implicit assumptions into explicit, versioned standards: **Evidence Model v1.0**, **Evidence Schema v1.0**, **Verification Standard v1.0**, a threat model, a trust boundary — and the tooling that makes them executable rather than decorative.

The one-sentence thesis:

> A proof system is only trustworthy when its proof boundary is explicit.

---

## Part 1: Why Documentation Became a Feature

Every previous stage answered a *how* question. Stage 5: how to generate evidence JSON. Stage 9: how to amortise gas with Merkle trees. Stage 13: how much it all costs. Stage 14 answers a *what* question: what is a valid blockchain proof-of-existence evidence record?

The honest answer required admitting that the system had accumulated six different kinds of "evidence" without ever defining the word: single-file records, IPFS records, encrypted records, Merkle batches with per-file proofs, deployment records, and gas studies. Each proves something different. Each fails differently. A verification guide that treats them identically is wrong for all of them.

So the first artifact of Stage 14 is a classification. Eight semantic evidence types, each with its own **proof boundary** — a pair of lists titled *proves* and *does not prove*. The encrypted-IPFS type, for instance:

**Proves:** the plaintext hash was registered on-chain at a point in time; the IPFS blob matches the recorded ciphertext hash; IPFS holds only ciphertext.

**Does not prove:** that the password is secret, that it is strong, that the plaintext was ever published, or that anyone owns the copyright.

That second list is the feature. Nobody writes it voluntarily, because every item reads like an admission of weakness. But an evidence system that hides its limits invites its users to overclaim — and an overclaimed proof collapses precisely when it matters, in front of the one audience that checks.

---

## Part 2: Freezing the Model

From Stage 14 on, every record the system produces carries four new fields:

```json
{
  "evidence_model_version": "1.0",
  "schema_version": "1.0",
  "verification_standard_version": "1.0",
  "evidence_type": "encrypted_ipfs"
}
```

The versions are a contract with the future: when the model changes, the numbers change, and old records remain interpretable under the rules they were written for. Records from before Stage 14 have no version field at all — the tooling treats them as *legacy pre-v1.0*, valid with a warning, never rejected. Backward compatibility is cheap to promise and expensive to retrofit, which is why the promise is made now, while there is only one version.

There was one small design decision worth recording. The codebase already had a `record_type` field on some objects, and the temptation was to reuse it. I didn't. `record_type` says how a record is *stored*; `evidence_type` says what it *means*. An encrypted record is stored as an ordinary evidence record but means something different — conflating the two levels is how schema fields end up meaning nothing.

For `EvidenceRecord` the semantic type is even derived rather than declared: at serialisation time, `is_encrypted + encrypted_ipfs_cid` → `encrypted_ipfs`, else a CID → `ipfs`, else `single_file`. Records upgraded mid-workflow classify themselves correctly without anyone remembering to set a flag.

---

## Part 3: Standards You Can Execute

A standard that lives only in Markdown rots. The core of Stage 14 is three modules that make the documents executable.

**The validator** checks any evidence JSON against Evidence Schema v1.0 — required fields, hash and address formats, positive chain IDs, non-negative gas values, Merkle proof step structure, and a dozen cross-field rules like "an encrypted record without a ciphertext hash is an error" and "an explorer URL from a different network than the record is a warning":

```
$ python -m proof_client.validate_evidence evidence.json

✅ Evidence validation result: VALID
   Schema version: 1.0
   Evidence type:  encrypted_ipfs
   Warnings: 1
   - evidence_model_version missing; treating as legacy pre-v1.0 evidence
```

**The verification standard as code** — six functions, one per evidence type, each running a fixed sequence of named, offline checks and returning a structured report. The deliberate design choice: these verifiers are *offline only*. Hashing, Merkle recomputation, and manifest checksums are deterministic mathematics; querying a chain through an RPC provider is an act of trust in that provider. A verification standard that blurs the two teaches its users the wrong epistemology. The report format keeps them separate, and the on-chain step is an explicit, cross-checkable instruction.

One detail I like: when any check fails, the `what_is_proven` list comes back empty. A record that is 80% verified proves nothing yet — partial credit is not a concept a proof system should have.

**The explainer** translates any evidence JSON into language a non-engineer can read — summary, key facts, the proves / does-not-prove lists, and the exact command to verify it. It is the same module that powers the dashboard's "Explain Evidence" button and the `/evidence-model/explain` API endpoint, so the CLI, the web page, and the API can never drift apart on what a record means.

---

## Part 4: The Boundary Reaches the Artifacts

Standards that live next to the system don't help the person holding a certificate PDF and nothing else. So the boundary now travels with every artifact:

- Every **PDF and Markdown certificate** gained a *Proof Boundary Notice* section: "This certificate proves that the recorded cryptographic hash was registered on the specified blockchain network at or before the recorded block timestamp. It does not by itself prove copyright ownership, legal authorship, originality, or absence of infringement."
- Every **evidence package** now ships `verification/proof_boundary_notice.md` and a one-page summary of the Verification Standard — a third party can understand and verify the package without ever finding the GitHub repository.
- Every **gas report** states that measured receipts are history, not forecast.

The threat model and trust boundary documents complete the picture, and they are blunt on purpose. Threats mitigated: file tampering, proof forgery, package modification, wrong-network confusion. Threats explicitly *not* mitigated: stolen private keys, fake authorship claims, weak passwords, lying RPC providers, unpinned IPFS content quietly disappearing. The trust classification sorts every component into trusted (SHA-256, chain consensus, key custody), semi-trusted (RPC providers, explorers, gateways, the local database — everything with an independent cross-check path), and untrusted (every file and every JSON a user hands the system).

---

## Part 5: What Standardisation Bought

The numbers: eight standards documents, three new modules, two CLIs, seven API endpoints, three dashboard pages, four version fields across every schema and three SQLite tables — and 295 new tests, bringing the suite to 1,358, with every pre-Stage-14 record still loading, validating, and explaining correctly.

But the real product of Stage 14 is a sentence each artifact can now complete honestly:

> The evidence hash proves the file. The network context tells where the proof lives. The gas record tells what it cost to put it there. And the evidence model explains what that proof means — and what it does not.

Stage 13 made the system cost-aware. Stage 14 made it *claim-aware*. In evidence, knowing what you cannot prove is not a weakness. It is the credential.

---

*Next: with the evidence model frozen at v1.0, the system finally has a stable contract to build on — whether that's mainnet deployment, long-term archival, or opening the API to more than localhost.*
