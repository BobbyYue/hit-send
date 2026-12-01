"""Synthetic structural records only; never a semantic-quality verdict."""
import defensive_expression as defensive


def structural_defensive(text, profile='functional'):
    record = defensive.template(text, profile)
    record['whole_text_review'] = 'STRUCTURAL FIXTURE: current supplied surface only, no semantic acceptance claim.'
    for entry in record['items']:
        entry.update(classification='retain', reason='STRUCTURAL FIXTURE: exact-text binding test.',
                     reader_effect='STRUCTURAL FIXTURE: reader-effect field.',
                     protected_meaning='STRUCTURAL FIXTURE: meaning field.',
                     prior_context='STRUCTURAL FIXTURE: earlier-context field.',
                     direct_alternative=entry['quote'])
    # Only for existing schema/metric tests. These synthetic dispositions do
    # not resolve a real paragraph; editorial examples use their own evidence.
    paragraphs = dict(defensive.paragraph_signals(text))
    for row in record.get('paragraph_limits', []):
        end, hits = paragraphs[row['start']]
        starts = [a for a, _ in hits]
        row.update(status='reviewed', boundaries=[
            {'kept': {'start': a, 'end': b, 'quote': text[a:b]},
             'loss': f'STRUCTURAL FIXTURE: evidence location {a} only.'}
            for a, b in zip(starts, starts[1:] + [end])])
    return record
