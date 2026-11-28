from unittest import TestCase
from unittest.mock import patch

from evaluation.report import transfer


class TransferEvidenceTests(TestCase):
    folder = transfer.ROOT / 'evaluation/engineering/generalization-check'

    def test_partial_output_and_complete_stream_are_separate(self):
        result = transfer.transfer_evidence(self.folder)
        rows = [arm for trial in result['trials'] for arm in trial['drawings'].values()]
        self.assertEqual(len(rows), 4)
        self.assertTrue(any(row['hasImage'] and not row['complete'] for row in rows))

    def test_changed_critic_pixels_invalidate_the_comparison(self):
        read = transfer.read
        def altered(path):
            data = read(path)
            if data.get('phase') == 'critic':
                data['imageSha256'] = 'different'
            return data
        with patch.object(transfer, 'read', altered), self.assertRaisesRegex(ValueError, 'Critic inputs changed'):
            transfer.transfer_evidence(self.folder)
