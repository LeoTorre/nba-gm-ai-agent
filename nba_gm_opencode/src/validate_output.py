"""Standard-library validator for the keywords used by output_schema.json.

Rejects unsupported schema keywords so expanding the schema cannot silently weaken checks.
"""
import math


def validate(value, schema, path='$'):
    supported = {'type', 'enum', 'required', 'properties', 'additionalProperties',
                 'items', 'minimum', 'maximum'}
    if set(schema) - supported:
        raise ValueError('Unsupported schema keywords')
    types = schema.get('type', [])
    if isinstance(types, str):
        types = [types]
    matches = {'object': isinstance(value, dict), 'array': isinstance(value, list),
               'string': isinstance(value, str), 'integer': type(value) is int,
               'number': type(value) in (int, float) and math.isfinite(value)}
    if any(t not in matches for t in types):
        raise ValueError('Unsupported schema type')
    if types and not any(matches[t] for t in types):
        raise ValueError(f'{path}: expected {types}')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError(f'{path}: outside enum')
    if type(value) in (int, float):
        if not math.isfinite(value) or value < schema.get('minimum', -math.inf) or value > schema.get('maximum', math.inf):
            raise ValueError(f'{path}: outside finite numeric bounds')
    if isinstance(value, dict):
        if set(schema.get('required', [])) - set(value):
            raise ValueError(f'{path}: missing required fields')
        properties = schema.get('properties', {})
        if schema.get('additionalProperties') is False and set(value) - set(properties):
            raise ValueError(f'{path}: additional fields')
        for key, item in value.items():
            if key in properties:
                validate(item, properties[key], path + '.' + key)
    if isinstance(value, list) and 'items' in schema:
        for i, item in enumerate(value):
            validate(item, schema['items'], f'{path}[{i}]')
