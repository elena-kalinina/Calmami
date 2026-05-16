"""QR code generation. Returns a data URL the doctor view can render inline."""
from __future__ import annotations

import base64
from io import BytesIO

import qrcode
from qrcode.image.pil import PilImage


def make_qr_data_url(target_url: str) -> str:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(target_url)
    qr.make(fit=True)
    img: PilImage = qr.make_image(fill_color="#3D3630", back_color="#FDF8F4")
    buf = BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"
