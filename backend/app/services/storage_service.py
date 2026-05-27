import os
import uuid
import shutil
import json
import zipfile
import io
from typing import Optional, Tuple, List, Dict
from datetime import datetime
from fastapi import UploadFile
from app.core.config import settings


class StorageService:
    def __init__(self):
        self.upload_path = settings.UPLOAD_PATH
        self.storage_path = settings.STORAGE_PATH
        self._ensure_directories()

    def _ensure_directories(self):
        os.makedirs(self.upload_path, exist_ok=True)
        os.makedirs(self.storage_path, exist_ok=True)
        os.makedirs(os.path.join(self.storage_path, "exports"), exist_ok=True)
        os.makedirs(os.path.join(self.storage_path, "archives"), exist_ok=True)

    async def save_upload_file(self, file: UploadFile, subfolder: str = "") -> Tuple[str, str]:
        folder = os.path.join(self.upload_path, subfolder)
        os.makedirs(folder, exist_ok=True)

        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(folder, unique_filename)
        relative_path = os.path.join(subfolder, unique_filename) if subfolder else unique_filename

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return relative_path, file_path

    def save_file_from_bytes(self, data: bytes, filename: str, subfolder: str = "") -> Tuple[str, str]:
        folder = os.path.join(self.storage_path, subfolder)
        os.makedirs(folder, exist_ok=True)

        file_extension = os.path.splitext(filename)[1]
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(folder, unique_filename)
        relative_path = os.path.join(subfolder, unique_filename) if subfolder else unique_filename

        with open(file_path, "wb") as buffer:
            buffer.write(data)

        return relative_path, file_path

    def get_file_path(self, relative_path: str, is_upload: bool = True) -> str:
        base_path = self.upload_path if is_upload else self.storage_path
        full_path = os.path.join(base_path, relative_path)
        return full_path if os.path.exists(full_path) else ""

    def file_exists(self, relative_path: str, is_upload: bool = True) -> bool:
        return os.path.exists(self.get_file_path(relative_path, is_upload))

    def delete_file(self, relative_path: str, is_upload: bool = True) -> bool:
        full_path = self.get_file_path(relative_path, is_upload)
        if full_path and os.path.exists(full_path):
            os.remove(full_path)
            return True
        return False

    def list_files(self, subfolder: str = "", is_upload: bool = True) -> List[dict]:
        folder = os.path.join(self.upload_path if is_upload else self.storage_path, subfolder)
        if not os.path.exists(folder):
            return []

        files = []
        for item in os.listdir(folder):
            item_path = os.path.join(folder, item)
            if os.path.isfile(item_path):
                stat = os.stat(item_path)
                files.append({
                    "name": item,
                    "path": os.path.join(subfolder, item),
                    "size": stat.st_size,
                    "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })

        return files

    def get_file_url(self, relative_path: str, is_upload: bool = True) -> str:
        prefix = "/uploads" if is_upload else "/storage"
        return f"{prefix}/{relative_path}"

    def archive_version(self, version_id: int, pages: List[dict]) -> str:
        archive_folder = os.path.join(self.storage_path, "archives", str(version_id))
        os.makedirs(archive_folder, exist_ok=True)

        manifest = {
            "version_id": version_id,
            "created_at": datetime.now().isoformat(),
            "pages": pages
        }

        manifest_path = os.path.join(archive_folder, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)

        return os.path.join("archives", str(version_id), "manifest.json")

    def export_text(self, text: str, filename: str, version_id: Optional[int] = None) -> str:
        subfolder = f"exports/{version_id}" if version_id else "exports"
        folder = os.path.join(self.storage_path, subfolder)
        os.makedirs(folder, exist_ok=True)

        file_path = os.path.join(folder, filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(text)

        return os.path.join(subfolder, filename)

    def export_standard_text(self, book_title: str, version_name: str, pages: List[Dict],
                              author: str = "", dynasty: str = "", description: str = "",
                              annotations: Optional[List[Dict]] = None) -> str:
        export_folder = os.path.join(self.storage_path, "exports")
        os.makedirs(export_folder, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{book_title}_{version_name}_规范整理版.txt"
        safe_filename = "".join(c for c in filename if c.isalnum() or c in '_.-（）()《》')
        file_path = os.path.join(export_folder, safe_filename)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write(f"《{book_title}》\n")
            f.write("=" * 60 + "\n\n")

            if author:
                f.write(f"【作者】{author}\n")
            if dynasty:
                f.write(f"【朝代】{dynasty}\n")
            f.write(f"【版本】{version_name}\n")
            f.write(f"【整理时间】{datetime.now().strftime('%Y年%m月%d日')}\n")
            if description:
                f.write(f"【简介】{description}\n")
            f.write("\n" + "=" * 60 + "\n\n")

            for page in sorted(pages, key=lambda p: p.get("page_number", 0)):
                page_num = page.get("page_number", 0)
                text = page.get("corrected_text") or page.get("ocr_text") or ""

                if text.strip():
                    f.write(f"　　〔第{page_num}页〕\n\n")

                    paragraphs = text.replace('\r', '\n').split('\n')
                    for para in paragraphs:
                        para = para.strip()
                        if para:
                            f.write(f"　　{para}\n\n")

            if annotations:
                f.write("\n" + "=" * 60 + "\n")
                f.write("【注释】\n")
                f.write("=" * 60 + "\n\n")
                for i, ann in enumerate(annotations, 1):
                    ann_text = ann.get("text", "")
                    ann_comment = ann.get("comment", "")
                    ann_type = ann.get("annotation_type", "注")
                    f.write(f"[{i}] {ann_text} —— {ann_type}：{ann_comment}\n")

        return os.path.join("exports", safe_filename)

    def export_tei_xml(self, book_title: str, version_name: str, pages: List[Dict],
                        author: str = "", dynasty: str = "", description: str = "",
                        annotations: Optional[List[Dict]] = None,
                        entities: Optional[List[Dict]] = None) -> str:
        export_folder = os.path.join(self.storage_path, "exports")
        os.makedirs(export_folder, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{book_title}_{version_name}_TEI.xml"
        safe_filename = "".join(c for c in filename if c.isalnum() or c in '_.-（）()《》')
        file_path = os.path.join(export_folder, safe_filename)

        xml_parts = []
        xml_parts.append('<?xml version="1.0" encoding="UTF-8"?>')
        xml_parts.append('<?xml-model href="http://www.tei-c.org/release/xml/tei/custom/schema/relaxng/tei_all.rng" type="application/xml" schematypens="http://relaxng.org/ns/structure/1.0"?>')
        xml_parts.append('<TEI xmlns="http://www.tei-c.org/ns/1.0">')
        xml_parts.append('  <teiHeader>')
        xml_parts.append('    <fileDesc>')
        xml_parts.append(f'      <titleStmt><title>《{self._xml_escape(book_title)}》</title>')
        if author:
            xml_parts.append(f'        <author>{self._xml_escape(author)}</author>')
        xml_parts.append('      </titleStmt>')
        xml_parts.append('      <publicationStmt>')
        xml_parts.append(f'        <publisher>古籍整理平台</publisher>')
        xml_parts.append(f'        <date>{datetime.now().strftime("%Y-%m-%d")}</date>')
        xml_parts.append('      </publicationStmt>')
        xml_parts.append('      <sourceDesc>')
        xml_parts.append(f'        <p>版本：{self._xml_escape(version_name)}</p>')
        if dynasty:
            xml_parts.append(f'        <p>朝代：{self._xml_escape(dynasty)}</p>')
        if description:
            xml_parts.append(f'        <p>{self._xml_escape(description)}</p>')
        xml_parts.append('      </sourceDesc>')
        xml_parts.append('    </fileDesc>')

        if entities:
            xml_parts.append('    <encodingDesc>')
            xml_parts.append('      <listPerson>')
            for ent in entities:
                if ent.get("entity_type") == "person":
                    xml_parts.append(f'        <person xml:id="person_{ent.get("id", "")}">')
                    xml_parts.append(f'          <persName>{self._xml_escape(ent.get("name", ""))}</persName>')
                    if ent.get("description"):
                        xml_parts.append(f'          <note>{self._xml_escape(ent["description"])}</note>')
                    xml_parts.append('        </person>')
            xml_parts.append('      </listPerson>')
            xml_parts.append('      <listPlace>')
            for ent in entities:
                if ent.get("entity_type") == "place":
                    xml_parts.append(f'        <place xml:id="place_{ent.get("id", "")}">')
                    xml_parts.append(f'          <placeName>{self._xml_escape(ent.get("name", ""))}</placeName>')
                    if ent.get("description"):
                        xml_parts.append(f'          <note>{self._xml_escape(ent["description"])}</note>')
                    xml_parts.append('        </place>')
            xml_parts.append('      </listPlace>')
            xml_parts.append('    </encodingDesc>')

        xml_parts.append('  </teiHeader>')
        xml_parts.append('  <text>')
        xml_parts.append('    <body>')

        for page in sorted(pages, key=lambda p: p.get("page_number", 0)):
            page_num = page.get("page_number", 0)
            text = page.get("corrected_text") or page.get("ocr_text") or ""

            if text.strip():
                xml_parts.append(f'      <pb n="{page_num}"/>')
                paragraphs = text.replace('\r', '\n').split('\n')
                for para in paragraphs:
                    para = para.strip()
                    if para:
                        xml_parts.append(f'      <p>{self._xml_escape(para)}</p>')

        if annotations:
            xml_parts.append('      <div type="notes">')
            xml_parts.append('        <head>注释</head>')
            for i, ann in enumerate(annotations, 1):
                ann_text = ann.get("text", "")
                ann_comment = ann.get("comment", "")
                ann_type = ann.get("annotation_type", "注")
                xml_parts.append(f'        <note n="{i}" type="{self._xml_escape(ann_type)}">')
                xml_parts.append(f'          <span>{self._xml_escape(ann_text)}</span>')
                xml_parts.append(f'          <p>{self._xml_escape(ann_comment)}</p>')
                xml_parts.append('        </note>')
            xml_parts.append('      </div>')

        xml_parts.append('    </body>')
        xml_parts.append('  </text>')
        xml_parts.append('</TEI>')

        with open(file_path, "w", encoding="utf-8") as f:
            f.write('\n'.join(xml_parts))

        return os.path.join("exports", safe_filename)

    def export_json(self, book_title: str, version_name: str, pages: List[Dict],
                     author: str = "", dynasty: str = "", description: str = "",
                     annotations: Optional[List[Dict]] = None,
                     entities: Optional[List[Dict]] = None) -> str:
        export_folder = os.path.join(self.storage_path, "exports")
        os.makedirs(export_folder, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{book_title}_{version_name}_结构化.json"
        safe_filename = "".join(c for c in filename if c.isalnum() or c in '_.-（）()《》')
        file_path = os.path.join(export_folder, safe_filename)

        export_data = {
            "metadata": {
                "title": book_title,
                "author": author,
                "dynasty": dynasty,
                "version": version_name,
                "description": description,
                "exported_at": datetime.now().isoformat(),
                "page_count": len(pages)
            },
            "pages": [
                {
                    "page_number": p.get("page_number", 0),
                    "image_path": p.get("image_path", ""),
                    "ocr_text": p.get("ocr_text", ""),
                    "corrected_text": p.get("corrected_text", ""),
                    "text": p.get("corrected_text") or p.get("ocr_text") or ""
                }
                for p in sorted(pages, key=lambda x: x.get("page_number", 0))
            ],
            "full_text": "\n".join([
                (p.get("corrected_text") or p.get("ocr_text") or "")
                for p in sorted(pages, key=lambda x: x.get("page_number", 0))
            ]),
            "annotations": annotations or [],
            "entities": entities or []
        }

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)

        return os.path.join("exports", safe_filename)

    def export_package(self, book_title: str, version_name: str, pages: List[Dict],
                        author: str = "", dynasty: str = "", description: str = "",
                        annotations: Optional[List[Dict]] = None,
                        entities: Optional[List[Dict]] = None,
                        image_paths: Optional[Dict[int, str]] = None) -> str:
        export_folder = os.path.join(self.storage_path, "exports")
        os.makedirs(export_folder, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{book_title}_{version_name}_整理成果.zip"
        safe_filename = "".join(c for c in filename if c.isalnum() or c in '_.-（）()《》')
        file_path = os.path.join(export_folder, safe_filename)

        with zipfile.ZipFile(file_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            standard_path = self.export_standard_text(
                book_title, version_name, pages, author, dynasty, description, annotations
            )
            standard_full = os.path.join(self.storage_path, standard_path)
            if os.path.exists(standard_full):
                zf.write(standard_full, os.path.basename(standard_full))

            tei_path = self.export_tei_xml(
                book_title, version_name, pages, author, dynasty, description, annotations, entities
            )
            tei_full = os.path.join(self.storage_path, tei_path)
            if os.path.exists(tei_full):
                zf.write(tei_full, os.path.basename(tei_full))

            json_path = self.export_json(
                book_title, version_name, pages, author, dynasty, description, annotations, entities
            )
            json_full = os.path.join(self.storage_path, json_path)
            if os.path.exists(json_full):
                zf.write(json_full, os.path.basename(json_full))

            readme = f"""《{book_title}》整理成果说明
{'=' * 60}

作者：{author}
朝代：{dynasty}
版本：{version_name}
整理时间：{datetime.now().strftime('%Y年%m月%d日')}

文件说明：
- {os.path.basename(standard_full)}：规范古籍格式文本
- {os.path.basename(tei_full)}：TEI/XML 结构化格式（用于学术交流）
- {os.path.basename(json_full)}：JSON 结构化数据

共计 {len(pages)} 页，{len(annotations or [])} 条注释。
"""
            zf.writestr("README.txt", readme.encode("utf-8"))

            if image_paths:
                zf.writestr("images/", b"")
                for page_num, img_rel_path in image_paths.items():
                    img_full = os.path.join(self.upload_path, img_rel_path)
                    if os.path.exists(img_full):
                        arcname = f"images/page_{page_num:04d}{os.path.splitext(img_rel_path)[1]}"
                        zf.write(img_full, arcname)

        return os.path.join("exports", safe_filename)

    def _xml_escape(self, text: str) -> str:
        if not text:
            return ""
        return (text.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                    .replace('"', "&quot;")
                    .replace("'", "&apos;"))
