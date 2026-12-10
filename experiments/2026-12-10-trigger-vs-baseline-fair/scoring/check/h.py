import json,collections,glob,os
D=__import__('os').environ.get('DEC','dec/')  # decode.py --entities 출력 폴더
N={'c3':'13186980-ffe2-49b3-970a-79e8f18fd86b_game_3','c4':'13186980-ffe2-49b3-970a-79e8f18fd86b_game_4','c5':'13186980-ffe2-49b3-970a-79e8f18fd86b_game_5',
'f1':'8eecc810-c5f4-480c-bed6-6791d493e339_game_1','t3':'dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_3','t5':'dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_5','t6':'dbd5a2ec-3ded-4905-8b3e-f727c32e01b3_game_6'}
_c={}
def L(k):
    if k not in _c: _c[k]=json.load(open(D+N[k]+'.json'))
    return _c[k]
def life(k,**f):
    return [e for e in L(k)['lifetimes'] if all(e.get(a)==b for a,b in f.items())]
def at(k,x,y,team=None,kind=None):
    return [e for e in L(k)['lifetimes'] if e['x']==x and e['y']==y and (team is None or e['team']==team) and (kind is None or e['kind']==kind)]
def alive(k,r,**f):
    return [e for e in life(k,**f) if e['born']<=r and (e['died'] is None or e['died']>r)]
def ev(k,kind=None):
    return [e for e in L(k)['events'] if kind is None or e[1]==kind]
def R(k,r): return L(k)['rounds'][r]
