import os, pathlib, shutil, struct, sys

TARGETS = ('.attn_output_b.weight', '.ffn_down_shexp.weight')
SIZES = {0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}


def rewrite_header(f):
    """(新しいヘッダー, 元のデータ開始位置, alignment, 直したテンソル数) を返す。"""
    r = lambda c: struct.unpack('<'+c, f.read(struct.calcsize('<'+c)))[0]
    s = lambda: f.read(r('Q'))
    def skip(t):
        if t == 8: s()
        elif t == 9:
            et, n = r('I'), r('Q')
            for _ in range(n): skip(et)
        else: f.read(SIZES[t])
    assert f.read(4) == b'GGUF'
    r('I'); nt, nkv = r('Q'), r('Q')
    align = 32
    for _ in range(nkv):
        k = s(); t = r('I')
        if k == b'general.alignment':
            align = r('I')
        else:
            skip(t)
    start = f.tell()
    infos, fixed = [], 0
    for _ in range(nt):
        name = s(); nd = r('I')
        dims = [r('Q') for _ in range(nd)]
        tail = f.read(12)  # type (u32) と offset (u64)
        if name.decode().endswith(TARGETS) and nd == 4 and dims[2:] == [1, 1]:
            dims, fixed = dims[:2], fixed + 1
        infos.append(struct.pack('<Q', len(name)) + name
                     + struct.pack(f'<I{len(dims)}Q', len(dims), *dims) + tail)
    end = f.tell()
    data = (end + align - 1) // align * align
    f.seek(0)
    return f.read(start) + b''.join(infos), data, align, fixed


def main():
    src_dir, dst_dir = map(pathlib.Path, sys.argv[1:3])
    shards = sorted(src_dir.glob('DeepSeek-V4.1-Flash-*-of-*.gguf'))
    if not shards:
        sys.exit(f'シャードが見つかりません: {src_dir}')
    dst_dir.mkdir(exist_ok=True)
    for src in shards:
        dst = dst_dir / src.name
        if dst.exists():
            sys.exit(f'出力先が既にあります: {dst}')
        with open(src, 'rb') as f:
            head, data, align, fixed = rewrite_header(f)
            if fixed == 0:
                os.link(src, dst)
                print(f'{src.name}: 変更なし（ハードリンク）')
                continue
            # 途中で止まっても不完全なファイルが残らないよう、最後に改名する
            tmp = dst.with_name(dst.name + '.tmp')
            with open(tmp, 'xb') as o:
                o.write(head + b'\0' * (-len(head) % align))
                f.seek(data)
                shutil.copyfileobj(f, o, 16 * 1024 * 1024)
            tmp.rename(dst)
            print(f'{src.name}: {fixed} テンソルを修正')


if __name__ == '__main__':
    main()
