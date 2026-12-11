"""Synthetic memory fixtures for journal-only tests."""
import json
from pathlib import Path
import struct
import unittest
from journal_memory import ReadError


class Memory:
    def __init__(self): self.data = {}
    def put(self, address, data):
        for index, value in enumerate(data): self.data[address + index] = value
    def q(self, address, value): self.put(address, struct.pack('<Q', value))
    def i(self, address, value): self.put(address, struct.pack('<i', value))
    def read(self, address, size):
        try: return bytes(self.data[address + index] for index in range(size))
        except KeyError: raise ReadError('unmapped')


class JournalFixture(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((Path(__file__).parent / 'build_profile.json').read_text())
        self.m = Memory()
        self.base, self.next = 0x180000000, 0x100000
        self.objects = {}

    def alloc(self):
        address = self.next
        self.next += 0x1000
        return address

    def obj(self, name):
        address, klass, text = self.alloc(), self.alloc(), self.alloc()
        self.m.q(address, klass)
        self.m.q(address + 16, 0x999999)
        self.m.q(klass + 16, text)
        self.m.put(text, name.encode() + b'\0')
        self.objects[name] = address
        return address, klass


class BuildProfileRvaTests(unittest.TestCase):
    def test_december_10_singleton_locations(self):
        profile = json.loads((Path(__file__).parent / 'build_profile.json').read_text())
        self.assertEqual(profile['slots'], {'Network': 0x6996248, 'LevelValues': 0x6a28410})
