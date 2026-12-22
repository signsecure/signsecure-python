"""Full signing workflow: create -> upload -> recipients -> fields -> send -> poll.

Run:
    # Set SIGNSECURE_API_KEY and SIGNER_EMAIL first.
    python examples/full_signing_workflow.py path/to/agreement.pdf
"""

from __future__ import annotations

import os
import sys
import time

from signsecure import (
    AddRecipientsRequest,
    CreateEnvelopeRequest,
    EnvelopeStatus,
    FieldType,
    FormFieldInput,
    RecipientInput,
    SaveFieldsRequest,
    SignatureMethod,
    SignSecureClient,
)


def main(pdf_path: str) -> None:
    email = os.environ.get("SIGNER_EMAIL", "").strip()
    if not email:
        raise SystemExit("Set SIGNER_EMAIL to a test address you control")
    client = SignSecureClient()

    # 1. Create the envelope and upload the PDF.
    created = client.envelopes.create_and_upload(
        file=pdf_path,
        body=CreateEnvelopeRequest(file_name="agreement.pdf", title="Master Agreement"),
    )
    envelope_id = created.id
    print(f"1. Created envelope {envelope_id}")

    # 2. Add a signer.
    added = client.recipients.add(
        envelope_id,
        AddRecipientsRequest(
            recipients=[
                RecipientInput(
                    name="Jordan Lee",
                    email=email,
                    signature_method=SignatureMethod.ELECTRONIC,
                )
            ]
        ),
    )
    signer = added.recipients[0]
    print(f"2. Added recipient {signer.id}")

    # 3. Place a required signature field for that recipient.
    client.form_fields.save(
        envelope_id,
        SaveFieldsRequest(
            fields=[
                FormFieldInput(
                    type=FieldType.SIGNATURE,
                    field_key="sig_1",
                    page_number=1,
                    x=100.0,
                    y=650.0,
                    width=200.0,
                    height=60.0,
                    recipient_id=signer.id,
                    required=True,
                )
            ]
        ),
    )
    print("3. Saved signature field")

    # 4. Send for signing.
    client.envelopes.send(envelope_id)
    print("4. Sent for signing")

    # 5. Poll until the workflow reaches a terminal state.
    terminal = {EnvelopeStatus.COMPLETED, EnvelopeStatus.REJECTED, EnvelopeStatus.EXPIRED, EnvelopeStatus.FAILED}
    for _ in range(12):
        progress = client.envelopes.get_status(envelope_id)
        print(
            f"   {progress.percentage:.0f}% "
            f"({progress.completed_count}/{progress.total_recipients}) "
            f"status={progress.status}"
        )
        if progress.status in terminal:
            break
        time.sleep(5)

    print(f"5. Latest status: {progress.status}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python examples/full_signing_workflow.py <pdf_path>")
    main(sys.argv[1])
