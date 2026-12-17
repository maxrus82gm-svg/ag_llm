"""Ordinary chat planning. No I/O, model calls, history mutation or budget settlement.

A transport guard is measured on its serialized wire. Window planning uses only
the ordered messages and output reservation. Ledger reservations are independent.
"""
from __future__ import annotations

from dataclasses import replace
import json
import re

DEFAULTS = {"compression_threshold_tokens": 250000, "answer_tokens": 10000}
OPTIONAL = {"context_tokens": None, "history_messages": None, "context_policy": "all",
            "show_statistics": True, "thinking": "auto", "reasoning_effort": "auto"}
MAX_SAFE = (1 << 53) - 1  # integer round-trip in the browser

def valid_settings(value):
    if (type(value) is not dict or not DEFAULTS.keys() <= value.keys()
            or value.keys() - DEFAULTS.keys() - OPTIONAL.keys()):
        return False
    for name in (*DEFAULTS, "context_tokens", "history_messages"):
        n = value.get(name)
        if name in OPTIONAL and n is None:
            continue
        if type(n) is not int or not (0 if name == 'history_messages' else 1) <= n <= MAX_SAFE:
            return False
    return (value.get("context_policy","all") in ("all","recent")
            and type(value.get("show_statistics",True)) is bool
            and value.get("thinking","auto") in ("auto","on","off")
            and value.get("reasoning_effort","auto") in ("auto","minimal","low","medium","high","xhigh")
            and not (value.get("thinking") == "off" and value.get("reasoning_effort","auto") != "auto"))

def preferences(metadata):
    value = metadata.get("ordinary_chat_settings", DEFAULTS)
    if not valid_settings(value):
        from .ultra_chat import UltraChatError
        raise UltraChatError(503, "chat_settings_damaged", "Chat preferences could not be verified")
    return value


def history_limits():
    import context_storage as core
    budget = core.DEFAULT_READ_LIMITS
    # Charge a directory entry at least its identity/metadata footprint. The
    # aggregate reader still enforces the raw byte budget, including cache hits.
    return replace(budget, max_message_files=budget.max_history_bytes // 128,
                   max_message_bytes=core._MAX_WRITER_JSON_BYTES)


def raw_capacity():
    import context_storage as core
    # The complete RAW JSON, not only its content, must survive bounded reopen.
    return core._MAX_WRITER_JSON_BYTES - core.DEFAULT_READ_LIMITS.max_chat_metadata_bytes


def question_bytes():
    from run_store import _MAX_AUDIT_BYTES
    return min(raw_capacity(), _MAX_AUDIT_BYTES)


def transport_bytes():
    from run_store import _MAX_AUDIT_BYTES
    return _MAX_AUDIT_BYTES


def answer_bytes(tokens):
    from .chat_recovery_writer import BACKLOG_BYTES
    # Reserve in whole legacy writer pages. This is a RAM resource allocation,
    # never used as evidence of tokens or to charge the user.
    from .ordinary_chat_bridge import PROVIDER_RESPONSE_BYTES
    return min(BACKLOG_BYTES, max(PROVIDER_RESPONSE_BYTES, tokens * 32))


def standard_limits(limits, output, timeout, wire=None):
    storage = history_limits()
    return replace(limits, max_messages=storage.max_message_files + 2,
                   max_message_bytes=storage.max_message_bytes,
                   max_request_bytes=transport_bytes() if wire is None else wire,
                   max_response_bytes=answer_bytes(output), max_output_tokens=output,
                   timeout_seconds=timeout)


def estimate(text):
    """Uncalibrated Unicode heuristic. Never confused with reported usage."""
    # Do not tokenize serialized JSON. Count runs in bulk even for large code.
    ascii_count = sum(m.end()-m.start() for m in re.finditer(r'[\x00-\x7f]+',text))
    cyr = sum(m.end()-m.start() for m in re.finditer(r'[\u0400-\u052f]+',text))
    return (ascii_count+3)//4 + (cyr+1)//2 + len(text)-ascii_count-cyr


def positive(n):
    return n if type(n) is int and n > 0 else None


def token_total(messages, counter=None):
    count = counter or estimate
    return 3 + sum(4 + count(msg['content']) for msg in messages)


def select(context, question, settings, *, window=None, output=None, transport=None, counter=None):
    """Select a chronological suffix of *verified* pairs on explicit consent.

    Strict mode never discards a pair to get past a window. An optional count
    applies only to previous messages, and 0 deliberately selects no history.
    """
    if not valid_settings(settings):
        raise ValueError('invalid chat settings')
    count = counter or estimate
    system = int(bool(context) and context[0]['role']=='system')
    n = len(context)-system
    if n%2 or any(m['role'] != ('user','assistant')[i%2] for i,m in enumerate(context[system:])):
        raise ValueError('Incomplete context pair')
    requested = settings.get('context_tokens')
    window = positive(window)
    effective = min(requested,window) if requested and window else requested or window
    reserve = settings['answer_tokens'] if output is None else output
    system_tokens = count(context[0]['content']) if system else 0
    q = count(question)
    base = system_tokens + q + 3 + 4*(1+system)
    stop = n
    by_count = settings.get('history_messages')
    if by_count is not None:
        stop = min(n,by_count//2*2)
    recent = settings.get('context_policy') == 'recent'
    items = context[len(context)-stop:]
    prior = included = 0
    for i in range(len(items)-2,-1,-2):
        cost = sum(count(m['content']) for m in items[i:i+2])
        if recent and effective and base+reserve+prior+cost+4*(included+2)>effective:
            break
        prior += cost
        included += 2
    selected = list(context[:system])+list(items[len(items)-included:])
    overhead = 3+4*(system+included+1)
    total = prior+q+system_tokens+overhead
    info = dict(selected_window=requested, model_window=window, window=effective,
                history_messages=by_count, available=n, included=included,
                excluded_by_count=n-stop, excluded_by_window=stop-included,
                system=system_tokens, question=q, history=prior, overhead=overhead,
                tools=0, input=total, reserve=reserve, remaining=None if not effective else effective-total-reserve,
                estimate=counter is None, transport_bytes=transport, question_chars=len(question))
    if effective and total+reserve>effective:
        info.update(issue='limit_window',reason=f'{total+reserve}/{effective}')
    return selected,info


def ensure(info):
    if info.get('issue'):
        from .ultra_chat import UltraChatError
        raise UltraChatError(400,info['issue'],'Выбранный контекст и резерв превышают окно',
                             reason=info['reason'])


def check_raw(text):
    from .ultra_chat import UltraChatError
    size = len(json.dumps(text,ensure_ascii=False).encode('utf-8'))
    if size > raw_capacity():
        raise UltraChatError(413,'limit_raw','Размер записи превышает допустимый размер хранилища',
                             reason=f'{size}/{raw_capacity()}')


def local_options(settings, target):
    limits, caps = target['limits'], target['capabilities']
    options = {}
    if caps.get('max_output_tokens')=='supported':
        options['max_output_tokens'] = min(settings['answer_tokens'],limits.get('max_output_tokens') or MAX_SAFE)
    for k in ('thinking','reasoning_effort'):
        if settings.get(k,'auto')!='auto' and caps.get(k)=='supported':
            options[k]=settings[k]
    return options or None
