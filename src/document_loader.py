"""Document loader for PDF, DOCX, and XLSX files."""
from typing import List, Dict, Any
from pathlib import Path
import io

# PDF processing
from pypdf import PdfReader

# Word processing
from docx import Document

# Excel processing
from openpyxl import load_workbook


class DocumentLoader:
    """Loads and extracts text from various document formats."""
    
    @staticmethod
    def load_pdf(file_path: str = None, file_bytes: bytes = None) -> str:
        """
        Extract text from PDF file.
        
        Args:
            file_path: Path to PDF file
            file_bytes: PDF file as bytes
            
        Returns:
            Extracted text content
        """
        if file_bytes:
            pdf_file = io.BytesIO(file_bytes)
            reader = PdfReader(pdf_file)
        elif file_path:
            reader = PdfReader(file_path)
        else:
            raise ValueError("Either file_path or file_bytes must be provided")
        
        text_parts = []
        for page_num, page in enumerate(reader.pages, 1):
            text = page.extract_text()
            if text.strip():
                text_parts.append(f"--- Page {page_num} ---\n{text}")
        
        return "\n\n".join(text_parts)
    
    @staticmethod
    def load_docx(file_path: str = None, file_bytes: bytes = None) -> str:
        """
        Extract text from Word document.
        
        Args:
            file_path: Path to DOCX file
            file_bytes: DOCX file as bytes
            
        Returns:
            Extracted text content
        """
        import tempfile
        import os
        import zipfile
        import xml.etree.ElementTree as ET
        
        # Method 1: Try docx2txt first (handles complex themes better)
        try:
            import docx2txt
            if file_bytes:
                with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp:
                    tmp.write(file_bytes)
                    tmp_path = tmp.name
                try:
                    text = docx2txt.process(tmp_path)
                    if text and text.strip():
                        return text
                finally:
                    os.unlink(tmp_path)
            else:
                text = docx2txt.process(file_path)
                if text and text.strip():
                    return text
        except Exception:
            pass
        
        # Method 2: Try python-docx
        try:
            if file_bytes:
                doc_file = io.BytesIO(file_bytes)
                document = Document(doc_file)
            elif file_path:
                document = Document(file_path)
            else:
                raise ValueError("Either file_path or file_bytes must be provided")
            
            paragraphs = []
            for para in document.paragraphs:
                try:
                    if para.text.strip():
                        paragraphs.append(para.text)
                except Exception:
                    continue
            
            table_texts = []
            for table in document.tables:
                try:
                    for row in table.rows:
                        row_text = " | ".join(cell.text.strip() for cell in row.cells)
                        if row_text.strip():
                            table_texts.append(row_text)
                except Exception:
                    continue
            
            all_text = "\n\n".join(paragraphs)
            if table_texts:
                all_text += "\n\n--- Tables ---\n" + "\n".join(table_texts)
            
            if all_text.strip():
                return all_text
        except Exception:
            pass
        
        # Method 3: Extract from XML directly (last resort)
        try:
            if file_bytes:
                doc_file = io.BytesIO(file_bytes)
            else:
                doc_file = file_path
                
            with zipfile.ZipFile(doc_file, 'r') as zip_ref:
                if 'word/document.xml' in zip_ref.namelist():
                    xml_content = zip_ref.read('word/document.xml')
                    tree = ET.fromstring(xml_content)
                    
                    texts = []
                    for elem in tree.iter():
                        if elem.text:
                            texts.append(elem.text)
                    
                    result = ' '.join(texts)
                    if result.strip():
                        return result
        except Exception:
            pass
        
        raise ValueError("Failed to extract text from DOCX file using all methods")
    
    @staticmethod
    def load_xlsx(file_path: str = None, file_bytes: bytes = None) -> str:
        """
        Extract text from Excel spreadsheet.
        
        Args:
            file_path: Path to XLSX file
            file_bytes: XLSX file as bytes
            
        Returns:
            Extracted text content
        """
        if file_bytes:
            excel_file = io.BytesIO(file_bytes)
            workbook = load_workbook(excel_file, data_only=True)
        elif file_path:
            workbook = load_workbook(file_path, data_only=True)
        else:
            raise ValueError("Either file_path or file_bytes must be provided")
        
        sheet_texts = []
        
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            sheet_texts.append(f"--- Sheet: {sheet_name} ---")
            
            for row in sheet.iter_rows(values_only=True):
                # Convert row to text, skipping empty cells
                row_text = " | ".join(str(cell) if cell is not None else "" for cell in row)
                if row_text.strip().replace("|", "").strip():  # Skip completely empty rows
                    sheet_texts.append(row_text)
        
        return "\n".join(sheet_texts)
    
    @staticmethod
    def load_doc(file_path: str = None, file_bytes: bytes = None) -> str:
        """
        Extract text from old Word .doc file using COM (Windows only).
        
        Args:
            file_path: Path to DOC file
            file_bytes: DOC file as bytes
            
        Returns:
            Extracted text content
        """
        import tempfile
        import os
        
        temp_path = None
        try:
            # If bytes provided, write to temp file
            if file_bytes:
                with tempfile.NamedTemporaryFile(delete=False, suffix='.doc') as tmp:
                    tmp.write(file_bytes)
                    temp_path = tmp.name
                doc_path = temp_path
            else:
                doc_path = file_path
            
            # Try using pywin32 COM to read .doc
            try:
                import win32com.client
                word = win32com.client.Dispatch("Word.Application")
                word.Visible = False
                doc = word.Documents.Open(os.path.abspath(doc_path))
                text = doc.Content.Text
                doc.Close(False)
                word.Quit()
                return text
            except Exception as com_error:
                pass
            
            # Fallback: try reading as binary and extract text
            with open(doc_path, 'rb') as f:
                content = f.read()
                # Try to extract readable text from binary
                text_parts = []
                for chunk in content.split(b'\x00'):
                    try:
                        decoded = chunk.decode('utf-8', errors='ignore')
                        # Only keep chunks with actual readable text
                        if len(decoded) > 10 and any(c.isalpha() for c in decoded):
                            text_parts.append(decoded)
                    except:
                        continue
                return ' '.join(text_parts)
                
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except:
                    pass
    
    @classmethod
    def load(cls, file_path: str = None, file_bytes: bytes = None, 
             file_type: str = None) -> str:
        """
        Load document based on file type.
        
        Args:
            file_path: Path to file
            file_bytes: File as bytes
            file_type: File type ('pdf', 'docx', or 'xlsx')
            
        Returns:
            Extracted text content
        """
        if not file_type:
            if file_path:
                file_type = Path(file_path).suffix.lower().lstrip('.')
            else:
                raise ValueError("file_type must be provided when using file_bytes")
        
        loaders = {
            'pdf': cls.load_pdf,
            'docx': cls.load_docx,
            'doc': cls.load_doc,  # Use dedicated .doc loader
            'xlsx': cls.load_xlsx,
            'xls': cls.load_xlsx,
        }
        
        loader = loaders.get(file_type)
        if not loader:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        text = loader(file_path=file_path, file_bytes=file_bytes)
        
        # Remove null bytes that PostgreSQL cannot handle
        if text:
            text = text.replace('\x00', '')
        
        return text or ""
