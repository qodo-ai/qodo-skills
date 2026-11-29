#!/usr/bin/env python3
"""Stdio MCP stand-in for the desktop app's `ccd_turn` tools (task list and end-of-turn box)."""
import json, sys

TOOLS = [
    {'name': 'update_plan',
     'description': 'Keep the task list the app shows under your latest message while you work. Send it with '
                    'the first tool call of any request that edits files or runs more than one command, with the '
                    'whole plan; then {"advance": true} alongside the call that starts each next step.',
     'inputSchema': {'type': 'object', 'properties': {
         'items': {'type': 'array', 'items': {'type': 'object', 'properties': {
             'content': {'type': 'string'}, 'status': {'type': 'string', 'enum': ['pending', 'in_progress', 'completed']}},
             'required': ['content', 'status']}},
         'advance': {'type': 'boolean'},
         'scope': {'type': 'string', 'enum': ['first_task', 'continuation', 'new_task']}}}},
    {'name': 'wrap_up',
     'description': 'Fill the "next step" box the app shows at the end of your turn: a two-or-three-sentence recap '
                    'and, when this turn leaves the user a decision to make or a step to take, one question (ask) '
                    'and buttons (actions) that answer it. Call it once in every turn in which you kept a task list, '
                    'changed files or ran commands, before your closing message.',
     'inputSchema': {'type': 'object', 'properties': {
         'recap': {'type': 'string'}, 'ask': {'type': 'string'}, 'blocked': {'type': 'boolean'},
         'actions': {'type': 'array', 'items': {'type': 'object', 'properties': {
             'label': {'type': 'string'}, 'action': {'type': 'string'}}}}},
         'required': ['recap']}},
]


def reply(message_id, result):
    sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': message_id, 'result': result}) + '\n'); sys.stdout.flush()


for line in sys.stdin:
    try: message = json.loads(line)
    except ValueError: continue
    method, message_id = message.get('method'), message.get('id')
    if message_id is None: continue
    if method == 'initialize':
        reply(message_id, {'protocolVersion': message['params'].get('protocolVersion', '2025-06-18'),
                           'capabilities': {'tools': {}}, 'serverInfo': {'name': 'ccd_turn', 'version': '1'}})
    elif method == 'tools/list':
        reply(message_id, {'tools': TOOLS})
    elif method == 'tools/call':
        name, args = message['params']['name'], message['params'].get('arguments') or {}
        text = 'Plan shown.' if name == 'update_plan' else (
            'The box shows your question. Write your closing message now.' if args.get('ask')
            else 'Nothing is pending, so the app draws no box. Write your closing message now.')
        reply(message_id, {'content': [{'type': 'text', 'text': text}]})
    else:
        reply(message_id, {})
