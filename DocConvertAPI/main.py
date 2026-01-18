import io
from pathlib import Path

import mammoth
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from xhtml2pdf import pisa

app = FastAPI()

#for access ng ibang ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.post("/convert/doc-to-pdf")
async def convert_doc_to_pdf(file: UploadFile = File(..., description=".docx file")):

    #legacy not supported since bago nmn na wala na doc
    suffix = (Path(file.filename or "").suffix or "").lower()
    if suffix == ".doc":
        raise HTTPException(
            status_code=400,
            detail="Only .docx is supported. The legacy .doc format is not supported.",
        )
    if suffix != ".docx":
        raise HTTPException(
            status_code=400,
            detail=f"File must be .docx. Received: {suffix or '(no extension)'}",
        )

    try:
        content = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded file: {e!s}") from e

    try:
        result = mammoth.convert_to_html(io.BytesIO(content))
        body_html = result.value
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid or corrupt .docx file: {e!s}",
        ) from e

    html_doc = f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"/><style>body{{font-family:Helvetica,Arial,sans-serif;}}</style></head>
<body>
{body_html}
</body>
</html>"""
    # error handling
    output = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_doc, dest=output, encoding="utf-8")
    if pisa_status.err:
        raise HTTPException(status_code=500, detail="PDF generation failed.")
    #conversion
    pdf_bytes = output.getvalue()
    pdf_name = Path(file.filename or "document.docx").stem + ".pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{pdf_name}"'},
    )
#!!!!!!!!!!!!!           to run the api, type in terminal: uvicorn main:app --reload
