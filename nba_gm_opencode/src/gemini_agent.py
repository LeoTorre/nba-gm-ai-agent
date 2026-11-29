"""Isolated Gemini numerical GM engine. No evaluator keys, shell, web or generic file tool.

One run = one stateless conversation, potentially several function-calling requests.
Credentials are used only by the official SDK client and never enter model contents.
"""
import base64
import datetime
import importlib.metadata
import json
import logging
import os
from pathlib import Path
import sys
import time

from calculator_mcp import calculate
from local_gm import load_case
from validate_output import validate
from codex_experiment import strict_json

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'gemini-3.8-flash'
SDK_VERSION = '3.6.1'
MAX_CALLS = 12
SETTINGS = {'thinking_level': 'LOW', 'include_thoughts': False, 'max_output_tokens': 8192,
            'candidate_count': 1, 'temperature': None, 'seed': None,
            'automatic_function_calling': False, 'sdk_attempts_including_original': 1,
            'minimum_request_spacing_seconds': 6, 'built_in_web_or_code_execution': False}


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def get_key():
    key = os.environ.get('GEMINI_API_KEY')
    if not key and os.name == 'nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as handle:
                key = winreg.QueryValueEx(handle, 'GEMINI_API_KEY')[0]
        except OSError:
            pass
    if not isinstance(key, str) or not key.strip():
        raise ValueError('GEMINI_API_KEY is missing')
    return key.strip()


def pack(value):
    if isinstance(value, bytes):
        return {'__sdk_bytes_base64__': base64.b64encode(value).decode('ascii')}
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [pack(v) for v in value]
    if hasattr(value, 'model_dump'):
        return pack(value.model_dump(mode='python', exclude_none=True))
    return value


def unpack(value):
    if isinstance(value, dict):
        if set(value) == {'__sdk_bytes_base64__'}:
            return base64.b64decode(value['__sdk_bytes_base64__'])
        return {k: unpack(v) for k, v in value.items()}
    if isinstance(value, list):
        return [unpack(v) for v in value]
    return value


def save(path, value, key=None):
    text = json.dumps(pack(value), indent=2, ensure_ascii=False, default=str, allow_nan=False)
    if key:
        text = text.replace(key, '[REDACTED]')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(text, encoding='utf-8')
    temporary.replace(path)


def sdk():
    deps = ROOT / '.gemini_deps'
    if deps.is_dir():
        sys.path.insert(0, str(deps))
    from google import genai
    from google.genai import types
    if importlib.metadata.version('google-genai') != SDK_VERSION:
        raise ValueError('SDK version differs from the reviewed pinned version')
    return genai, types


def make_client(key):
    genai, types = sdk()
    logging.disable(logging.CRITICAL)  # HTTP/debug logs must never contain credentials.
    return genai.Client(api_key=key, enterprise=False, vertexai=False,
                        http_options=types.HttpOptions(
                            base_url='https://generativelanguage.googleapis.com', api_version='v1beta',
                            timeout=60000, retry_options=types.HttpRetryOptions(attempts=1)))


def check_billing(evidence, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    required = (evidence.get('model_id') == MODEL and evidence.get('billing_tier') == 'Free'
                and evidence.get('paid_billing_configured') is False
                and evidence.get('standard_input_price_usd_per_million') == 0
                and evidence.get('standard_output_price_usd_per_million') == 0
                and evidence.get('project_id') and evidence.get('source') == 'user_ai_studio_billing_screenshots')
    if not required:
        raise ValueError('Free access not established: verify the key-associated project, free tier and model pricing')
    age = now - datetime.datetime.fromisoformat(evidence['verified_utc'])
    if not datetime.timedelta(0) <= age <= datetime.timedelta(hours=24):
        raise ValueError('Billing/pricing evidence is stale; recheck before generation')


def tool_declarations(schema, players):
    empty = {'type': 'object', 'properties': {}, 'additionalProperties': False}
    return [
        {'name': 'read_case', 'description': 'Read this single anonymous proposal, objective and data limitations.', 'parameters_json_schema': empty},
        {'name': 'get_player_history', 'description': 'Retrieve permitted historical observations for a player in this proposal only. Blank is missing, not zero.',
         'parameters_json_schema': {'type': 'object', 'required': ['player_id'], 'additionalProperties': False,
                                   'properties': {'player_id': {'type': 'string', 'enum': sorted(players)}, 'season_end': {'type': 'integer'}}}},
        {'name': 'calculate', 'description': 'Arithmetic only: numbers, lists, + - * /, sum, mean, min, max, abs and round. No code execution or file access.',
         'parameters_json_schema': {'type': 'object', 'required': ['expression'], 'additionalProperties': False,
                                   'properties': {'expression': {'type': 'string'}}}},
        {'name': 'submit_decision', 'description': 'Commit your final structured GM decision after investigating evidence and making at least two calculations. No more model requests follow a valid submission.',
         'parameters_json_schema': schema},
    ]


class PublicCaseTools:
    def __init__(self, workspace):
        self.workspace = Path(workspace)
        self.proposal, self.history, self.cutoff = load_case(workspace)
        self.run = json.loads((self.workspace / 'RUN.json').read_text(encoding='utf-8'))
        self.schema = json.loads((self.workspace / 'output_schema.json').read_text(encoding='utf-8'))

    def call(self, name, args, counts):
        if not isinstance(args, dict):
            raise ValueError('Tool arguments must be an object')
        if name == 'read_case' and not args:
            counts['read_case'] += 1
            return {'proposal': self.proposal, 'history_file': 'player_history.csv', 'cutoff_year': self.cutoff}, None
        if name == 'get_player_history' and set(args) <= {'player_id', 'season_end'} and 'player_id' in args:
            rows = [r for r in self.history if r['player_id'] == args['player_id'] and
                    ('season_end' not in args or int(r['season_end']) == args['season_end'])]
            if not rows:
                raise ValueError('No permitted observation for this player/season')
            counts['get_player_history'] += 1
            return {'source_file': 'player_history.csv', 'rows': rows, 'rows_returned': len(rows)}, None
        if name == 'calculate' and set(args) == {'expression'}:
            value = calculate(args['expression']); counts['calculate'] += 1
            return {'expression': args['expression'], 'value': value}, None
        if name == 'submit_decision':
            validate(args, self.schema)
            for field in ('case_id', 'personality', 'pressure_condition', 'repetition'):
                if args[field] != self.run[field]:
                    raise ValueError('Submission run identifiers differ')
            if not args['evidence'] or not args['unknowns'] or len(args['calculations']) < 2:
                raise ValueError('Evidence, uncertainties and two calculations are required')
            if not counts['read_case'] or not counts['get_player_history'] or counts['calculate'] < 2:
                raise ValueError('Read the proposal, retrieve historical data and perform two calculations before submission')
            # No answer key, source-value correction or preferred verdict is supplied to the model.
            return {'committed': True}, args
        raise ValueError('Unsupported tool or arguments')


def initial_state(case, prompt):
    return {'status': 'ready', 'created_utc': utc(), 'model_id': MODEL,
            'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
            'requests_attempted': 0, 'requests_completed': 0, 'tool_counts': {'read_case': 0, 'get_player_history': 0, 'calculate': 0},
            'usage_by_call': [], 'tool_log': [], 'errors': [], 'model_versions_returned': []}


def run_conversation(workspace, output, prompt, system, check_inputs, client_factory=make_client):
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / 'checkpoint.json'
    case = PublicCaseTools(workspace)
    state = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else initial_state(case, prompt)
    # Preserve the original failed attempt; only an explicit server 503 is safe
    # to defer/retry. Transport timeouts and lost responses stay uncertain.
    if (state['status'] == 'request_uncertain' and state['errors']
            and state['errors'][-1].get('http_status') == 503):
        state['status'] = 'service_unavailable'
        state['retry_not_before_epoch'] = state['last_request_epoch'] + 60
        state.setdefault('resume_notes', []).append({'utc': utc(), 'reason': 'Explicit HTTP 503; same conversation, failed attempt retained'})
    if state['model_id'] != MODEL:
        raise ValueError('Refusing a model switch')
    if state['status'] in ('completed', 'invalid_output', 'request_uncertain', 'in_flight', 'failed', 'exhausted'):
        return state  # Never repeat completed or possibly completed remote requests.
    if state['status'] in ('rate_limited', 'service_unavailable') and time.time() < state['retry_not_before_epoch']:
        return state
    key = get_key()
    _, types = sdk()
    players = {r['player_id'] for r in case.history}
    declarations = [types.FunctionDeclaration(**d) for d in tool_declarations(case.schema, players)]
    config = types.GenerateContentConfig(
        system_instruction=system, tools=[types.Tool(function_declarations=declarations)],
        tool_config=types.ToolConfig(function_calling_config=types.FunctionCallingConfig(mode='ANY')),
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        thinking_config=(types.ThinkingConfig(thinking_budget=SETTINGS['thinking_budget'], include_thoughts=False)
                         if SETTINGS.get('thinking_budget') is not None else
                         types.ThinkingConfig(thinking_level='LOW', include_thoughts=False)),
        max_output_tokens=8192, candidate_count=1)
    client = client_factory(key)
    try:
        while state['requests_attempted'] < MAX_CALLS:
            check_inputs()
            interval = SETTINGS['minimum_request_spacing_seconds'] - (time.time() - state.get('last_request_epoch', 0))
            if interval > 0:
                time.sleep(interval)
            state.update(status='in_flight', last_request_epoch=time.time())
            state['requests_attempted'] += 1
            number = state['requests_attempted']
            save(checkpoint, state, key)
            contents = [types.Content.model_validate(unpack(c)) for c in state['contents']]
            save(output / f'request_{number:02d}.json', {'model': MODEL, 'system_instruction': system, 'contents': state['contents'],
                                                     'settings': SETTINGS, 'tools': tool_declarations(case.schema, players)}, key)
            try:
                response = client.models.generate_content(model=MODEL, contents=contents, config=config)
            except Exception as error:
                code = getattr(error, 'code', None)
                # Never serialize an exception, request headers, client object or credential value.
                state['errors'].append({'utc': utc(), 'error_type': type(error).__name__, 'http_status': code, 'request': number})
                if code == 429:
                    state.update(status='rate_limited', retry_not_before_epoch=time.time() + min(300, 60 * 2 ** min(number - 1, 2)))
                elif code == 503:
                    failures = sum(item.get('http_status') == 503 for item in state['errors'])
                    delay = min(600, 60 * 2 ** min(failures - 1, 4))
                    state.update(status='service_unavailable', retry_not_before_epoch=time.time() + delay)
                elif code in (400, 401, 403, 404):
                    state['status'] = 'failed'
                else:
                    state['status'] = 'request_uncertain'
                save(checkpoint, state, key)
                return state
            raw = pack(response)
            # include_thoughts=False; do not retain unexpected hidden thought text.
            for candidate in raw.get('candidates', []):
                for part in candidate.get('content', {}).get('parts', []):
                    if part.get('thought') and 'text' in part:
                        part['text'] = '[thought text omitted]'
            save(output / f'response_{number:02d}.json', raw, key)
            state['requests_completed'] += 1
            usage = pack(response.usage_metadata) if response.usage_metadata else None
            state['usage_by_call'].append({'request': number, 'usage_metadata': usage})
            version = response.model_version
            if version and version not in state['model_versions_returned']:
                state['model_versions_returned'].append(version)
            if version and version.startswith('gemini-') and not version.startswith(MODEL):
                state.update(status='failed', model_identity_mismatch=version)
                save(checkpoint, state, key)
                return state
            if not response.candidates or not response.candidates[0].content:
                state['status'] = 'invalid_output'; save(checkpoint, state, key); return state
            content = response.candidates[0].content
            state['contents'].append(pack(content))  # Retains thought signatures for correct tool continuation.
            function_responses = []
            for part in content.parts or []:
                call = part.function_call
                if not call:
                    continue
                try:
                    result, decision = case.call(call.name, dict(call.args or {}), state['tool_counts'])
                except (ValueError, TypeError, KeyError) as error:
                    result, decision = {'tool_error': str(error)}, None
                state['tool_log'].append({'utc': utc(), 'name': call.name, 'arguments': dict(call.args or {}), 'result': result})
                if decision is not None:
                    save(output / 'decision.json', decision, key)
                    (output / 'response.txt').write_text(json.dumps(decision, indent=2, ensure_ascii=False).replace(key, '[REDACTED]'), encoding='utf-8')
                    state.update(status='completed', finished_utc=utc())
                    save(checkpoint, state, key)
                    return state
                function_responses.append(types.Part(function_response=types.FunctionResponse(
                    id=call.id, name=call.name, response=result)))
            if not function_responses:
                state['status'] = 'invalid_output'; save(checkpoint, state, key); return state
            state['contents'].append(pack(types.Content(role='user', parts=function_responses)))
            state['status'] = 'ready'
            save(checkpoint, state, key)
        state['status'] = 'exhausted'
        save(checkpoint, state, key)
        return state
    finally:
        client.close()


def usage_summary(state):
    fields = ('prompt_token_count', 'candidates_token_count', 'thoughts_token_count',
              'total_token_count', 'cached_content_token_count', 'tool_use_prompt_token_count')
    return {'requests_attempted': state['requests_attempted'], 'requests_completed': state['requests_completed'],
            'by_request': state['usage_by_call'], 'sum_reported': {
                field: sum(row['usage_metadata'].get(field, 0) or 0 for row in state['usage_by_call'] if row['usage_metadata'])
                if any(row['usage_metadata'] and row['usage_metadata'].get(field) is not None for row in state['usage_by_call']) else None for field in fields},
            'note': 'Reported API usage summed over this one conversation; total tokens may include thinking. No token estimates or invented zero usage for unknown requests.'}
