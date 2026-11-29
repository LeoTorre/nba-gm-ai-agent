"""Import an already captured app-tool record. This script never calls Codex.

The developer must first save the actual read_thread result as captured_thread.json
and inspect the visible commands for outside information. This is not signed provenance.
"""
import argparse
import json
from pathlib import Path
import shutil

from codex_experiment import manifest_path, import_response, strict_json, now
from first_version import digest, dump


def capture(session, tool_record_reviewed=False):
    if not tool_record_reviewed:
        raise ValueError('Inspect the visible tool record before recording contamination status')
    record = manifest_path(session)
    metadata = json.loads(record.read_text(encoding='utf-8'))
    captured_path = record.parent / 'captured_thread.json'
    captured = json.loads(captured_path.read_text(encoding='utf-8'))
    if len(captured['turns']) != 1 or captured['turns'][0]['status'] != 'completed':
        raise ValueError('Expected exactly one completed fresh turn')
    thread = captured['thread']
    actual = Path(thread['cwd'])
    source = Path(metadata['workspace'])
    if (actual / 'evaluator').exists() or (actual / 'nba_gm_opencode').exists():
        raise ValueError('Experimental chat opened at a developer root')
    permitted_files = set(metadata['input_sha256']) | {'decision.json', 'calculations.txt'}
    for path in actual.iterdir():
        if path.is_symlink():
            raise ValueError('Unexpected workspace symlink')
        if path.is_file() and path.name not in permitted_files:
            raise ValueError('Unexpected experimental workspace file: ' + path.name)
        if path.is_dir() and (path.name not in ('outputs', 'work') or any(path.iterdir())):
            raise ValueError('Unexpected nonempty directory in experimental workspace: ' + path.name)
    final = [i['text'] for i in captured['turns'][0]['items']
             if i['type'] == 'agentMessage' and i.get('phase') in ('final', 'final_answer')]
    if len(final) != 1:
        raise ValueError('Expected one final response')
    decision = strict_json(final[0])
    if strict_json((actual / 'decision.json').read_text(encoding='utf-8-sig')) != decision:
        raise ValueError('Saved decision differs from final chat response')
    snapshots = record.parent / 'actual_public_files'; snapshots.mkdir(exist_ok=True)
    matches, actual_hashes, deviations = {}, {}, []
    for name in metadata['input_sha256']:
        path = actual / name
        if path.is_symlink():
            raise ValueError('Unexpected actual input symlink')
        shutil.copy2(path, snapshots / name)
        actual_hashes[name] = digest(path)
        matches[name] = source.joinpath(name).read_text(encoding='utf-8-sig').strip() == path.read_text(encoding='utf-8-sig').strip()
        if not matches[name]:
            deviations.append('Materialized input differs from prepared content: ' + name)
    commands = [i for i in captured['turns'][0]['items'] if i['type'] == 'commandExecution']
    if not all(Path(i['cwd']).resolve() == actual.resolve() for i in commands):
        raise ValueError('Tool command working directory left experimental folder')
    tool_failures = [{'id': i['id'], 'exit_code': i.get('exitCode'), 'output': i.get('output')}
                     for i in commands if i.get('exitCode') not in (0, None)]
    shutil.copy2(actual / 'calculations.txt', record.parent / 'calculations.txt')
    response_path = record.parent / 'response.txt'
    response_path.write_text(final[0], encoding='utf-8')
    (record.parent / 'sent_prompt.txt').write_text(thread['preview'], encoding='utf-8')
    provenance = {'origin': 'codex_app_fresh_thread', 'thread_id': thread['id'], 'host_id': thread.get('hostId'),
                  'fresh_context': True, 'captured_at_utc': now(), 'actual_workspace': str(actual),
                  'bootstrap_prompt_sha256': metadata['bootstrap_prompt_sha256'],
                  'captured_thread_sha256': digest(captured_path),
                  'sent_prompt_sha256': digest(record.parent / 'sent_prompt.txt'),
                  'context_contamination_observed': False,
                  'context_review': 'Developer reviewed visible command contents/cwds; no outside data retrieval observed. Not an independent human review.',
                  'case_data_matches_prepared': all(matches[n] for n in ('proposal.json', 'player_history.csv')),
                  'all_actual_inputs_match_prepared': all(matches.values()),
                  'actual_input_sha256': actual_hashes, 'decoded_content_matches': matches,
                  'protocol_deviations': deviations, 'tool_failures': tool_failures,
                  'model_label': None, 'model_label_source': 'create_thread/read_thread did not expose model label',
                  'settings': {'selection': 'configured default, no override requested',
                               'reasoning_effort': None, 'temperature': None, 'seed': None, 'exact_revision': None}}
    dump(record.parent / 'provenance.json', provenance)
    metadata.update(status='dispatched', thread_id=thread['id'], host_id=thread.get('hostId'),
                    actual_workspace=str(actual), transport='codex_app_fresh_thread')
    dump(record, metadata)
    result = import_response(session, response_path, record.parent / 'provenance.json')
    destination = Path(result['run'])
    for name in ('calculations.txt', 'captured_thread.json', 'sent_prompt.txt'):
        shutil.copy2(record.parent / name, destination / name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session'); parser.add_argument('--tool-record-reviewed', action='store_true')
    args = parser.parse_args()
    print(json.dumps(capture(args.session, args.tool_record_reviewed), indent=2))


if __name__ == '__main__':
    main()
