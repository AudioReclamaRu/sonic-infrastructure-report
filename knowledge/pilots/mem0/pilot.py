"""Isolated synthetic retrieval pilot; never a canonical memory store."""
import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import socket
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

VERSION = '2.2.1'
UPSTREAM = '94c3fe9f238f3dbf29c9ce98643bd71eb13077cd'
NAMESPACE = 'synthetic-intelligence-pilot'
TARGETS = [
    ('SYN-001', 'Учебный проект Северный Терминал: кастинг женских голосов по тембру, согласованные составные объявления на 11 языках. Запись, не монтаж системы.'),
    ('SYN-002', 'Учебный проект Лесная Марка: русский текст переведён на английский, два телефонных приветствия, разные дикторы, музыкальный фон. Не интеграция АТС.'),
    ('SYN-003', 'Учебный проект Янтарный Квартал: сценарий написал внешний партнёр; студия выполнила кастинг, запись и звуковое оформление. Награда не доказывает продажи.'),
    ('SYN-004', 'Учебный проект Сцена Луна: треки интерактивного шоу, музыкальные отбивки, спецэффекты и паузы по хронометражу. Не организация мероприятия.'),
]
FAMILIES = [
    'Терминал: комплект объявлений, монтаж оборудования и проверка маршрутов, без голосового кастинга.',
    'Терминал: объявления на двух языках, единый формат, без подбора тембра.',
    'Марка: запись готового иностранного текста, без перевода и музыкального фона.',
    'Марка: настройка маршрутов АТС, без производства телефонных приветствий.',
    'Квартал: собственный сценарий рекламной кампании, без записи голосов.',
    'Квартал: измерение продаж после размещения, без конкурса и звукопроизводства.',
    'Сцена: организация мероприятия, прокат оборудования, без создания треков.',
    'Сцена: монтаж музыки для видео, без живого действия и пауз по сигналам.',
]
CORPUS = dict(TARGETS + [(f'NOISE-{i+1:02d}-{j+1:02d}', f'Учебный заказ {j+1}. {topic}') for i, topic in enumerate(FAMILIES) for j in range(8)])
QUERIES = [
    ('Подобрать женские голоса со сходным звучанием для сборных пассажирских сообщений на одиннадцати языках', 'SYN-001'),
    ('Which fictional airport job used matched timbres rather than installing PA equipment?', 'SYN-001'),
    ('Две языковые версии приветствия, перевод и музыка для Лесной Марки', 'SYN-002'),
    ('Russian source adapted into English for a bilingual telephone greeting with two speakers', 'SYN-002'),
    ('Янтарный Квартал: кто написал сценарий и кто отвечал за звук?', 'SYN-003'),
    ('External script writer, studio voice casting and award not proof of revenue', 'SYN-003'),
    ('Сцена Луна: звуковые отбивки и интервалы для интерактивного шоу', 'SYN-004'),
    ('Timed audio cues and pauses for a live interactive performance, not event management', 'SYN-004'),
]


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def verified_id(row):
    meta = row.get('metadata') or {}
    key = meta.get('canonical_id')
    if key not in CORPUS or row.get('user_id') != NAMESPACE:
        return None
    if meta.get('sha256') != digest(CORPUS[key]) or row.get('memory') != CORPUS[key]:
        return None
    return key


def evaluate(retrieve):
    rows = []
    for query, expected in QUERIES:
        found = retrieve(query)
        rows.append({'query': query, 'expected': expected, 'top5': found, 'hit': expected in found})
    return {'hits_at_5': sum(x['hit'] for x in rows), 'queries': len(rows), 'rows': rows}


def baseline():
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE VIRTUAL TABLE docs USING fts5(id UNINDEXED, body, tokenize="unicode61")')
        db.executemany('INSERT INTO docs VALUES (?,?)', CORPUS.items())
        def search(query):
            tokens = re.findall(r'[^\W_]+', query.lower(), re.UNICODE)
            expr = ' OR '.join('"' + x + '"' for x in dict.fromkeys(tokens))
            return [x[0] for x in db.execute('SELECT id FROM docs WHERE docs MATCH ? ORDER BY bm25(docs), id LIMIT 5', (expr,))]
        exact = sum(db.execute('SELECT body FROM docs WHERE id=?', (k,)).fetchone() == (v,) for k,v in CORPUS.items())
        return {'exact_id_readback': exact, **evaluate(search)}


def controls():
    key, body = TARGETS[0]
    valid = {'memory': body, 'user_id': NAMESPACE, 'metadata': {'canonical_id': key, 'sha256': digest(body)}}
    candidates = [(valid, key), ({**valid, 'user_id': 'other-project'}, None), ({**valid, 'memory': body+' changed'}, None), ({**valid, 'metadata': {**valid['metadata'], 'sha256': '0'*64}}, None), ({**valid, 'metadata': {**valid['metadata'], 'canonical_id': 'SYN-002'}}, None), ({**valid, 'metadata': {}}, None)]
    return sum(verified_id(r) == expected for r, expected in candidates), len(candidates)


def live(llm, embedder):
    # Must be launched in an isolated test environment with an already-running,
    # authorized local Ollama. Never installs packages or downloads models.
    try:
        actual = importlib.metadata.version('mem0ai')
    except importlib.metadata.PackageNotFoundError:
        return {'status': 'BLOCKED_DEPENDENCY_MISSING', 'mem0_executed': False}
    if actual != VERSION:
        return {'status': 'HOLD_VERSION_MISMATCH', 'installed': actual, 'mem0_executed': False}
    if not llm or not embedder or any(':' not in m or 'cloud' in m.lower() for m in (llm, embedder)):
        return {'status': 'HOLD_LOCAL_MODELS_NOT_EXPLICIT', 'mem0_executed': False}
    if any(n in __import__('sys').modules for n in ('mem0', 'ollama')):
        raise RuntimeError('Fresh process required')
    for key in list(os.environ):
        if key.lower() in ('http_proxy','https_proxy','all_proxy','ollama_host','ollama_api_key','openai_api_key','mem0_api_key'):
            os.environ.pop(key)
    os.environ.update(MEM0_TELEMETRY='false', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', NO_PROXY='127.0.0.1')
    original_connect = socket.socket.connect
    def loopback_only(sock, address):
        if not isinstance(address, tuple) or address[:2] != ('127.0.0.1', 11434):
            raise RuntimeError('Network destination blocked by pilot')
        return original_connect(sock, address)
    with tempfile.TemporaryDirectory(prefix='mem0-pilot-') as tmp, patch.object(socket.socket, 'connect', loopback_only):
        os.environ['MEM0_DIR'] = str(Path(tmp)/'mem0')
        from ollama import Client
        client = Client(host='http://127.0.0.1:11434', timeout=20)
        models = client.list()['models']
        available = {m.get('model') or m.get('name'): m for m in models}
        if any(m not in available or not available[m].get('digest') or available[m].get('remote_model') for m in (llm, embedder)):
            return {'status': 'HOLD_LOCAL_MODEL_NOT_FOUND', 'mem0_executed': False}
        dims = len(client.embed(model=embedder, input='synthetic dimension probe')['embeddings'][0])
        if dims <= 0:
            raise RuntimeError('Invalid embedding dimensions')
        with patch.object(Client, 'pull', side_effect=RuntimeError('Model downloads prohibited')):
            from mem0 import Memory
            from mem0.memory.telemetry import MEM0_TELEMETRY
            if MEM0_TELEMETRY:
                raise RuntimeError('Telemetry not disabled')
            config = {'llm': {'provider': 'ollama', 'config': {'model': llm, 'ollama_base_url': 'http://127.0.0.1:11434', 'temperature': 0}}, 'embedder': {'provider': 'ollama', 'config': {'model': embedder, 'ollama_base_url': 'http://127.0.0.1:11434', 'embedding_dims': dims}}, 'vector_store': {'provider': 'qdrant', 'config': {'path': str(Path(tmp)/'qdrant'), 'collection_name': 'synthetic_pilot', 'embedding_model_dims': dims}}, 'history_db_path': str(Path(tmp)/'history.db')}
            memory = Memory.from_config(config)
            try:
                def readback():
                    rows = memory.get_all(filters={'user_id': NAMESPACE}, top_k=100)['results']
                    keys = [verified_id(r) for r in rows]
                    if None in keys or len(keys) != len(set(keys)):
                        raise RuntimeError('Duplicate or mismatched canonical identity')
                    return set(keys)
                def fill():
                    known = readback()
                    writes = 0
                    for key, body in CORPUS.items():
                        if key not in known:
                            memory.add(body, user_id=NAMESPACE, infer=False, metadata={'canonical_id': key, 'sha256': digest(body)})
                            writes += 1
                    if readback() != set(CORPUS):
                        raise RuntimeError('Missing readback')
                    return writes
                first = fill()
                second = fill()
                memory.add(TARGETS[0][1], user_id='other-project', infer=False, metadata={'canonical_id': TARGETS[0][0], 'sha256': digest(TARGETS[0][1])})
                def retrieve(query):
                    rows = memory.search(query, filters={'user_id': NAMESPACE}, top_k=5, threshold=0.0, rerank=False)['results']
                    keys = [verified_id(r) for r in rows]
                    if None in keys or len(keys) != len(set(keys)):
                        raise RuntimeError('Unverified search result or scope leak')
                    return keys
                result = evaluate(retrieve)
                if first != len(CORPUS) or second != 0 or readback() != set(CORPUS):
                    raise RuntimeError('Idempotence or isolation failed')
                return {'status': 'PILOT_MEASURED', 'mem0_executed': True, 'first_writes': first, 'repeat_writes': second, 'model_digests': {m: available[m]['digest'] for m in (llm, embedder)}, 'embedding_dims': dims, **result}
            finally:
                memory.close()
                memory.vector_store.client.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--llm')
    parser.add_argument('--embedder')
    args = parser.parse_args()
    passed, total = controls()
    result = {'upstream_commit': UPSTREAM, 'version': VERSION, 'synthetic_records': len(CORPUS), 'distractors': len(CORPUS)-len(TARGETS), 'identity_controls': [passed, total], 'baseline': baseline(), 'mem0': {'status': 'NOT_EXECUTED', 'mem0_executed': False}}
    if args.live:
        try:
            result['mem0'] = live(args.llm, args.embedder)
        except Exception as exc:
            result['mem0'] = {'status': 'HOLD_RUNTIME_ERROR', 'error_type': type(exc).__name__, 'mem0_executed': 'UNKNOWN'}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if passed == total and (not args.live or result['mem0']['status'] == 'PILOT_MEASURED') else 2


if __name__ == '__main__':
    raise SystemExit(main())
