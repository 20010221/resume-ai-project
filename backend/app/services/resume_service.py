import os
import asyncio
import logging
from pathlib import Path
import uuid
import tempfile
from dotenv import load_dotenv

load_dotenv()

from app.services.storage_adapters.base import StorageAdapter
from app.services.storage_adapters.supabase_adapter import SupabaseStorageAdapter
from app.services.storage_adapters.local_adapter import LocalStorageAdapter
from app.services.storage_adapters.company_adapter import CompanyResumeAdapter

logger = logging.getLogger(__name__)

STORAGE_BUCKET = "resumes"


class ResumeService:

    def __init__(self, supabase_client=None):
        self.supabase = supabase_client
        self._adapters: list[StorageAdapter] = []
        self._primary_adapter: StorageAdapter = None
        self._fallback_adapters: list[StorageAdapter] = []

        self._init_adapters()

    def _init_adapters(self):
        storage_backend = os.getenv("STORAGE_BACKEND", "supabase").lower()

        supabase_adapter = SupabaseStorageAdapter(self.supabase) if self.supabase else None
        local_adapter = LocalStorageAdapter()
        company_adapter = CompanyResumeAdapter()

        self._adapters = [a for a in [supabase_adapter, company_adapter, local_adapter] if a is not None]
        self._fallback_adapters = []

        if storage_backend == "company":
            self._primary_adapter = company_adapter
            if supabase_adapter:
                self._fallback_adapters.append(supabase_adapter)
            self._fallback_adapters.append(local_adapter)
            fallback_chain = " → ".join([type(a).__name__.replace("StorageAdapter", "").replace("Adapter", "") for a in self._fallback_adapters])
            logger.info(f"存储后端: 公司简历库 (降级: {fallback_chain})")
        elif storage_backend == "local":
            self._primary_adapter = local_adapter
            logger.info("存储后端: 本地存储")
        else:
            if supabase_adapter:
                self._primary_adapter = supabase_adapter
                self._fallback_adapters.append(local_adapter)
                logger.info("存储后端: Supabase Storage (降级: 本地存储)")
            else:
                self._primary_adapter = local_adapter
                logger.warning("Supabase 未初始化，使用本地存储")

    def set_supabase(self, supabase_client):
        self.supabase = supabase_client
        self._init_adapters()

    def _find_adapter(self, path: str) -> StorageAdapter:
        for adapter in self._adapters:
            if adapter.matches_path(path):
                return adapter
        return self._primary_adapter

    async def upload(self, file_content: bytes, filename: str, candidate_id: int) -> dict:
        if self._primary_adapter is None:
            return {"success": False, "error": "No storage adapter configured"}

        result = await self._primary_adapter.upload(file_content, filename, candidate_id)

        if result.get("success"):
            return result

        for fallback in self._fallback_adapters:
            adapter_name = type(fallback).__name__.replace("StorageAdapter", "").replace("Adapter", "")
            logger.warning(f"主存储上传失败，尝试降级到 {adapter_name}: {result.get('error')}")
            fallback_result = await fallback.upload(file_content, filename, candidate_id)
            if fallback_result.get("success"):
                return fallback_result

        return result

    async def download(self, storage_path: str) -> bytes:
        adapter = self._find_adapter(storage_path)
        return await adapter.download(storage_path)

    async def delete(self, storage_path: str) -> bool:
        adapter = self._find_adapter(storage_path)
        return await adapter.delete(storage_path)

    def get_public_url(self, storage_path: str) -> str:
        adapter = self._find_adapter(storage_path)
        url = adapter.get_public_url(storage_path)
        return url or ""

    def classify_path(self, path: str) -> str:
        if not path:
            return "unknown"
        if path.startswith("supabase://"):
            return "supabase"
        if path.startswith("company://"):
            return "company"
        if path.startswith("local://"):
            return "local"
        if path.startswith("http://") or path.startswith("https://"):
            return "supabase"
        if len(path) >= 2 and path[1] == ":":
            return "local"
        if path.startswith("/"):
            return "local"
        return "supabase"

    def is_storage_path(self, path: str) -> bool:
        if not path:
            return False
        if path.startswith("supabase://") or path.startswith("company://") or path.startswith("local://"):
            return True
        if path.startswith("http://") or path.startswith("https://"):
            return True
        if len(path) >= 2 and path[1] == ":":
            return True
        if path.startswith("/"):
            return True
        return True

    async def extract_text_from_storage(self, storage_path: str) -> str:
        try:
            file_content = await self.download(storage_path)

            file_extension = os.path.splitext(storage_path)[1].lower()
            if not file_extension:
                file_extension = ".pdf"

            with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
                temp_file.write(file_content)
                temp_path = temp_file.name

            try:
                text = await self.extract_text(temp_path)
                return text
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)

        except Exception as e:
            logger.error(f"从存储提取文本失败: {str(e)}")
            return ""

    async def extract_text_from_any(self, resume_path: str) -> str:
        if not resume_path:
            return ""

        path_type = self.classify_path(resume_path)

        if path_type in ("supabase", "company"):
            return await self.extract_text_from_storage(resume_path)
        elif path_type == "local":
            local_path = resume_path
            if resume_path.startswith("local://"):
                adapter = self._find_adapter(resume_path)
                if isinstance(adapter, LocalStorageAdapter):
                    local_path = adapter._resolve_path(resume_path)
            if os.path.exists(local_path):
                return await self.extract_text(local_path)
            else:
                logger.error(f"本地简历文件不存在: {local_path}")
                return ""
        else:
            if os.path.exists(resume_path):
                return await self.extract_text(resume_path)
            return await self.extract_text_from_storage(resume_path)

    async def delete_from_any(self, resume_path: str) -> bool:
        if not resume_path:
            return True

        try:
            path_type = self.classify_path(resume_path)

            if path_type in ("supabase", "company"):
                return await self.delete(resume_path)
            elif path_type == "local":
                local_path = resume_path
                if resume_path.startswith("local://"):
                    adapter = self._find_adapter(resume_path)
                    if isinstance(adapter, LocalStorageAdapter):
                        local_path = adapter._resolve_path(resume_path)
                if os.path.exists(local_path):
                    os.remove(local_path)
                    logger.info(f"已删除本地简历文件: {local_path}")
                return True
            else:
                if os.path.exists(resume_path):
                    os.remove(resume_path)
                    return True
                return await self.delete(resume_path)
        except Exception as e:
            logger.warning(f"简历文件删除失败: {str(e)}")
            return False

    async def upload_to_storage(self, file_content: bytes, filename: str, candidate_id: int) -> dict:
        return await self.upload(file_content, filename, candidate_id)

    async def download_from_storage(self, storage_path: str) -> bytes:
        return await self.download(storage_path)

    async def delete_from_storage(self, storage_path: str) -> bool:
        return await self.delete(storage_path)

    async def save_resume(self, candidate_id: int, file, resume_dir: str) -> str:
        local_adapter = None
        for adapter in self._adapters:
            if isinstance(adapter, LocalStorageAdapter):
                local_adapter = adapter
                break

        if local_adapter:
            return await local_adapter.save_from_upload(candidate_id, file, resume_dir)

        os.makedirs(resume_dir, exist_ok=True)
        original_filename = Path(file.filename).name
        file_extension = Path(original_filename).suffix.lower()
        safe_filename = f"{uuid.uuid4().hex[:8]}_{candidate_id}_candidate{file_extension}"
        file_path = os.path.join(resume_dir, safe_filename)
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        logger.info(f"简历文件已保存: {file_path}, 大小: {len(content)} bytes")
        return file_path

    async def extract_text(self, resume_path: str) -> str:
        if not os.path.exists(resume_path):
            logger.error(f"简历文件不存在: {resume_path}")
            return ""

        file_extension = os.path.splitext(resume_path)[1].lower()

        try:
            if file_extension == '.pdf':
                text = await asyncio.to_thread(self._extract_text_from_pdf, resume_path)
            elif file_extension == '.docx':
                text = await asyncio.to_thread(self._extract_text_from_docx, resume_path)
            elif file_extension == '.txt':
                text = await asyncio.to_thread(self._extract_text_from_txt, resume_path)
            else:
                logger.error(f"不支持的文件格式: {file_extension}")
                return ""

            if text and text.strip():
                logger.info(f"文本提取成功: {resume_path}, 长度={len(text)}字符")
                return text
            else:
                logger.warning(f"文本提取结果为空: {resume_path}")
                return ""
        except Exception as e:
            logger.error(f"文本提取异常: {resume_path}, 错误={str(e)}", exc_info=True)
            return ""

    def _is_garbled_text(self, text: str) -> bool:
        """检测文本是否为乱码"""
        if not text or len(text) < 100:
            return False
        
        clean_text = text.replace(' ', '').replace('\n', '').replace('\t', '')
        if not clean_text:
            return False
        
        chinese_chars = sum(1 for c in clean_text if '\u4e00' <= c <= '\u9fa5')
        total_chars = len(clean_text)
        
        chinese_ratio = chinese_chars / total_chars if total_chars > 0 else 0
        
        if chinese_ratio < 0.1:
            return True
        
        garbled_patterns = [
            r'[a-zA-Z0-9]{20,}~~',
            r'[a-zA-Z0-9_-]{30,}',
            r'[A-Za-z0-9]{15,}[Hh][Bb]\d{3}',
        ]
        
        for pattern in garbled_patterns:
            if re.search(pattern, text):
                logger.debug(f"检测到乱码模式: {pattern}")
                return True
        
        return False

    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        text = ""

        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            if text.strip():
                logger.info(f"pdfplumber提取成功: {pdf_path}, 长度={len(text)}字符")
                if not self._is_garbled_text(text):
                    return text
                else:
                    logger.warning(f"pdfplumber提取结果疑似乱码，继续尝试其他方法")
        except ImportError:
            logger.debug("pdfplumber未安装")
        except Exception as e:
            logger.debug(f"pdfplumber提取失败: {str(e)}")

        try:
            import fitz
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                blocks = page.get_text("blocks")
                for block in blocks:
                    if block[4]:
                        text += block[4].strip() + "\n"
            doc.close()
            if text.strip():
                logger.info(f"PyMuPDF (blocks)提取成功: {pdf_path}, 长度={len(text)}字符")
                if not self._is_garbled_text(text):
                    return text
                else:
                    logger.warning(f"PyMuPDF (blocks)提取结果疑似乱码，继续尝试其他方法")
        except ImportError:
            logger.debug("PyMuPDF(fitz)未安装")
        except Exception as e:
            logger.debug(f"PyMuPDF (blocks)提取失败: {str(e)}")

        try:
            import fitz
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                page_text = page.get_text()
                if page_text:
                    text += page_text + "\n"
            doc.close()
            if text.strip():
                logger.info(f"PyMuPDF提取成功: {pdf_path}, 长度={len(text)}字符")
                if not self._is_garbled_text(text):
                    return text
                else:
                    logger.warning(f"PyMuPDF提取结果疑似乱码，继续尝试其他方法")
        except ImportError:
            logger.debug("PyMuPDF(fitz)未安装")
        except Exception as e:
            logger.debug(f"PyMuPDF提取失败: {str(e)}")

        try:
            import PyPDF2
            text = ""
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            if text.strip():
                logger.info(f"PyPDF2提取成功: {pdf_path}, 长度={len(text)}字符")
                if not self._is_garbled_text(text):
                    return text
                else:
                    logger.warning(f"PyPDF2提取结果疑似乱码，继续尝试其他方法")
        except ImportError:
            logger.debug("PyPDF2未安装")
        except Exception as e:
            logger.debug(f"PyPDF2提取失败: {str(e)}")

        try:
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(pdf_path)
            text = ""
            for page in doc:
                textpage = page.get_textpage()
                page_text = textpage.get_text_range()
                if page_text:
                    text += page_text + "\n"
            doc.close()
            if text.strip():
                logger.info(f"pypdfium2提取成功: {pdf_path}, 长度={len(text)}字符")
                if not self._is_garbled_text(text):
                    return text
                else:
                    logger.warning(f"pypdfium2提取结果疑似乱码，继续尝试其他方法")
        except ImportError:
            logger.debug("pypdfium2未安装")
        except Exception as e:
            logger.debug(f"pypdfium2提取失败: {str(e)}")

        logger.warning(f"常规PDF文本提取为空或乱码，尝试OCR方式提取: {pdf_path}")
        ocr_text = self._extract_text_from_pdf_ocr(pdf_path)
        if ocr_text and ocr_text.strip():
            logger.info(f"OCR提取成功: {pdf_path}, 长度={len(ocr_text)}字符")
            return ocr_text

        logger.error(f"所有PDF提取方法均失败: {pdf_path}")
        return ""

    def _extract_text_from_pdf_ocr(self, pdf_path: str) -> str:
        try:
            from pdf2image import convert_from_path
            import pytesseract

            tesseract_cmd = os.getenv("TESSERACT_CMD", "")
            if tesseract_cmd and os.path.exists(tesseract_cmd):
                pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
                logger.debug(f"使用Tesseract路径: {tesseract_cmd}")

            poppler_path = os.getenv("POPPLER_PATH", "")
            if poppler_path and os.path.exists(poppler_path):
                logger.debug(f"使用Poppler路径: {poppler_path}")
            else:
                poppler_path = None

            dpi = int(os.getenv("OCR_DPI", "300"))
            logger.info(f"开始OCR提取: DPI={dpi}, 文件={pdf_path}")
            
            try:
                if poppler_path:
                    images = convert_from_path(pdf_path, dpi=dpi, poppler_path=poppler_path)
                else:
                    images = convert_from_path(pdf_path, dpi=dpi)
            except Exception as convert_error:
                error_msg = str(convert_error)
                if "poppler" in error_msg.lower() or "PDFInfoNotInstalledError" in error_msg:
                    logger.error("OCR失败: Poppler未安装或未配置。请安装poppler-utils并配置POPPLER_PATH环境变量")
                    logger.error("Windows: 从 https://github.com/oschwartz10612/poppler-windows/releases 下载")
                    logger.error("Linux: sudo apt-get install poppler-utils")
                else:
                    logger.error(f"PDF转图片失败: {error_msg}")
                return ""
            
            logger.info(f"PDF转换成功，共{len(images)}页")
            
            text = ""
            ocr_lang = os.getenv("OCR_LANG", "chi_sim+eng")
            
            for i, image in enumerate(images):
                try:
                    logger.debug(f"OCR处理第{i+1}页...")
                    page_text = pytesseract.image_to_string(image, lang=ocr_lang)
                    if page_text:
                        text += page_text + "\n"
                    logger.debug(f"OCR第{i+1}页提取成功，长度={len(page_text) if page_text else 0}字符")
                except Exception as page_error:
                    error_msg = str(page_error)
                    if "tesseract" in error_msg.lower():
                        logger.error(f"OCR失败: Tesseract未安装或语言包缺失。请安装Tesseract OCR和中文语言包(chi_sim)")
                        logger.error("Windows: 从 https://github.com/UB-Mannheim/tesseract/wiki 下载")
                        logger.error("Linux: sudo apt-get install tesseract-ocr tesseract-ocr-chi-sim")
                        return ""
                    else:
                        logger.warning(f"OCR单页提取失败(页{i+1}): {error_msg}")
                        continue

            return text
        except ImportError as e:
            missing_module = str(e).split("'")[1] if "'" in str(e) else "未知模块"
            logger.error(f"OCR依赖未安装: {missing_module}")
            logger.error("请安装: pip install pdf2image pytesseract")
            return ""
        except Exception as e:
            logger.error(f"OCR提取失败: {str(e)}")
            return ""

    def _extract_text_from_docx(self, docx_path: str) -> str:
        text_lines = []

        try:
            from docx import Document
            doc = Document(docx_path)
            seen = set()
            for paragraph in doc.paragraphs:
                line = paragraph.text.strip() if paragraph.text else ""
                if line and line not in seen and not self._is_placeholder(line):
                    seen.add(line)
                    text_lines.append(line)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        cell_text = cell.text.strip() if cell.text else ""
                        for line in cell_text.split('\n'):
                            line = line.strip()
                            if line and line not in seen and not self._is_placeholder(line):
                                seen.add(line)
                                text_lines.append(line)
            if not text_lines:
                try:
                    body = doc.element.body
                    nsmap = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                    for txbx in body.findall('.//w:txbxContent', nsmap):
                        for p in txbx.findall('.//w:p', nsmap):
                            line_parts = []
                            for r in p.findall('.//w:r', nsmap):
                                for t in r.findall('.//w:t', nsmap):
                                    if t.text:
                                        line_parts.append(t.text)
                            line = ''.join(line_parts).strip()
                            if line and line not in seen and not self._is_placeholder(line):
                                seen.add(line)
                                text_lines.append(line)
                    if text_lines:
                        logger.info(f"从文本框提取到 {len(text_lines)} 行文本: {docx_path}")
                except Exception as e:
                    logger.warning(f"从文本框提取内容失败: {str(e)}")
            if text_lines:
                text = '\n'.join(text_lines)
                logger.info(f"python-docx提取成功: {docx_path}, 长度={len(text)}字符")
                return text
        except ImportError:
            logger.warning("python-docx未安装")
        except Exception as e:
            logger.warning(f"python-docx提取失败: {str(e)}")

        try:
            import docx2txt
            text = docx2txt.process(docx_path)
            if text and text.strip():
                cleaned_lines = []
                seen = set()
                for line in text.split('\n'):
                    line = line.strip()
                    if line and line not in seen and not self._is_placeholder(line):
                        seen.add(line)
                        cleaned_lines.append(line)
                if cleaned_lines:
                    text = '\n'.join(cleaned_lines)
                    logger.info(f"docx2txt提取成功: {docx_path}, 长度={len(text)}字符")
                    return text
        except ImportError:
            logger.warning("docx2txt未安装")
        except Exception as e:
            logger.warning(f"docx2txt提取失败: {str(e)}")

        logger.error(f"所有DOCX提取方法均失败: {docx_path}")
        return ""

    def _is_placeholder(self, text):
        if text.strip() in ['<<<', '>>>', '<<<', '>>>']:
            return True
        if text.strip().startswith('<<<') and len(text.strip()) <= 10:
            return True
        return False

    def _extract_text_from_txt(self, txt_path: str) -> str:
        encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'big5', 'latin-1']
        for encoding in encodings:
            try:
                with open(txt_path, 'r', encoding=encoding) as file:
                    text = file.read()
                if text.strip():
                    logger.info(f"TXT提取成功: {txt_path}, 编码={encoding}, 长度={len(text)}字符")
                    return text
            except (UnicodeDecodeError, UnicodeError):
                continue
            except Exception as e:
                logger.warning(f"TXT提取失败(编码={encoding}): {str(e)}")
                continue

        logger.error(f"所有编码尝试均失败: {txt_path}")
        return ""
