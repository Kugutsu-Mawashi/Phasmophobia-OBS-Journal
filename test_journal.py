"""Synthetic journal and real loopback HTTP tests; no game required."""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from journal_decoder import JournalDecoder
from journal_bridge import State, make_handler
from journal_memory import ReadError
from test_support import JournalFixture


class JournalTests(JournalFixture):
    def setUp(self):
        super().setUp()
        network, klass = self.obj('Network')
        statics = self.alloc()
        self.m.q(self.base + self.p['slots']['Network'], klass)
        self.m.q(klass + 184, statics)
        self.m.q(statics, network)
        self.player, _ = self.obj('Player')
        self.m.q(network + 0x28, self.player)
        self.journal, _ = self.obj('JournalController')
        self.m.q(self.player + 0xd0, self.journal)
        self.buttons = self.alloc()
        self.m.q(self.journal + 0x1a0, self.buttons)
        self.m.q(self.buttons + 0x18, 7)
        self.refs = []
        # Deliberately shuffled: identify evidence by enum, not UI order.
        for i, evidence in enumerate([4, 7, 1, 6, 2, 5, 3]):
            button, _ = self.obj('EvidenceButton')
            self.refs.append(button)
            self.m.q(self.buttons + 0x20 + i * 8, button)
            self.m.q(button + 0x48, self.journal)
            self.m.i(button + 0x78, evidence)
            self.m.i(button + 0x40, 0)
        self.d = JournalDecoder(self.m, self.base, self.p)
        self.level_values, klass = self.obj('LevelValues')
        statics = self.alloc()
        self.m.q(self.base + self.p['slots']['LevelValues'], klass)
        self.m.q(klass + 184, statics); self.m.q(statics, self.level_values)
        self.difficulty, _ = self.obj('Difficulty')
        self.m.q(self.level_values + 0x40, self.difficulty)
        self.m.i(self.difficulty + 0x18, 2)

    def test_all_three_states_and_ui_reordering(self):
        for value, expected in [(1, 'found'), (2, 'rejected'), (0, 'default')]:
            self.m.i(self.refs[2] + 0x40, value)
            result = self.d.sample()
            self.assertEqual(result['evidence']['emf-5'], expected)
            self.assertEqual(result['evidence']['orbs'], 'default')
            self.assertEqual(len(result['evidence']), 7)

    def test_sample_contains_only_journal_and_difficulty(self):
        self.assertEqual(set(self.d.sample()), {'session_key', 'evidence', 'difficulty'})
        self.assertEqual(set(self.p['slots']), {'Network', 'LevelValues'})
        self.assertEqual(self.p['journal']['player_journal'], 0xd0)
        self.assertEqual(self.p['difficulty']['active'], 0x40)

    def test_active_contract_difficulty_ignores_selected_lobby_difficulty(self):
        selected, _ = self.obj('Difficulty')
        self.m.i(selected + 0x18, 0)
        self.m.q(self.level_values + 0x48, selected)
        self.assertEqual(self.d.sample()['difficulty'], 'Professional')

    def test_standard_custom_challenge_and_apocalypse_difficulties(self):
        names = ['Amateur', 'Intermediate', 'Professional', 'Nightmare', 'Insanity',
                 'Challenge', 'Custom', 'Custom 2', 'Custom 3', 'Apocalypse Bronze',
                 'Apocalypse Silver', 'Apocalypse Gold']
        for value, name in enumerate(names):
            self.m.i(self.difficulty + 0x18, value)
            self.assertEqual(self.d.sample()['difficulty'], name)

    def test_unknown_or_destroyed_difficulty_does_not_break_journal_marks(self):
        self.m.i(self.difficulty + 0x18, 999)
        self.assertIsNone(self.d.sample()['difficulty'])
        self.assertEqual(len(self.d.sample()['evidence']), 7)
        self.m.i(self.difficulty + 0x18, 2)
        self.m.q(self.difficulty + 0x10, 0)
        self.assertIsNone(self.d.sample()['difficulty'])

    def test_unknown_button_state_is_rejected(self):
        self.m.i(self.refs[0] + 0x40, 999)
        with self.assertRaises(ReadError): self.d.sample()

    def test_duplicate_evidence_is_rejected(self):
        self.m.i(self.refs[0] + 0x78, 7)
        with self.assertRaises(ReadError): self.d.sample()

    def test_wrong_journal_owner_is_rejected(self):
        self.m.q(self.refs[0] + 0x48, self.player)
        with self.assertRaises(ReadError): self.d.sample()

    def test_destroyed_button_is_rejected(self):
        self.m.q(self.refs[0] + 0x10, 0)
        with self.assertRaises(ReadError): self.d.sample()

    def test_incomplete_array_is_rejected(self):
        self.m.q(self.buttons + 0x18, 6)
        with self.assertRaises(ReadError): self.d.sample()

    def test_click_during_sample_is_rejected(self):
        address = self.refs[0] + 0x40
        original, calls = self.m.read, 0
        def changing(a, n):
            nonlocal calls
            if a == address:
                calls += 1
                if calls == 2: return (1).to_bytes(4, 'little')
            return original(a, n)
        self.m.read = changing
        with self.assertRaises(ReadError): self.d.sample()

    def test_player_subclass_is_supported(self):
        base = self.d.ptr(self.player)
        klass, name = self.alloc(), self.alloc()
        self.m.q(klass + 0x10, name)
        self.m.put(name, b'PCPlayer\0')
        self.m.q(klass + 0x58, base)
        self.m.q(self.player, klass)
        self.assertEqual(len(self.d.sample()['evidence']), 7)

    def test_scene_transition_is_rejected(self):
        original, calls = self.m.read, 0
        address = self.base + self.p['slots']['LevelValues']
        def changing(a, n):
            nonlocal calls
            if a == address:
                calls += 1
                if calls == 2: return bytes(8)
            return original(a, n)
        self.m.read = changing
        with self.assertRaises(ReadError): self.d.sample()


class BridgeTests(unittest.TestCase):
    def test_session_changes_and_stale_readings(self):
        state = State()
        first = {'session_key': (1, 2, 3), 'evidence': {'emf-5': 'found'}}
        state.publish(first)
        session = state.snapshot()['session']
        state.publish(first)
        self.assertEqual(state.snapshot()['session'], session)
        state.publish({'session_key': (4, 2, 3), 'evidence': {}})
        self.assertNotEqual(state.snapshot()['session'], session)
        with patch('journal_bridge.time.monotonic', return_value=state.updated + 4):
            self.assertFalse(state.snapshot()['available'])
        state.publish(note='Game closed')
        state.last_good -= 2
        state.publish(note='Game closed')
        self.assertEqual(state.snapshot()['evidence'], {})
        self.assertIsNone(state.snapshot()['session'])

    def test_transient_snapshot_failure_keeps_last_valid_marks(self):
        state = State()
        state.publish({'session_key': (1,), 'evidence': {'emf-5': 'found'}})
        state.publish(note='Journal changed during sampling')
        self.assertTrue(state.snapshot()['available'])
        self.assertEqual(state.snapshot()['evidence']['emf-5'], 'found')
        state.last_good -= 2
        state.publish(note='Contract unavailable')
        self.assertFalse(state.snapshot()['available'])

    def test_extra_commands_are_shared_and_survive_journal_refresh(self):
        state = State()
        sample = {'session_key': (1,), 'evidence': {}}
        state.publish(sample)
        state.command('!am'); state.publish(sample)
        self.assertEqual(state.snapshot()['extra_states']['mist'], 'found')
        state.command('!am')
        self.assertEqual(state.snapshot()['extra_states']['mist'], 'default')
        for expected in ('found', 'rejected', 'default'):
            state.command('!as')
            self.assertEqual(state.snapshot()['extra_states']['footprints'], expected)
        state.command('!aw'); state.command('!re')
        self.assertEqual(set(state.snapshot()['extra_states'].values()), {'default'})
        with self.assertRaises(ValueError): state.command('!unknown')
        state.command('!am')
        state.publish({'session_key': (2,), 'evidence': {}})
        self.assertEqual(state.snapshot()['extra_states']['mist'], 'default')

    def test_overlay_heartbeat_identifies_polling_clients(self):
        state = State()
        self.assertIsNone(state.snapshot()['overlay_last_seen_seconds'])
        state.snapshot(overlay=True)
        self.assertLess(state.snapshot()['overlay_last_seen_seconds'], 1)

    def test_control_page_updates_independent_overlay_http_client(self):
        state = State()
        server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(state))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        control_client = urllib.request.build_opener()
        obs_client = urllib.request.build_opener()
        try:
            with control_client.open(base + '/controls') as r:
                self.assertIn(state.control_token.encode(), r.read())
            request = urllib.request.Request(base + '/command', data=b'{"command":"!am"}',
                headers={'Origin': base, 'X-Phasmo-Control': state.control_token, 'Content-Type': 'application/json'})
            with control_client.open(request) as r: self.assertEqual(r.status, 200)
            with obs_client.open(base + '/state?client=overlay') as r:
                data = json.load(r)
                self.assertEqual(data['extra_states']['mist'], 'found')
                self.assertEqual(data['bridge_version'], '2.05.00')
            for headers in ({'Origin': 'https://streamelements.com', 'X-Phasmo-Control': state.control_token},
                            {'Origin': base}):
                request = urllib.request.Request(base + '/command', data=b'{"command":"!am"}', headers=headers)
                with self.assertRaises(urllib.error.HTTPError) as error: control_client.open(request)
                self.assertEqual(error.exception.code, 403)
            with obs_client.open(base + '/overlay?v=2.05.00') as r:
                self.assertIn(b'/local_widget.js?v=2.05.00', r.read())
        finally:
            server.shutdown(); server.server_close(); thread.join()

    def test_http_cors_assets_and_origin_guard(self):
        state = State()
        server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(state))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            req = urllib.request.Request(base + '/state', headers={'Origin': 'https://streamelements.com'})
            with urllib.request.urlopen(req) as response:
                self.assertFalse(json.load(response)['available'])
                self.assertEqual(response.headers['Access-Control-Allow-Origin'], 'https://streamelements.com')
                self.assertEqual(response.headers['Access-Control-Allow-Private-Network'], 'true')
            req = urllib.request.Request(base + '/state', headers={'Origin': 'https://unrelated.example'})
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(req)
            self.assertEqual(error.exception.code, 403)
            req = urllib.request.Request(base + '/state', headers={'Origin': 'https://streamelements.com'}, method='OPTIONS')
            with urllib.request.urlopen(req) as response: self.assertEqual(response.status, 204)
            with urllib.request.urlopen(base + '/overlay') as response:
                self.assertIn(b'Ghost Index', response.read())
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + '/build_profile.json')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__': unittest.main()
