"""Independent synthetic IMs. Offsets prove anchoring, not semantic agreement."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import defensive_expression as d
import simple_pass
import validate_response
from defensive_fixture import structural_defensive
from editorial_fixture import structural_review


def span(text, quote):
    start = text.index(quote)
    return dict(start=start, end=start + len(quote), quote=quote)


def boundary(text, quote, loss):
    return dict(kept=span(text, quote), loss=loss)


class ParagraphLimitTests(unittest.TestCase):
    def setUp(self):
        self.distinct = '借阅人不能转借原件；交回前不能解除登记。'
        self.different = structural_defensive(self.distinct)
        self.different['paragraph_limits'][0]['boundaries'] = [
            boundary(self.distinct, '不能转借原件', '转借权限会不清楚。'),
            boundary(self.distinct, '交回前不能解除登记', '会漏掉解除登记的先决条件。')]
        self.kept = '这次核对纸质回执'
        self.cut = '，本轮核对的对象就是纸质回执'
        self.text = self.kept + self.cut + '；签字后交回原件。'

    def repeat(self, text, kept, *cuts):
        record = structural_defensive(text)
        spans = [span(text, s) for s in cuts]
        issue = d.item(text, spans[0]['start'], spans[-1]['end'])
        issue.update(classification='excess', reader_effect='再读一遍同一范围才读到交回要求。',
                     protected_meaning='核对对象和交回原件的条件不变。',
                     reason='对照保留句后，删除这些字不改变本轮核对范围。',
                     prior_context=kept, direct_alternative=kept, excess_spans=spans)
        record['items'] = [issue]
        row = boundary(text, kept, '删掉会失去本轮核对范围。')
        row['repeat_issue'] = issue['issue_id']
        record['paragraph_limits'] = [dict(start=0, status='reviewed', boundaries=[row])]
        return record

    def test_distinct_objects_need_two_anchored_losses(self):
        self.assertEqual(d.validate(self.different, self.distinct), [])
        self.assertEqual(d.summary(self.different, self.distinct)['D'], 0)
        for field, bad in [('loss', 'pending'), ('loss', '转借权限会不清楚。'),
                           ('kept', span(self.distinct, '不能')), ('kept', span(self.distinct, '不能转借原件'))]:
            record = copy.deepcopy(self.different)
            record['paragraph_limits'][0]['boundaries'][1][field] = bad
            self.assertTrue(d.validate(record, self.distinct))

    def test_detection_is_not_a_verdict_and_cannot_be_skipped(self):
        for separator in ('；', '。', '，'):
            text = self.distinct.replace('；', separator)
            self.assertEqual(len(d.template(text)['paragraph_limits']), 1)
        for separator in ('\n', '\r\n', '\r'):
            self.assertNotIn('paragraph_limits', d.template(self.distinct.replace('；', separator)))
        for bad in ([], None, [dict(start=4, status='reviewed', boundaries=[])]):
            record = dict(self.different, paragraph_limits=bad)
            self.assertTrue(d.validate(record, self.distinct))
        pending = dict(self.different, paragraph_limits=d.template(self.distinct)['paragraph_limits'])
        metrics = d.summary(pending, self.distinct)
        self.assertEqual((metrics['status'], metrics['pending_paragraphs']), ('pending', 1))
        self.assertIsNone(metrics['R_percent'])
        self.assertFalse(metrics['completion_eligible'])
        self.assertIn('paragraph_limits unresolved pending', d.validate(pending, self.distinct))

    def test_punctuation_english_cues_and_placeholder_prose_are_not_evidence(self):
        text = 'Do not erase the receipt; do not close the ledger before signing.'
        record = structural_defensive(text)
        bounds = record['paragraph_limits'][0]['boundaries']
        bounds[0]['kept'] = span(text, 'Do not')
        self.assertIn('paragraph_limits quote the clause, not only its cue', d.validate(record, text))
        bounds[0]['kept'] = span(text, ';')
        self.assertIn('paragraph_limits evidence needs words, not punctuation', d.validate(record, text))
        ordinary = structural_defensive(self.text)
        ordinary['whole_text_review'] = 'PENDING'
        self.assertTrue(d.validate(ordinary, self.text))

    def test_zero_signal_repeat_has_one_existing_issue_and_preserves_condition(self):
        self.assertEqual(d.signals(self.text), [])
        record = self.repeat(self.text, self.kept, self.cut)
        self.assertEqual(d.validate(record, self.text, final=False), [])
        metrics = d.summary(record, self.text)
        self.assertEqual((metrics['D'], metrics['excess_characters']), (1, len(self.cut)))
        self.assertFalse(metrics['completion_eligible'])
        self.assertTrue(any('original writer' in e for e in d.validate(record, self.text)))
        fixed = self.text.replace(self.cut, '')
        self.assertEqual(fixed, '这次核对纸质回执；签字后交回原件。')
        self.assertTrue(d.validate(record, fixed))
        self.assertEqual(d.validate(structural_defensive(fixed), fixed), [])

    def test_three_wordings_one_issue_even_when_anchor_follows_cuts(self):
        first, second = '核对的是纸质回执，', '核对对象为纸质回执，'
        text = first + second + self.kept + '。'
        record = self.repeat(text, self.kept, first, second)
        result = d.summary(record, text)
        self.assertEqual((result['D'], result['excess_characters']), (1, len(first + second)))

    def test_same_paragraph_can_have_a_repeat_and_a_distinct_limit(self):
        kept, cut, condition = '不能转借原件', '，原件不能交给别人借用', '交回前不能解除登记'
        text = kept + cut + '；' + condition + '。'
        record = self.repeat(text, kept, cut)
        # Preserve separate word-level dispositions as well as the comparison.
        for quote in (kept, condition):
            anchor = span(text, quote)
            issue = d.item(text, anchor['start'], anchor['end'])
            issue.update(classification='retain', reader_effect='会漏读禁止事项。', reason='明确借阅要求。',
                         protected_meaning=quote, prior_context='前文未说明这项要求。', direct_alternative=quote)
            record['items'].append(issue)
        self.assertIn('paragraph_limits uncovered signal in reviewed paragraph',
                      d.validate(record, text, final=False))
        record['paragraph_limits'][0]['boundaries'].append(boundary(text, condition, '保留解除登记的条件。'))
        self.assertEqual(d.validate(record, text, final=False), [])
        self.assertEqual(d.summary(record, text)['D'], 1)

    def test_cut_must_be_exact_separate_local_and_linked(self):
        base = self.repeat(self.text, self.kept, self.cut)
        for mutation in ('changed-quote', 'overlap', 'no-cut', 'retain', 'bad-link', 'cross-paragraph'):
            record, text = copy.deepcopy(base), self.text
            row = record['paragraph_limits'][0]['boundaries'][0]
            issue = record['items'][0]
            if mutation == 'changed-quote':
                row['kept']['quote'] += '？'
            elif mutation == 'overlap':
                row['kept'] = span(text, self.cut)
            elif mutation == 'no-cut':
                issue.update(excess_spans=[], unmeasured_reason='整段不合适。')
            elif mutation == 'retain':
                issue.update(classification='retain', excess_spans=[])
            elif mutation == 'bad-link':
                row['repeat_issue'] = []
            else:
                text = self.kept + '\n' + self.cut
                record = self.repeat(text, self.kept, self.cut)
            with self.subTest(mutation=mutation):
                self.assertTrue(d.validate(record, text, final=False))

    def test_full_delivery_checks_recommendation_and_every_alternative(self):
        axes = ('expression', 'selection', 'meaning')
        texts = [self.kept + '；签字后交回原件。', self.text]
        for rec, alt in (texts, texts[::-1]):
            payload = dict(simple_pass.candidate(rec), decision='polish', alternatives=[
                dict(label='交回说明', text=alt, rationale='不同的行文次序。')])
            review, variant = (structural_review(axes, 'bound', t, self.text) for t in (rec, alt))
            target = variant if alt == self.text else review
            target['checks']['selection']['context_review']['defensive_expression'] = self.repeat(
                self.text, self.kept, self.cut)
            review['variants'] = [variant]
            errors = validate_response.validate_delivery(payload, self.text, review, 'bound')
            self.assertTrue(any('original writer' in e for e in errors))

    def test_exact_copy_contract_is_unchanged(self):
        text = '文件已上传。'
        req = dict(task='check-original', scope='shared-low-risk-preview', intent='acknowledgement',
                   prompt='检查给组内同事的确认消息。')
        self.assertTrue(simple_pass.eligible(simple_pass.candidate(text), text, req))
        self.assertEqual(set(simple_pass.template('bound')),
                         {'profile', 'artifact_binding', 'fact_intent', 'privacy_authority', 'context_cue'})
        self.assertNotIn('paragraph_limits', d.template(text))
        for complex_text in (self.text, self.distinct, text + '尚未归档。'):
            self.assertFalse(simple_pass.eligible(simple_pass.candidate(complex_text), complex_text, req))


if __name__ == '__main__':
    unittest.main()
