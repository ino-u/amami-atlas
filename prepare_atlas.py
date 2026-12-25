#!/usr/bin/env python3
"""Download official Amami Atlas PDFs and make private-use WebP images locally.

This utility never uploads files. By default artifacts go to Downloads, not the
repository. Do not publish original PDFs or generated images without checking
their reuse terms and obtaining any required permissions.
"""
import argparse
import io
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

INDEX = "https://www.env.go.jp/park/amami/data/atlas.html"
USER_AGENT = "AmamiAtlasPersonal/1.0 (personal atlas viewer)"
FILE_RE = re.compile(r"^atlas(\d{2})\.pdf$", re.I)

class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = {}
    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if not href:
            return
        url = urljoin(INDEX, href)
        parsed = urlparse(url)
        match = FILE_RE.fullmatch(Path(parsed.path).name)
        if parsed.scheme == "https" and parsed.hostname == "www.env.go.jp" and match:
            number = int(match.group(1))
            if 4 <= number <= 27:
                self.links[number - 3] = url

def retrieve(url, timeout=120):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        return response.read()

def original_links():
    parser = Links()
    parser.feed(retrieve(INDEX).decode("utf-8", "replace"))
    if len(parser.links) != 24:
        raise RuntimeError(f"公式ページで確認できた資料が {len(parser.links)} 件です。URLを推測して取得することはしません。")
    return parser.links

def parse_maps(spec):
    ids = set()
    for value in spec.split(","):
        value = value.strip()
        if "-" in value:
            start, end = (int(v) for v in value.split("-", 1))
            ids.update(range(start, end + 1))
        else:
            ids.add(int(value))
    if not ids or min(ids) < 1 or max(ids) > 24:
        raise ValueError("資料番号は1〜24です。")
    return sorted(ids)

def convert(pdf_path, target, long_edge, quality):
    import fitz
    from PIL import Image
    with fitz.open(pdf_path) as doc:
        if len(doc) != 1:
            raise ValueError(f"{len(doc)}ページあります。全ページを保持するため、アプリにPDFのまま取り込んでください。")
        p = doc[0]
        ratio = long_edge / max(p.rect.width, p.rect.height)
        pix = p.get_pixmap(matrix=fitz.Matrix(ratio, ratio), alpha=False)
        image = Image.open(io.BytesIO(pix.tobytes("png")))
        temp = target.with_suffix(".tmp.webp")
        image.save(temp, format="WEBP", quality=quality, method=6)
        temp.replace(target)
        return image.size

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path.home()/"Downloads"/"amami-atlas-personal", help="保存先（既定: ~/Downloads/amami-atlas-personal）")
    parser.add_argument("--input", type=Path, help="既に取得済みのatlas04.pdf〜atlas27.pdfがあるフォルダ（ネット取得なし）")
    parser.add_argument("--maps", default="1-24", help="対象資料（例: 1,3,7-10）")
    parser.add_argument("--long-edge", type=int, default=4200, choices=[2800,4200,5600], help="画像の長辺")
    parser.add_argument("--quality", type=int, default=90, choices=range(60, 101), metavar="60-100")
    args = parser.parse_args()
    try:
        import fitz
        import PIL
        ids = parse_maps(args.maps)
    except ImportError:
        sys.exit("必要なライブラリをインストールしてください: python3 -m pip install pymupdf pillow")
    except ValueError as exc:
        sys.exit(str(exc))
    out = args.output.expanduser().resolve()
    images = out/"webp"
    pdfs = out/"pdf"
    images.mkdir(parents=True, exist_ok=True)
    if not args.input:
        pdfs.mkdir(parents=True, exist_ok=True)
        try:
            urls = original_links()
        except Exception as exc:
            sys.exit(f"公式資料一覧を取得できませんでした: {exc}")
    print("出力先:", out, flush=True)
    success, failed, source_bytes, webp_bytes = 0, [], 0, 0
    for id in ids:
        name = f"atlas{id+3:02d}"
        pdf = (args.input.expanduser() if args.input else pdfs)/(name+".pdf")
        webp = images/(name+".webp")
        try:
            if not pdf.exists() and not args.input:
                print(f"Map {id:02d} PDF取得中…", flush=True)
                data = retrieve(urls[id])
                if not data.startswith(b"%PDF-"):
                    raise ValueError("PDF形式ではありません")
                partial = pdf.with_suffix(".part")
                partial.write_bytes(data)
                partial.replace(pdf)
                time.sleep(0.6)
            if not pdf.exists():
                raise FileNotFoundError(str(pdf))
            size = convert(pdf, webp, args.long_edge, args.quality)
            src_size, dest_size = pdf.stat().st_size, webp.stat().st_size
            source_bytes += src_size
            webp_bytes += dest_size
            success += 1
            print(f"Map {id:02d}: {size[0]}×{size[1]} / {src_size/1e6:.2f} MB → {dest_size/1e6:.2f} MB", flush=True)
        except Exception as exc:
            failed.append(id)
            print(f"Map {id:02d}: 未完了 - {exc}", file=sys.stderr, flush=True)
    print(f"完了 {success}/{len(ids)} 件。変換できた資料の総量: {source_bytes/1e6:.2f} MB → {webp_bytes/1e6:.2f} MB")
    print(f"アプリの「資料を取り込む」から {images} 内のWebPを選択してください。")
    print("PDF・WebPは個人用のため、GitHubへはアップロードしないでください。")
    if failed:
        print("未完了の資料:", ", ".join(map(str, failed)), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
