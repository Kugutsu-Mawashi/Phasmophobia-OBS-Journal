"""Detect corruption of the embedded icon bytes in the generated OBS page."""
import base64
from html.parser import HTMLParser
from pathlib import Path
import struct
import unittest
import zlib


class Images(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.values = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.values.append(dict(attrs)['src'])


class AssetTests(unittest.TestCase):
    def test_obs_icons_match_original_markup_and_have_valid_png_chunks(self):
        root = Path(__file__).parent / 'overlay'
        original = Images((root / 'widget.html').read_text()).values
        local = Images((root / 'index.html').read_text()).values
        self.assertEqual(len(original), 10)
        self.assertEqual(local, original)
        for source in local:
            blob = base64.b64decode(source.split(',', 1)[1], validate=True)
            if not blob.startswith(b'\x89PNG\r\n\x1a\n'):
                continue
            offset = 8
            while offset < len(blob):
                size = struct.unpack_from('>I', blob, offset)[0]
                chunk = blob[offset + 4:offset + 8 + size]
                crc = struct.unpack_from('>I', blob, offset + 8 + size)[0]
                self.assertEqual(zlib.crc32(chunk) & 0xffffffff, crc)
                offset += size + 12
            self.assertEqual(offset, len(blob))


if __name__ == '__main__':
    unittest.main()
