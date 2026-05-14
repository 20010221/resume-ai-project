import re
import logging
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    id: int
    content: str
    chunk_type: str
    section_name: str = ""
    start_pos: int = 0
    end_pos: int = 0
    token_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "content": self.content,
            "chunk_type": self.chunk_type,
            "section_name": self.section_name,
            "start_pos": self.start_pos,
            "end_pos": self.end_pos,
            "token_count": self.token_count,
            "metadata": self.metadata,
        }


class ChunkService:
    SECTION_PATTERNS = {
        "基本信息": [
            r"基本\s*信息", r"个人\s*简介", r"联系\s*方式", r"个人\s*资料",
            r"Personal\s*Info", r"Contact\s*Information", r"Profile",
        ],
        "教育背景": [
            r"教育\s*背景", r"学\s*历", r"教育\s*经历", r"求学\s*经历",
            r"Education", r"Academic\s*Background",
        ],
        "工作经验": [
            r"工作\s*经验", r"工作\s*经历", r"项目\s*经验", r"实习\s*经历",
            r"职业\s*经历", r"工作\s*历史", r"Work\s*Experience", r"Employment",
            r"Project\s*Experience", r"Internship",
        ],
        "专业技能": [
            r"专业\s*技能", r"技\s*能", r"技术\s*栈", r"掌握\s*技术",
            r"核心\s*技能", r"专业\s*特长", r"Skills", r"Technical\s*Skills",
            r"Core\s*Competencies",
        ],
        "自我评价": [
            r"自我\s*评价", r"个人\s*总结", r"职业\s*目标", r"求职\s*意向",
            r"个人\s*优势", r"Summary", r"Objective", r"Career\s*Goal",
            r"Self\s*Evaluation",
        ],
        "获奖情况": [
            r"获奖\s*情况", r"荣誉\s*奖项", r"所获\s*荣誉", r"证书\s*资质",
            r"语言\s*能力", r"Awards", r"Honors", r"Certificates",
        ],
    }

    DEFAULT_MAX_CHUNK_SIZE = 1000
    DEFAULT_CHUNK_OVERLAP = 100
    DEFAULT_MIN_CHUNK_SIZE = 100
    DEFAULT_SEPARATORS = ["\n\n", "\n", "。", "；", "，", " ", ""]

    def __init__(
        self,
        max_chunk_size: int = None,
        chunk_overlap: int = None,
        min_chunk_size: int = None,
        separators: List[str] = None,
    ):
        self.max_chunk_size = max_chunk_size or self.DEFAULT_MAX_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or self.DEFAULT_CHUNK_OVERLAP
        self.min_chunk_size = min_chunk_size or self.DEFAULT_MIN_CHUNK_SIZE
        self.separators = separators or self.DEFAULT_SEPARATORS

    def chunk_by_structure(self, text: str) -> List[Chunk]:
        if not text or not text.strip():
            return []

        lines = text.split("\n")
        section_boundaries = self._detect_section_boundaries(lines)

        chunks = []
        chunk_id = 0
        current_pos = 0

        sorted_boundaries = sorted(section_boundaries.items(), key=lambda x: x[1])

        for i, (section_name, start_line) in enumerate(sorted_boundaries):
            if i + 1 < len(sorted_boundaries):
                end_line = sorted_boundaries[i + 1][1]
            else:
                end_line = len(lines)

            content_lines = lines[start_line:end_line]
            content = "\n".join(content_lines).strip()

            if len(content) < self.min_chunk_size and chunks:
                chunks[-1].content += "\n" + content
                chunks[-1].end_pos = current_pos + len(content)
                chunks[-1].token_count = self._estimate_tokens(chunks[-1].content)
            elif content:
                chunk = Chunk(
                    id=chunk_id,
                    content=content,
                    chunk_type="structure",
                    section_name=section_name,
                    start_pos=current_pos,
                    end_pos=current_pos + len(content),
                    token_count=self._estimate_tokens(content),
                )
                chunks.append(chunk)
                chunk_id += 1

            current_pos += len(content) + 1

        unclassified = self._get_unclassified_content(text, section_boundaries, lines)
        if unclassified and len(unclassified) >= self.min_chunk_size:
            chunk = Chunk(
                id=chunk_id,
                content=unclassified,
                chunk_type="structure",
                section_name="未分类",
                start_pos=0,
                end_pos=len(unclassified),
                token_count=self._estimate_tokens(unclassified),
            )
            chunks.insert(0, chunk)

        logger.info(f"结构分块完成: {len(chunks)} 个分块")
        return chunks

    def chunk_recursive(
        self,
        text: str,
        max_size: int = None,
        overlap: int = None,
    ) -> List[Chunk]:
        if not text or not text.strip():
            return []

        max_size = max_size or self.max_chunk_size
        overlap = overlap or self.chunk_overlap

        if len(text) <= max_size:
            return [Chunk(
                id=0,
                content=text,
                chunk_type="recursive",
                section_name="",
                start_pos=0,
                end_pos=len(text),
                token_count=self._estimate_tokens(text),
            )]

        chunks = self._recursive_split(text, self.separators, max_size)

        result = []
        for i, content in enumerate(chunks):
            start_pos = sum(len(c) for c in chunks[:i]) - overlap * i
            start_pos = max(0, start_pos)
            chunk = Chunk(
                id=i,
                content=content,
                chunk_type="recursive",
                section_name="",
                start_pos=start_pos,
                end_pos=start_pos + len(content),
                token_count=self._estimate_tokens(content),
            )
            result.append(chunk)

        result = self._add_overlap(result, overlap)

        logger.info(f"递归分块完成: {len(result)} 个分块")
        return result

    def chunk_hybrid(self, text: str) -> List[Chunk]:
        if not text or not text.strip():
            return []

        structure_chunks = self.chunk_by_structure(text)

        result = []
        chunk_id = 0

        for chunk in structure_chunks:
            if len(chunk.content) <= self.max_chunk_size:
                chunk.id = chunk_id
                result.append(chunk)
                chunk_id += 1
            else:
                sub_chunks = self.chunk_recursive(
                    chunk.content,
                    max_size=self.max_chunk_size,
                    overlap=self.chunk_overlap,
                )
                for sub in sub_chunks:
                    sub.id = chunk_id
                    sub.section_name = chunk.section_name
                    sub.metadata["parent_chunk_type"] = "structure"
                    result.append(sub)
                    chunk_id += 1

        logger.info(f"混合分块完成: {len(result)} 个分块")
        return result

    def get_chunk_summary(self, chunks: List[Chunk]) -> Dict[str, Any]:
        if not chunks:
            return {"total_chunks": 0, "total_chars": 0, "total_tokens": 0}

        total_chars = sum(len(c.content) for c in chunks)
        total_tokens = sum(c.token_count for c in chunks)

        section_counts = {}
        for chunk in chunks:
            name = chunk.section_name or "未分类"
            section_counts[name] = section_counts.get(name, 0) + 1

        return {
            "total_chunks": len(chunks),
            "total_chars": total_chars,
            "total_tokens": total_tokens,
            "avg_chunk_size": total_chars // len(chunks) if chunks else 0,
            "section_distribution": section_counts,
            "chunk_types": {
                "structure": sum(1 for c in chunks if c.chunk_type == "structure"),
                "recursive": sum(1 for c in chunks if c.chunk_type == "recursive"),
            },
        }

    def _detect_section_boundaries(self, lines: List[str]) -> Dict[str, int]:
        boundaries = {}

        for i, line in enumerate(lines):
            clean_line = re.sub(r'[:：\s]', '', line.strip())
            if not clean_line:
                continue

            for section_name, patterns in self.SECTION_PATTERNS.items():
                for pattern in patterns:
                    clean_pattern = re.sub(r'\\s\*', '', pattern)
                    clean_pattern = clean_pattern.replace(' ', '')
                    if re.search(pattern, line, re.IGNORECASE):
                        if section_name not in boundaries:
                            boundaries[section_name] = i
                        break

        return boundaries

    def _get_unclassified_content(
        self,
        text: str,
        boundaries: Dict[str, int],
        lines: List[str],
    ) -> str:
        if not boundaries:
            return ""

        first_section_line = min(boundaries.values())
        if first_section_line == 0:
            return ""

        return "\n".join(lines[:first_section_line]).strip()

    def _recursive_split(
        self,
        text: str,
        separators: List[str],
        max_size: int,
    ) -> List[str]:
        if len(text) <= max_size:
            return [text]

        if not separators:
            return self._split_by_chars(text, max_size)

        separator = separators[0]
        remaining_separators = separators[1:]

        if separator:
            splits = text.split(separator)
        else:
            splits = list(text)

        chunks = []
        current_chunk = ""

        for split in splits:
            if len(current_chunk) + len(split) + len(separator) <= max_size:
                if current_chunk:
                    current_chunk += separator + split
                else:
                    current_chunk = split
            else:
                if current_chunk:
                    chunks.append(current_chunk)

                if len(split) > max_size:
                    sub_chunks = self._recursive_split(
                        split, remaining_separators, max_size
                    )
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                else:
                    current_chunk = split

        if current_chunk:
            chunks.append(current_chunk)

        return self._merge_small_chunks(chunks, max_size)

    def _split_by_chars(self, text: str, max_size: int) -> List[str]:
        chunks = []
        for i in range(0, len(text), max_size):
            chunks.append(text[i : i + max_size])
        return chunks

    def _merge_small_chunks(self, chunks: List[str], max_size: int) -> List[str]:
        if not chunks:
            return chunks

        merged = []
        current = chunks[0]

        for chunk in chunks[1:]:
            if len(current) + len(chunk) + 1 <= max_size:
                current = current + "\n" + chunk
            else:
                if len(current) >= self.min_chunk_size:
                    merged.append(current)
                current = chunk

        if current and len(current) >= self.min_chunk_size:
            merged.append(current)

        return merged

    def _add_overlap(self, chunks: List[Chunk], overlap: int) -> List[Chunk]:
        if overlap <= 0 or len(chunks) <= 1:
            return chunks

        result = []
        for i, chunk in enumerate(chunks):
            content = chunk.content

            if i > 0:
                prev_content = chunks[i - 1].content
                overlap_text = prev_content[-overlap:] if len(prev_content) > overlap else prev_content
                content = overlap_text + content

            chunk.content = content
            chunk.token_count = self._estimate_tokens(content)
            result.append(chunk)

        return result

    def _estimate_tokens(self, text: str) -> int:
        chinese_chars = len(re.findall(r'[\u4e00-\u9fa5]', text))
        other_chars = len(text) - chinese_chars
        return chinese_chars + other_chars // 4
