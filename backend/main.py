
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import UploadFile, File, HTTPException 
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
from io import BytesIO

app = FastAPI(
    title="Mini Compliance AI",
    description="AI-powered Service Agreement Compliance Checker",
    version="1.0.0"
)

# uvicorn main:app --reload

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {
        "message": "Mini Compliance AI Backend is running!",
        "status": "success"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/upload-contract")
async def upload_contract(file:UploadFile=File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )
    # read uploaded files
    file_content=await file.read()

    # check file size(maximum 10 MB)
    if len(file_content)>10*1024*1024:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds the maximum limit of 10 MB."
        )
    # check PDF signature
    if not file_content.startswith(b"%PDF"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    # extract text from PDF

    try:
        with fitz.open(stream=file_content,filetype="pdf") as pdf:
            extracted_pages=[]
            ocr_pages=0
            for page in pdf:
                # first try normal text extraction
                page_text=page.get_text().strip()
                # if insufficient text use ocr
                if len(page_text)<30:
                    pix=page.get_pixmap(
                        matrix=fitz.Matrix(2,2),
                        alpha=False
                    )
                    image=Image.open(
                        BytesIO(pix.tobytes("png"))
                    )

                    page_text=pytesseract.image_to_string(
                        image,
                        lang="eng").strip()
                    ocr_pages+=1
                extracted_pages.append(page_text)  

                # combine text from all the pages
            extracted_text="\n".join(extracted_pages)  

            if not extracted_text:
                raise HTTPException(
                    status_code=422,
                    detail="No readable text found in the uploaded PDF."
                )
            return{
            "message":"PDF file uploaded successfully.",
            "filename":file.filename,
            "total_pages":len(pdf),
            "ocr_pages":ocr_pages,
            "extracted_characters":len(extracted_text),
            "text_preview":extracted_text[:500]  # Return first 500 characters as preview
        }
    except HTTPException :
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Unable to process PDF: {str(e)}"

        )