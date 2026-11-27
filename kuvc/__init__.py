"""
kuvc — the shared Python toolkit for the Kathmandu University Verifiable Credential POC.

Everything that talks to the MOSIP Inji stack lives here, so the Admin Portal,
the Verifier Pages, the CLI (`python -m kuvc`) and the pytest suite all use the
same, tested code paths:

    kuvc.credentials  registry of the three KU credential types (+ bilingual labels)
    kuvc.issuer       OpenID4VCI issuance against Inji Certify
    kuvc.verifier     verification against Inji Verify
    kuvc.revocation   Bitstring Status List revocation via Inji Certify
    kuvc.qr           PixelPass (CBOR + zlib + Base45) QR encoding, as used by Inji
    kuvc.db           SQLAlchemy models for the KU tables in Postgres (apps only)

SYNTHETIC DATA ONLY. Apache 2.0 License.
"""

__version__ = "0.2.0"
