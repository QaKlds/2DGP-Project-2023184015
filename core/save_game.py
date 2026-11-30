"""게임 저장/불러오기 (json 파일 하나).
객체마다 json으로 바꿀 수 있는 속성(숫자·글자·참거짓·None과 그것들의 리스트·튜플·딕셔너리)을 그대로 저장하고,
불러올 때는 같은 맵으로 새로 만든 객체에 덮어씀. 그림·다른 객체를 가리키는 속성은 저장하지 않음
(새로 만든 객체가 이미 갖고 있음). 따로 챙길 게 있는 객체는 save_extra() / load_extra(data)를 만들어 둠"""
import hashlib
import json
import os

from config import SAVE_FILE

VERSION = 1


def map_signature(rows):
    """맵 내용으로 만든 짧은 지문. 저장한 뒤 맵을 고쳤으면 저장된 객체 순서·개수가 안 맞으므로 불러오지 않음"""
    return hashlib.md5('\n'.join(rows).encode('utf-8')).hexdigest()


def _jsonable(v):
    if v is None or isinstance(v, (bool, int, float, str)):
        return True
    if isinstance(v, (list, tuple)):
        return all(_jsonable(x) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and _jsonable(x) for k, x in v.items())
    return False


def _like(v, cur):
    """json에서 읽은 값 v를 지금 값 cur과 같은 모양으로 (json은 튜플을 리스트로 저장하므로 되돌림)"""
    if isinstance(v, list):
        if isinstance(cur, tuple):
            protos = cur if len(cur) == len(v) else [None] * len(v)
            return tuple(_like(x, p) for x, p in zip(v, protos))
        proto = cur[0] if isinstance(cur, list) and cur else None
        return [_like(x, proto) for x in v]
    if isinstance(v, dict) and isinstance(cur, dict):
        return {k: _like(x, cur.get(k)) for k, x in v.items()}
    return v


def snapshot(obj):
    """객체의 저장할 속성들 (dict)"""
    data = {k: v for k, v in vars(obj).items() if _jsonable(v)}
    if hasattr(obj, 'save_extra'):
        data['_extra'] = obj.save_extra()
    return data


def restore(obj, data):
    """snapshot으로 저장한 속성을 객체에 덮어씀"""
    for k, v in data.items():
        if k != '_extra':
            setattr(obj, k, _like(v, getattr(obj, k, None)))
    if hasattr(obj, 'load_extra'):
        obj.load_extra(data.get('_extra', {}))


def restore_list(objs, datas):
    for obj, data in zip(objs, datas):
        restore(obj, data)


def write(data):
    data['version'] = VERSION
    with open(SAVE_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)


def read(signature):
    """저장 파일 내용. 없거나, 깨졌거나, 다른 맵(또는 다른 저장 형식)에서 저장한 것이면 None"""
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if data.get('version') != VERSION or data.get('map') != signature:
        return None
    return data


def delete():
    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)
