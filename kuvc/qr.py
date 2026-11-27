"""QR codes for credentials, using MOSIP PixelPass encoding.

PixelPass (github.com/mosip/pixelpass) = JSON -> CBOR -> zlib (level 9) -> Base45.
A full KUStudentIDCredential with photo (~2.9 KB JSON) becomes ~2.9 K Base45 chars,
which fits a version ~33 QR code at error-correction level L.
"""
import io
import json
import zlib

import base45
import cbor2
import qrcode
import qrcode.image.svg


class QRDecodeError(ValueError):
    pass


def encode(vc: dict) -> str:
    return base45.b45encode(zlib.compress(cbor2.dumps(vc), 9)).decode("ascii")


def decode(text: str) -> dict:
    """Accept PixelPass text, or plain VC JSON (pasted / uploaded file)."""
    text = (text or "").strip()
    if not text:
        raise QRDecodeError("Empty input")
    if text.startswith("{"):
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise QRDecodeError(f"Not valid JSON: {e}") from e
    try:
        raw = zlib.decompress(base45.b45decode(text))
    except Exception as e:  # noqa: BLE001 - any failure means "not PixelPass"
        raise QRDecodeError("Not a KU / Inji PixelPass QR code") from e
    try:
        obj = cbor2.loads(raw)
    except Exception:  # older PixelPass payloads are zlib'd JSON text
        obj = raw.decode("utf-8")
    if isinstance(obj, (str, bytes)):
        obj = json.loads(obj)
    if not isinstance(obj, dict):
        raise QRDecodeError("QR content is not a credential")
    return obj


def _make(data: str) -> qrcode.QRCode:
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=2)
    q.add_data(data)
    q.make(fit=True)
    return q


def svg(vc: dict) -> str:
    return svg_text(encode(vc))


def svg_text(text: str) -> str:
    """QR code (SVG) for any text, e.g. a presentation-request link."""
    img = _make(text).make_image(image_factory=qrcode.image.svg.SvgPathImage)
    out = img.to_string(encoding="unicode")
    return out[out.index("<svg"):]


def png(vc: dict, box_size: int = 6) -> bytes:
    q = _make(encode(vc))
    q.box_size = box_size
    buf = io.BytesIO()
    q.make_image(fill_color="black", back_color="white").save(buf, format="PNG")
    return buf.getvalue()
