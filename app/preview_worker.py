"""Extract text only in the tabular container."""

import io, json, sys, base64


def extract(ext, data):
    if ext == "pdf":
        from pypdf import PdfReader

        pdf = PdfReader(data)
        return "\n".join(page.extract_text()[:8000] for page in pdf.pages[:10])
    if ext == "docx":
        from docx import Document

        doc = Document(data)
        return "\n".join(p.text for p in doc.paragraphs[:300])
    if ext in ("xlsx", "parquet"):
        import pandas as pd

        frame = (
            pd.read_excel(data, nrows=100)
            if ext == "xlsx"
            else pd.read_parquet(data).head(100)
        )
        return frame.to_string(index=False, max_cols=20, max_colwidth=70)
    raise ValueError("Unsupported format")


if __name__ == "__main__":
    try:
        req = json.load(sys.stdin)
        print(
            json.dumps(
                {
                    "text": extract(
                        req["format"],
                        io.BytesIO(base64.b64decode(req["data"], validate=True)),
                    )[:48000]
                }
            )
        )
    except Exception as exc:
        print(
            json.dumps({"text": "Не удалось прочитать документ. " + type(exc).__name__})
        )
