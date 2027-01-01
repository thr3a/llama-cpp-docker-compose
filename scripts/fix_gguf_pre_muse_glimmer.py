"""GGUF の tokenizer.ggml.pre を inkling2 に書き換えたコピーを作る。

概要:
    gufo の muse_glimmer 拡張は、tokenizer.ggml.pre が "inkling2" の GGUF しか読み込まない。
    "llama4" になっている Muse-Glimmer の GGUF は、起動時に次のエラーになる。
        gguf tokenizer: unsupported tokenizer model or pre-tokenizer
    このスクリプトは、その metadata だけを直した別ファイルを出力する。
    tensor のデータはそのままコピーし、入力ファイルは変更しない。

注意:
    - 語彙と merges が Muse-Glimmer 本来のものと同じ GGUF にだけ使うこと。
      別の tokenizer を持つモデルに使うと、読み込めても正しく動かない。
    - モデルと同じ大きさの空き容量が必要。出力先が既にある場合はエラーになる。

使い方:
    python3 scripts/fix_gguf_pre_muse_glimmer.py 入力.gguf 出力.gguf
"""
import shutil, struct, sys
src, dst = sys.argv[1], sys.argv[2]
S = {0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}
with open(src, 'rb') as f:
    r = lambda c: struct.unpack('<'+c, f.read(struct.calcsize('<'+c)))[0]
    s = lambda: f.read(r('Q'))
    def skip(t):
        if t == 8: s()
        elif t == 9:
            et, n = r('I'), r('Q')
            for _ in range(n): skip(et)
        else: f.read(S[t])
    assert f.read(4) == b'GGUF'
    r('I'); nt, nkv = r('Q'), r('Q')
    align, span = 32, None
    for _ in range(nkv):
        k = s(); t = r('I'); start = f.tell()
        if k == b'general.alignment':
            align = r('I'); continue
        skip(t)
        if k == b'tokenizer.ggml.pre': span = (start, f.tell())
    for _ in range(nt):
        s(); nd = r('I'); f.read(8*nd + 12)
    end = f.tell()
    data = (end + align - 1) // align * align
    f.seek(0); head = f.read(end)
    new = b'inkling2'
    head = head[:span[0]] + struct.pack('<Q', len(new)) + new + head[span[1]:]
    with open(dst, 'xb') as o:
        o.write(head + b'\0' * (-len(head) % align))
        f.seek(data); shutil.copyfileobj(f, o, 16 * 1024 * 1024)
