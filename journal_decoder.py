"""Read the local player's journal marks and active difficulty."""
from journal_memory import JournalMemory, ReadError

EVIDENCE_IDS = {
    'EMF': 'emf-5', 'ultraViolet': 'uv-handprint',
    'GhostWritingBook': 'writing', 'Temperature': 'freezing',
    'DotsProjector': 'dots', 'GhostOrb': 'orbs', 'SpiritBox': 'spirit-box',
}
BUTTON_STATES = {0: 'default', 1: 'found', 2: 'rejected'}


class JournalDecoder(JournalMemory):
    def current_difficulty(self, level=None):
        layout = self.profile['difficulty']
        level = self.singleton('LevelValues') if level is None else level
        difficulty = self.check_class(self.ptr(level + layout['active']), 'Difficulty')
        kind = self.integer(difficulty + layout['kind'])
        name = layout['types'].get(str(kind))
        if name is None:
            raise ReadError('Difficulty is not initialized.')
        if (self.ptr(level + layout['active']) != difficulty or
                self.integer(difficulty + layout['kind']) != kind):
            raise ReadError('Difficulty changed during sampling.')
        return {'Custom2': 'Custom 2', 'Custom3': 'Custom 3',
                'ApocalypseBronze': 'Apocalypse Bronze',
                'ApocalypseSilver': 'Apocalypse Silver',
                'ApocalypseGold': 'Apocalypse Gold'}.get(name, name)

    def sample(self):
        level = self.singleton('LevelValues')
        network = self.singleton('Network')
        player = self.check_class(self.ptr(network + 0x28), 'Player', derived=True)
        layout = self.profile['journal']
        journal = self.check_class(self.ptr(player + layout['player_journal']), 'JournalController')
        buttons = self.ptr(journal + layout['buttons'])
        if self.ptr(buttons + 0x18) != 7:
            raise ReadError('Waiting for all seven journal evidence buttons.')
        refs = [self.ptr(buttons + 0x20 + i * 8) for i in range(7)]
        states, readings = {}, []
        for button in refs:
            self.check_class(button, 'EvidenceButton')
            if self.ptr(button + layout['button_journal']) != journal:
                raise ReadError('Journal button belongs to another journal.')
            evidence = self.integer(button + layout['button_evidence'])
            state = self.integer(button + layout['button_state'])
            key = EVIDENCE_IDS.get(self.profile['evidence_types'].get(str(evidence)))
            if key is None or key in states or state not in BUTTON_STATES:
                raise ReadError('Journal button data could not be validated.')
            states[key] = BUTTON_STATES[state]
            readings.append((button, evidence, state))
        try:
            difficulty = self.current_difficulty(level)
        except ReadError:
            difficulty = None
        # Read back the small snapshot before publishing it. A click, respawn
        # or scene transition must not produce a mixed set of selections.
        for button, evidence, state in readings:
            if (self.integer(button + layout['button_evidence']) != evidence or
                    self.integer(button + layout['button_state']) != state or
                    self.ptr(button + layout['button_journal']) != journal):
                raise ReadError('Journal changed during sampling; refreshing.')
        if (self.singleton('LevelValues') != level or
                self.ptr(network + 0x28) != player or
                self.ptr(player + layout['player_journal']) != journal or
                self.ptr(journal + layout['buttons']) != buttons or
                self.ptr(buttons + 0x18) != 7 or
                [self.ptr(buttons + 0x20 + i * 8) for i in range(7)] != refs):
            raise ReadError('Contract or journal changed during sampling; refreshing.')
        return {'session_key': (level, player, journal), 'evidence': states,
                'difficulty': difficulty}
