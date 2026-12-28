"""Populate the text cache from exact upstream e-book and storybook bytes.

Use bounded ZIP member ranges. No OCR, generated annotations or corpus text
is stored in the repository. The publisher HTML is fetched for its pinned
rights evidence, not used as a model input.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import urllib.request
from urllib.parse import quote, urlparse
import zipfile

ROOT = Path(__file__).parent
ORIGIN = "https://open.doris.gu.snd.se/downloads/public/2024-145/1/"
SIZES = {"txt": 206082183, "html": 234386121}
META_SHA = "078a27624404c9ccb5163ff38d90e3580e6d2a5ce4c23e77c330d28a35d52189"
STORY_ORIGIN = "https://raw.githubusercontent.com/global-asp/gasp-alternates/"


def digest(b):
    return hashlib.sha256(b).hexdigest()


class OnlyHosts(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        p = urlparse(newurl)
        if p.scheme != "https" or p.hostname not in (
            "open.doris.gu.snd.se", "api.researchdata.se", "raw.githubusercontent.com"
        ):
            raise ValueError("unexpected redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request(url, limit, *, byte_range=None, total=None):
    if limit <= 0 or limit > 8 * 1024 * 1024:
        raise ValueError("invalid bounded read")
    headers = {"Range": f"bytes={byte_range[0]}-{byte_range[1]}"} if byte_range else {}
    with urllib.request.build_opener(OnlyHosts()).open(
        urllib.request.Request(url, headers=headers), timeout=90
    ) as response:
        if byte_range and (response.status != 206 or response.headers.get("Content-Range") !=
                           f"bytes {byte_range[0]}-{byte_range[1]}/{total}"):
            raise ValueError("server did not honor exact range")
        body = response.read(limit + 1)
        if len(body) != limit:
            raise ValueError("short or oversized read")
        return body


def members(kind, names, fetch=request):
    size = SIZES[kind]
    url = ORIGIN + "data/corpus-" + kind + ".zip"

    def part(a, b):
        return fetch(url, b-a+1, byte_range=(a,b), total=size)

    # Hallberg archives have a small ZIP central directory. Read only the
    # tail first; zipfile reads metadata and CRC, and no selected member is
    # admitted until its uncompressed SHA-256 is verified separately.
    import struct
    tail_start = size - 65557
    tail = part(tail_start, size-1)
    i = tail.rfind(b"PK\x05\x06")
    if i < 0 or len(tail)-i < 22:
        raise ValueError("ZIP end missing")
    _, disk, cd_disk, count_disk, n, cd_size, offset, comment = struct.unpack_from("<4s4H2LH",tail,i)
    if disk or cd_disk or count_disk != n or n == 65535 or i+22+comment != len(tail) or offset+cd_size != tail_start+i:
        raise ValueError("invalid ZIP directory")
    with tempfile.TemporaryFile() as f:
        f.truncate(size); f.seek(offset);f.write(part(offset,size-1));f.seek(0)
        with zipfile.ZipFile(f) as z:
            infos = sorted(z.infolist(),key=lambda m:m.header_offset)
            if len(infos) != n or len({m.filename for m in infos}) != n:
                raise ValueError("ZIP member collision")
            selected = {m.filename:(m.header_offset,infos[j+1].header_offset-1 if j+1<len(infos) else offset-1)
                        for j,m in enumerate(infos) if m.filename in names}
        if set(selected) != set(names):
            raise ValueError("missing reviewed member")
        for a,b in selected.values():
            f.seek(a);f.write(part(a,b))
        f.seek(0)
        with zipfile.ZipFile(f) as z:
            return {name:z.read(name) for name in names}


def checked(data, sha, size):
    if len(data)!=size or digest(data)!=sha:
        raise ValueError("source digest mismatch")
    return data


def write(cache, p, data):
    checked(data,p["hash"],p["bytes"])
    target=cache/p["hash"]
    if target.exists():
        checked(target.read_bytes(),p["hash"],p["bytes"])
    else:
        with target.open("xb") as file:
            file.write(data)


def main(cache):
    r=json.loads((ROOT/"dense-inputs.json").read_text())
    cache.mkdir(parents=True,exist_ok=True)
    metadata=request("https://api.researchdata.se/dataset/2024-145/1/file/documentation/metadata.tsv",313465)
    checked(metadata,META_SHA,313465)
    catalogue={x["booknr"]:x for x in csv.DictReader(io.StringIO(metadata.decode()),delimiter="\t")}
    texts=members("txt",[f"corpus-txt/{i}.txt" for i in r["hallberg"]])
    html=members("html",[f"corpus-html/{i}.html" for i in r["hallberg"]])
    for i,p in r["hallberg"].items():
        if catalogue[i]!=p["metadata"] or digest(html[f"corpus-html/{i}.html"])!=p["htmlSha256"]:
            raise ValueError("edition metadata or rights pin mismatch")
        write(cache,p,texts[f"corpus-txt/{i}.txt"])
        print("Verified Hallberg",i)
    for i,p in r["storybooks"].items():
        raw=request(STORY_ORIGIN+p["pin"]+"/"+quote(p["path"]),p["bytes"])
        write(cache,p,raw)
        print("Verified Storybook",i)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path)
    main(parser.parse_args().cache)
