import os
import json
import tempfile
import zipfile
from typing import Dict, Any
from sarvamai import SarvamAI
from PIL import Image

class SarvamClient:
    """
    Client for interacting with Sarvam AI's Document Intelligence API using the official SDK.
    """
    
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("API Key is required")
        self.client = SarvamAI(api_subscription_key=api_key)

    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Full workflow: Uploads a document, starts processing, and retrieves the result.
        Handles image conversion to PDF automatically if needed.
        
        Args:
            file_path: Path to the PDF, image (JPG, PNG), or ZIP file.
            
        Returns:
            Dictionary containing the processed data.
        """
        print(f"Starting processing for: {file_path}")
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        temp_pdf_path = None
        upload_path = file_path

        try:
            # Check file extension and convert if necessary
            ext = os.path.splitext(file_path)[1].lower()
            if ext in ['.jpg', '.jpeg', '.png']:
                print(f"Detected image file ({ext}). Converting to PDF for processing...")
                try:
                    image = Image.open(file_path)
                    if image.mode == 'RGBA':
                        image = image.convert('RGB')
                    
                    # Create a temporary PDF file
                    temp_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                    temp_pdf.close() # Close so PIL can write to it
                    temp_pdf_path = temp_pdf.name
                    
                    image.save(temp_pdf_path, "PDF", resolution=100.0)
                    upload_path = temp_pdf_path
                    print(f"Image converted to temporary PDF: {temp_pdf_path}")
                except Exception as e:
                    raise ValueError(f"Failed to convert image to PDF: {e}")

            # 1. Create Job
            job = self.client.document_intelligence.create_job(output_format="md")
            
            # 2. Upload File
            print(f"Uploading file: {upload_path}")
            job.upload_file(upload_path)
            
            # 3. Start Processing
            print("Starting job...")
            job_response = job.start()
            # Handle job_id extraction safely
            job_id = getattr(job_response, 'job_id', str(job_response))
            print(f"Job started. ID: {job_id}")
            
            # 4. Wait for Completion
            print("Waiting for completion...")
            status = job.wait_until_complete()
            
            # 5. Retrieve Result
            with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as tmp:
                tmp_path = tmp.name
            
            result_content = ""
            
            try:
                job.download_output(tmp_path)
                
                # Check file signature for ZIP (PK...)
                is_zip = False
                with open(tmp_path, "rb") as f:
                    header = f.read(4)
                    if header.startswith(b'PK'):
                        is_zip = True
                
                if is_zip:
                    print("Detected ZIP output. Extracting content...")
                    try:
                        with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                            # Look for a .md or .json file in the zip
                            file_names = zip_ref.namelist()
                            print(f"Files in archive: {file_names}")
                            
                            target_file = None
                            for name in file_names:
                                if name.lower().endswith('.md'):
                                    target_file = name
                                    break
                            
                            if target_file:
                                with zip_ref.open(target_file) as content_file:
                                    result_content = content_file.read().decode('utf-8')
                            else:
                                result_content = f"No Markdown file found in ZIP. Files: {file_names}"
                    except Exception as zip_e:
                        print(f"Error extracting ZIP: {zip_e}")
                        result_content = "Error extracting ZIP file."
                        
                else:
                    # Assume plain text/markdown
                    try:
                        with open(tmp_path, "r", encoding="utf-8") as f:
                            result_content = f.read()
                    except UnicodeDecodeError:
                        print("Output is not valid UTF-8 text and not a ZIP.")
                        result_content = "[Binary Data - Unable to decode]"
                
                # Construct the result dictionary
                result = {
                    "job_id": str(job_id), # Ensure string for JSON serialization
                    "status": "succeeded",
                    "content": result_content,
                    "format": "md"
                }
                return result
                
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)

        except Exception as e:
            print(f"Error processing document: {e}")
            raise
            
        finally:
            # Cleanup temporary PDF if created
            if temp_pdf_path and os.path.exists(temp_pdf_path):
                try:
                    os.remove(temp_pdf_path)
                    print("Cleaned up temporary PDF.")
                except Exception as cleanup_error:
                    print(f"Warning: Failed to cleanup temp PDF: {cleanup_error}")

