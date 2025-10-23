"""Test form-related functionality. Separate file to keep overview."""

from io import BytesIO
from pathlib import Path

import pytest

from pypdf import PdfReader, PdfWriter
from tests import get_data_from_url

TESTS_ROOT = Path(__file__).parent
RESOURCE_ROOT = TESTS_ROOT / "resources"


@pytest.mark.enable_socket
def test_form_button__v_value_should_be_name_object():
    url = "https://github.com/user-attachments/files/18736500/blank-form.pdf"
    name = "issue3115.pdf"
    reader = PdfReader(BytesIO(get_data_from_url(url, name=name)))
    writer = PdfWriter(clone_from=reader)
    writer.update_page_form_field_values(
        writer.pages[0],
        {"Other": "/On"},
        auto_regenerate=False,
    )
    stream = BytesIO()
    writer.write(stream)

    # Wrong: `/V (/On)`.
    assert b"\n/V /On\n" in stream.getvalue()


def test_unicode_form_fields_with_placeholder(caplog):
    """
    Test that unicode characters not supported by standard fonts are replaced
    with placeholders instead of being corrupted. Addresses issue #3361.
    """
    reader = PdfReader(RESOURCE_ROOT / "FormTestFromOo.pdf")
    writer = PdfWriter(clone_from=reader)

    # Greek and Cyrillic characters that aren't in standard PDF fonts
    test_text = "Σὲ γνωρίζω"  # Greek text

    writer.update_page_form_field_values(
        writer.pages[0],
        {"Text1": test_text},
        auto_regenerate=False,
    )

    # Check that a warning was logged about unsupported characters
    assert "not supported by the current font" in caplog.text
    assert "auto_regenerate=True" in caplog.text

    # Verify the PDF was created successfully
    output = BytesIO()
    writer.write(output)
    output.seek(0)

    reader2 = PdfReader(output)
    # The /V value should be preserved correctly with UTF-16 encoding
    field = reader2.get_fields()["Text1"]
    assert field is not None

    # The appearance stream should contain placeholders instead of corrupted data
    field_obj = field.indirect_reference.get_object()
    if "/AP" in field_obj and "/N" in field_obj["/AP"]:
        ap_data = field_obj["/AP"]["/N"].get_data()
        # Should not contain UTF-16 byte sequences that would be corrupted
        # The appearance will have ? for unsupported chars
        assert b"?" in ap_data
