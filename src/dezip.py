"""
CST DE-ZIP 格式自定义解析器

解析 CST Studio Suite 的 .cst 文件以及 MWS.db 中 BLOB 数据的 DE-ZIP 格式。

DE-ZIP 与标准 ZIP 的差异:
1. 本地文件头签名: DE\x03\x04 (标准: PK\x03\x04)
2. 中央目录签名:   DE\x01\x02 (标准: PK\x01\x02)
3. EOCD 签名:      PK\x05\x06 (与标准相同)
4. 中央目录固定头: 50 字节 (标准: 46 字节)
5. compressed_size 字段: 实际存储的是解压后数据的 CRC-32
6. crc 字段: CST 内部元数据, 非真实 CRC
7. 本地文件头文件名: 前 4 字节为实际文件名长度 (LE uint32)
"""

import struct
import zlib
from typing import List, Dict, Optional, Union


class DEZipFile:
    """CST DE-ZIP 格式解析器, 兼容 .cst 文件和 MWS.db BLOB 数据"""

    def __init__(self, data: Union[bytes, bytearray, memoryview, str]):
        if isinstance(data, str):
            with open(data, "rb") as f:
                self._data = f.read()
        else:
            self._data = bytes(data)
        self._entries: List[Dict] = []
        self._name_to_entry: Dict[str, Dict] = {}
        self._parse()

    def _parse(self):
        data = self._data
        eocd_pos = data.rfind(b"PK\x05\x06")
        if eocd_pos == -1:
            raise ValueError("Invalid DE-ZIP: EOCD not found")

        cd_total = struct.unpack_from("<H", data, eocd_pos + 10)[0]
        cd_offset = struct.unpack_from("<I", data, eocd_pos + 16)[0]

        pos = cd_offset
        for _ in range(cd_total):
            sig_pos = data.find(b"DE\x01\x02", pos)
            if sig_pos == -1 or sig_pos > pos + 200:
                break
            pos = sig_pos
            chunk = data[pos : pos + 50]
            if len(chunk) < 50:
                break

            comp = struct.unpack("<H", chunk[10:12])[0]
            decomp_crc = struct.unpack("<I", chunk[20:24])[0]
            disk_size = struct.unpack("<I", chunk[24:28])[0]
            name_len = struct.unpack("<H", chunk[32:34])[0]
            extra_len = struct.unpack("<H", chunk[34:36])[0]
            comment_len = struct.unpack("<H", chunk[36:38])[0]
            lh_offset = struct.unpack("<I", chunk[46:50])[0]

            fname = data[pos + 50 : pos + 50 + name_len].decode("latin-1", errors="replace")

            actual_name_len = struct.unpack("<I", data[lh_offset + 30 : lh_offset + 34])[0]
            data_start = lh_offset + 34 + actual_name_len

            entry = {
                "name": fname,
                "lh_offset": lh_offset,
                "data_start": data_start,
                "comp": comp,
                "decomp_crc": decomp_crc,
                "disk_size": disk_size,
            }
            self._entries.append(entry)
            self._name_to_entry[fname] = entry
            pos += 50 + name_len + extra_len + comment_len

        for i, e in enumerate(self._entries):
            if i + 1 < len(self._entries):
                e["data_end"] = self._entries[i + 1]["lh_offset"]
            else:
                e["data_end"] = cd_offset

    def namelist(self) -> List[str]:
        return [e["name"] for e in self._entries if self._entry_has_data(e)]

    def read(self, name: str) -> bytes:
        entry = self._resolve_name(name)
        if entry is None:
            raise KeyError(f"File not found: {name}")
        if not self._entry_has_data(entry):
            return b""
        raw = self._data[entry["data_start"] : entry["data_end"]]
        return self._decompress(entry, raw)

    def _entry_has_data(self, entry: Dict) -> bool:
        return entry["data_end"] > entry["data_start"]

    @staticmethod
    def _decompress(entry: Dict, raw: bytes) -> bytes:
        if entry["comp"] == 8 and raw:
            try:
                return zlib.decompress(raw, -15)
            except zlib.error:
                pass
        return raw

    def _resolve_name(self, name: str) -> Optional[Dict]:
        if name in self._name_to_entry:
            return self._name_to_entry[name]
        for e in self._entries:
            basename = e["name"].rsplit("/", 1)[-1] if "/" in e["name"] else e["name"]
            if basename == name:
                return e
        return None
