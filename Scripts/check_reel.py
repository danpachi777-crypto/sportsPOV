#!/usr/bin/env python3
"""リール制作向けのローカル検査。Python 3.9+ と ffprobe を使用。"""
import argparse
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys

RATES = (Fraction(30), Fraction(30000, 1001), Fraction(60), Fraction(60000, 1001))


def probe(exe, path, *options):
    result = subprocess.run(
        [exe, "-v", "error", "-protocol_whitelist", "file", "-of", "json",
         *options, str(path)],
        stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode or result.stderr.strip():
        raise RuntimeError(result.stderr.strip()[:400] or "ffprobe で読み取れません。")
    return json.loads(result.stdout)


def check_timing(frames, stream):
    """実際の表示時刻を検査する。時刻目盛りの丸め誤差だけを許容。"""
    n = len(frames)
    if n < 2 or any("pts" not in f for f in frames):
        return False, "表示時刻が不足しています。"
    pts = [int(f["pts"]) for f in frames]
    tick = Fraction(stream.get("time_base", "0"))
    if tick <= 0:
        return False, "時刻の単位が未設定です。"
    gaps = [b - a for a, b in zip(pts, pts[1:])]
    if min(gaps) <= 0:
        return False, "表示時刻の重複または逆転があります。"
    # 同じ間隔をより正確に表現する候補を優先。
    mean = Fraction(n - 1, pts[-1] - pts[0]) / tick
    for rate in sorted(RATES, key=lambda r: abs(r - mean)):
        step = 1 / (tick * rate)
        lo, hi = math.floor(step), math.ceil(step)
        if lo < 1 or min(gaps) < lo or max(gaps) > hi:
            continue
        # フレーム間の誤差に加え、先頭からの累積ずれも検査。
        if all(abs((p - pts[0]) * step.denominator - i * step.numerator)
               < step.denominator for i, p in enumerate(pts)):
            return True, f"{float(rate):.3f} fps、全{n}フレームの表示時刻を確認"
    return False, (f"表示間隔 {float(min(gaps) * tick * 1000):.3f}～"
                   f"{float(max(gaps) * tick * 1000):.3f} ms。"
                   "29.97／30／59.94／60 fps の固定フレームレートを確認してください。")


def inspect(path, exe):
    meta = probe(exe, path, "-show_streams", "-show_format")
    fmt = meta.get("format", {})
    brand = fmt.get("tags", {}).get("major_brand", "").strip().lower()
    streams = meta.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    results = []

    def test(ok, label, value):
        results.append(ok)
        print(f"[{'OK' if ok else '要確認'}] {label}    {value}")

    print("縦動画の書き出し検査   " + path.name)
    is_mp4 = ("mp4" in fmt.get("format_name", "").split(",")
              and path.suffix.lower() == ".mp4"
              and brand.startswith(("iso", "mp4", "avc", "m4v", "msnv", "dash")))
    test(is_mp4, "MP4", f"{path.suffix} / major_brand {brand or '不明'}")
    if not video:
        test(False, "映像", "映像トラックがありません。")
    else:
        v = video
        dims = tuple(v.get(k) for k in ("width", "height", "coded_width", "coded_height"))
        test(dims == (1080, 1920, 1080, 1920), "1080 × 1920",
             f"{dims[0]} × {dims[1]}  符号化 {dims[2]} × {dims[3]}")
        angles = [float(v.get("tags", {}).get("rotate", 0))]
        angles += [float(d["rotation"]) for d in v.get("side_data_list", []) if "rotation" in d]
        angle = max(angles, key=lambda a: abs(math.remainder(a, 360)))
        test(angle % 360 == 0, "回転なし", f"{angle:g} 度")
        test(v.get("sample_aspect_ratio") == "1:1", "正方画素",
             v.get("sample_aspect_ratio", "未指定"))
        test(v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p",
             "H.264 / yuv420p", f"{v.get('codec_name')} / {v.get('pix_fmt')}")
        tags = [v.get(k, "未指定") for k in ("color_primaries", "color_transfer", "color_space")]
        test(tags == ["bt709"] * 3, "Rec.709 の原色・伝達特性・行列", " / ".join(tags))
        data = probe(exe, path, "-select_streams", str(v["index"]), "-show_entries", "frame=pts")
        ok, details = check_timing(data.get("frames", []), v)
        test(ok, "固定フレームレート", details)
    if not audio:
        test(False, "音声", "音声トラックがありません。")
    else:
        a = audio
        test(a.get("codec_name") == "aac" and str(a.get("sample_rate")) == "48000"
             and a.get("channels") == 2 and a.get("channel_layout") == "stereo",
             "AAC / 48 kHz / ステレオ",
             f"{a.get('codec_name')} / {a.get('sample_rate')} Hz / {a.get('channel_layout')}")
    fail = results.count(False)
    print(f"要確認 {fail}件。制作上の目標値との比較です。投稿可否や画質を保証しません。")
    return int(fail > 0)


def main():
    parser = argparse.ArgumentParser(description="リール用MP4を端末内で検査します。")
    parser.add_argument("file", type=Path, help="検査するローカル動画ファイル")
    parser.add_argument("--ffprobe", default="ffprobe", help="ffprobe の実行ファイルのパス")
    args = parser.parse_args()
    try:
        path = args.file.expanduser().resolve()
        if not path.is_file():
            print("検査するファイルが見つかりません。パスを確認してください。", file=sys.stderr)
            return 2
        return inspect(path, args.ffprobe)
    except FileNotFoundError:
        print("ffprobe が見つかりません。--ffprobe で場所を指定してください。", file=sys.stderr)
    except (OSError, RuntimeError, ValueError, ZeroDivisionError, KeyError) as err:
        print(f"検査を完了できませんでした。{err}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
