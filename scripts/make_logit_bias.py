#!/usr/bin/env -S uv run --no-project --with gguf python
"""GGUFの語彙から、句読点のロジット減算に使う logit_bias を作る。

トークンIDはモデルごとに違うので、モデルを変えたら作り直す。

  ./scripts/make_logit_bias.py models/.../model.gguf > bias.json
  ./scripts/make_logit_bias.py model.gguf --period -2.5 --dots -3.5 --prosody 0 --list

値を0にした種類は出力しない。分割GGUFは1つ目のファイルを渡す。
"""

import argparse
import json
import re
import sys

from gguf import GGUFReader

MAX_ENTRIES = 512  # gufo側の上限
# 三点リーダーと、塞いだときの逃げ先になる半角・中黒の連続。
# 半角は記号だけのトークンに限る(「...」を含むコード片などは対象外)。
DOTS = re.compile(r"…|⋯|・・|。。|．．|^\s*\.{2,}\s*$")
PROSODY = {"〜", "～", "！", "っ"}


def byte_decoder():
    """GPT-2系BPEの「見える文字」から元のバイトへの対応。"""
    keep = [*range(0x21, 0x7F), *range(0xA1, 0xAD), *range(0xAE, 0x100)]
    table = {chr(b): b for b in keep}
    rest = (b for b in range(256) if b not in set(keep))
    table.update({chr(256 + i): b for i, b in enumerate(rest)})
    return table


def load_vocab(path):
    """(トークンID, 文字列)。制御トークンと、文字の途中で切れたものは除く。"""
    fields = GGUFReader(path).fields
    if "tokenizer.ggml.tokens" not in fields:
        sys.exit(f"{path}: 語彙がありません(分割GGUFは1つ目を指定)")
    tokens = fields["tokenizer.ggml.tokens"].contents()
    kinds = fields["tokenizer.ggml.token_type"].contents()
    bpe = fields["tokenizer.ggml.model"].contents() == "gpt2"
    table = byte_decoder()
    for token, (piece, kind) in enumerate(zip(tokens, kinds)):
        if kind != 1:  # NORMAL以外
            continue
        if bpe:
            try:
                piece = bytes(table[c] for c in piece).decode()
            except (KeyError, UnicodeDecodeError):
                continue
        else:
            piece = piece.replace("▁", " ")
        yield token, piece


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("gguf")
    parser.add_argument("--period", type=float, default=-2.5, help="「。」を含むトークン (既定: -2.5)")
    parser.add_argument("--dots", type=float, default=-3.5, help="三点リーダーと「..」の仲間 (既定: -3.5)")
    parser.add_argument("--prosody", type=float, default=0.0, help="「〜」「！」「っ」 (既定: 0、論文のD3は0.8)")
    parser.add_argument("--list", action="store_true", help="JSONの代わりに対象トークンの一覧を出す")
    args = parser.parse_args()

    picked = {}
    for token, text in load_vocab(args.gguf):
        if DOTS.search(text):
            bias = args.dots
        elif "。" in text:
            bias = args.period
        elif text in PROSODY:
            bias = args.prosody
        else:
            continue
        if bias:
            picked[token] = (text, bias)

    if len(picked) > MAX_ENTRIES:
        sys.exit(f"対象が{len(picked)}個あり、gufoの上限{MAX_ENTRIES}個を超えています")
    if args.list:
        for token, (text, bias) in picked.items():
            print(f"{token}\t{bias:+g}\t{text!r}")
    else:
        print(json.dumps({str(token): bias for token, (_, bias) in picked.items()}))
    print(f"{len(picked)}トークン", file=sys.stderr)


if __name__ == "__main__":
    main()
