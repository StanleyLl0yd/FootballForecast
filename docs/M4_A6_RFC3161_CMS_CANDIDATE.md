# M4-A6 restricted offline CMS/ESSCertIDv2 candidate

This next candidate rebuilds the exact original archive timestamp request and
reuses the bounded response/TSTInfo inspection. It matches one embedded signer
certificate and verifies the CMS signature using the existing cryptography
dependency. The result is **not a verified timestamp or historical receipt**.

Profile: CMS SignerInfo v1, issuerAndSerialNumber (exact DER issuer and positive
serial up to 160 bits), SHA-256 digest, one signer, 1–8 ordinary certificates
in strict DER SET OF order without duplicates. Certificate DER is bounded to
32 KiB each, SignerInfo to 16 KiB, signedAttrs to 8 KiB. Only one certificate
may match the signer identity. The selected certificate is bound by SHA-256
ESSCertIDv2 over the complete exact certificate DER. SHA-256 DEFAULT is omitted;
one certificate identifier, no policies, optional issuerSerial with exactly
one directoryName and exact signer identity. Unsupported alternatives are
refused, not guessed.

Signed attributes must be sorted by their complete DER encodings, unique and
single-valued: mandatory contentType (TSTInfo), messageDigest (SHA-256 of exact
encapsulated TSTInfo octets), signingCertificateV2; optional canonical
signingTime is checked for encoding only, not treated as time evidence.
Unknown attributes, extra values, unsigned attributes and unsupported
algorithms are refused. RSA PKCS#1 v1.5/SHA-256 (RSA encryption or
sha256WithRSAEncryption with NULL parameters, ordinary RSA public key,
2048–4096 bits) verifies the exact signedAttrs bytes retagged as universal
SET OF, not the context-specific [0] tag.

A matching signature only demonstrates consistency with the embedded key.
Self-signed and untrusted certificates can match. No independent TSA approval,
certificate path, historical trust anchors, EKU, revocation, certificate
validity interval, policy/accuracy approval or historical receipt verification
is implemented. All inherited authority flags remain false. No network,
dependency changes, live migration/write, KDK v1 clearance, settlement,
scoring, publication, or holdout access. A6–A8 remain OPEN.

Tests reuse the independent OpenSSL DER fixture and generate fresh ephemeral
RSA synthetic signatures for positive and adversarial cases; no private key
is persisted. References: RFC 5652, RFC 5035, RFC 5754, RFC 5816.
