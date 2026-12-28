"""Quickstart: create an envelope, upload its PDF, and send it for signing.

Run:
    export SIGNSECURE_API_KEY=signsecure_xxxxxxxx
    python examples/quickstart.py path/to/contract.pdf
"""

from __future__ import annotations

import sys

from sign_pad import (
    CreateEnvelopeRequest,
    Position,
    RecipientInput,
    SignaturePlacement,
    SignSecureClient,
)


def main(pdf_path: str) -> None:
    # api_key is read from the SIGNSECURE_API_KEY environment variable.
    client = SignSecureClient()
    print(f"SignSecure SDK v{client.version} -> {client.base_url}")

    body = CreateEnvelopeRequest(
        file_name="contract.pdf",
        title="Q3 Services Agreement",
        recipients=[
            RecipientInput(
                name="Alex Rivera",
                email="alex@example.com",
                # Where the signature goes, in PDF points from the top left.
                signature_placement=SignaturePlacement.coordinates(
                    [Position(page_number=1, x=48, y=600, width=200, height=56)]
                ),
            ),
        ],
    )

    # create_and_upload creates the draft, then performs the presigned S3 upload.
    created = client.envelopes.create_and_upload(file=pdf_path, body=body)
    print(f"Created envelope {created.id} (status={created.status})")

    # Send the envelope for signing.
    client.envelopes.send(created.id)
    print("Envelope sent for signing.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python examples/quickstart.py <pdf_path>")
    main(sys.argv[1])
