# Encrypted IPFS Evidence Example

This example shows the evidence record produced by the *encrypt → upload →
register* workflow (Stage 8):

1. The file is encrypted locally with AES-256-GCM (key derived from a
   password via PBKDF2-HMAC-SHA256, 600,000 iterations).
2. Only the **ciphertext** is uploaded to IPFS.
3. The SHA-256 of the **original plaintext** is registered on-chain.

Key invariants visible in `evidence.example.json`:

- `file_hash` — SHA-256 of the original plaintext (the on-chain hash).
- `encrypted_file_hash` / `ipfs_sha256` — SHA-256 of the ciphertext blob.
- `encryption_salt_hex` / `encryption_nonce_hex` — public KDF parameters;
  they are safe to store and are required for decryption.
- The password and derived key are **never** stored in the record.

All values in this example are mock. See `privacy_notice.md` for the
privacy caveats of this workflow.
