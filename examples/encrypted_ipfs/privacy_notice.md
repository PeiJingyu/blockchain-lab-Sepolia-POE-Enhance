# Privacy Notice — Encrypted IPFS Evidence

- **IPFS is public.** Anyone who learns the CID can download the ciphertext.
  Confidentiality rests entirely on the encryption password.
- **Lose the password, lose the file.** There is no recovery mechanism. The
  salt and nonce stored in the evidence record are not enough to decrypt.
- **The ciphertext is permanent-ish.** Once uploaded and pinned, you cannot
  reliably delete content from IPFS. Do not upload even encrypted data you
  may later be legally required to erase.
- **Metadata still leaks.** File size, upload time, and your on-chain address
  are visible even when content is encrypted.
- **The on-chain hash is the plaintext hash.** Revealing the original file
  later allows anyone to link it to the registration — that is the point of
  proof-of-existence, but be aware of it before registering secrets.
