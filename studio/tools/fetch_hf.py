"""Докачиваемая загрузка файлов модели с Hugging Face в несколько соединений.

Зачем свой загрузчик: через VPN штатный `hf download` зависает каждые 20-40 минут, а после перезапуска начинает
большой файл с нуля (видели 2026-11-24). Здесь файл режется на куски по 16 МБ, куски качаются параллельно,
готовые записываются в файл состояния. Обрыв или зависшее соединение стоит одного куска, а не всего файла.

    python fetch_hf.py unsloth/Qwen3.6-35B-A3B-GGUF --local-dir D:/maizen-models/llm/qwen3.6-35b-a3b \
        --include "Qwen3.6-35B-A3B-UD-Q4_K_M.gguf" --include "mmproj-F16.gguf"

Без --include качается весь репозиторий. Повторный запуск продолжает с места остановки. Код выхода 0: всё на месте.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx

HUB = "https://huggingface.co"
SEG = 16 * 1024 * 1024
TIMEOUT = httpx.Timeout(connect=20.0, read=45.0, write=45.0, pool=120.0)

ap = argparse.ArgumentParser()
ap.add_argument("repo")
ap.add_argument("--local-dir", required=True)
ap.add_argument("--include", action="append", default=[])
ap.add_argument("--revision", default="main")
ap.add_argument("--workers", type=int, default=16)
ap.add_argument("--no-verify", action="store_true", help="не сверять sha256 больших файлов после загрузки")
args = ap.parse_args()

headers = {"user-agent": "maizen-studio-fetch/1"}
token = os.environ.get("HF_TOKEN")
if token:
    headers["authorization"] = f"Bearer {token}"
client = httpx.Client(headers=headers, timeout=TIMEOUT, follow_redirects=True, limits=httpx.Limits(max_connections=args.workers + 4))

lock = threading.Lock()
done_bytes = 0
t_start = time.time()
last_print = [0.0, 0]


def log(msg):
    print(f"{time.strftime('%H:%M:%S')} {msg}", flush=True)


def tick(n, total_left_label=""):
    global done_bytes
    with lock:
        done_bytes += n
        now = time.time()
        if now - last_print[0] >= 30:
            speed = (done_bytes - last_print[1]) / max(now - last_print[0], 1e-6) / 1e6 if last_print[0] else 0
            log(f"  {done_bytes / 1e9:.2f} ГБ за этот запуск, {speed:.1f} МБ/с")
            last_print[0], last_print[1] = now, done_bytes


def list_files():
    r = client.get(f"{HUB}/api/models/{args.repo}/revision/{args.revision}", params={"blobs": "true"})
    if r.status_code in (401, 403):
        sys.exit(f"нет доступа к {args.repo}: репозиторий закрытый, нужен HF_TOKEN и принятая лицензия")
    r.raise_for_status()
    files = []
    for s in r.json().get("siblings", []):
        p = s["rfilename"]
        if args.include and not any(fnmatch.fnmatch(p, pat) for pat in args.include):
            continue
        files.append({"path": p, "size": s.get("size"), "sha256": (s.get("lfs") or {}).get("sha256")})
    return files


def url_of(path):
    return f"{HUB}/{args.repo}/resolve/{args.revision}/{path}"


def fetch_small(f, dest):
    for attempt in range(1, 30):
        try:
            r = client.get(url_of(f["path"]))
            r.raise_for_status()
            tmp = dest + ".part"
            with open(tmp, "wb") as fh:
                fh.write(r.content)
            os.replace(tmp, dest)
            tick(len(r.content))
            return
        except Exception as e:  # noqa: BLE001
            if attempt == 29:
                raise
            time.sleep(min(30, 2 * attempt))


def fetch_segment(f, part, idx, size):
    start = idx * SEG
    end = min(size, start + SEG) - 1
    want = end - start + 1
    for attempt in range(1, 10_000):
        got = 0
        try:
            with client.stream("GET", url_of(f["path"]), headers={"range": f"bytes={start}-{end}"}) as r:
                if r.status_code != 206:
                    raise IOError(f"ответ {r.status_code} вместо 206")
                with open(part, "r+b") as fh:
                    fh.seek(start)
                    for chunk in r.iter_bytes(1 << 17):
                        if got + len(chunk) > want:
                            chunk = chunk[: want - got]
                        fh.write(chunk)
                        got += len(chunk)
                        tick(len(chunk))
            if got != want:
                raise IOError(f"кусок {idx}: пришло {got} из {want}")
            return idx
        except Exception as e:  # noqa: BLE001
            with lock:
                global done_bytes
                done_bytes -= got   # кусок перекачается целиком
            if attempt % 5 == 0:
                log(f"  кусок {idx} файла {os.path.basename(f['path'])}: попытка {attempt}, {type(e).__name__}: {str(e)[:120]}")
            time.sleep(min(30, 1 + attempt))


def make_sparse(path):
    """Windows: без этого флага запись куска в середину пустого файла заставляет NTFS сначала забить нулями всё до него
    (на файле 22 ГБ это минуты записи нулей). Разрежённый файл занимает место только под то, что уже скачано."""
    if os.name == "nt":
        try:
            subprocess.run(["fsutil", "sparse", "setflag", path], capture_output=True, timeout=30)
        except Exception:  # noqa: BLE001
            pass


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(1 << 22)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def fetch_big(f, dest):
    size = f["size"]
    part, state_file = dest + ".part", dest + ".part.json"
    nseg = (size + SEG - 1) // SEG
    state = {"size": size, "seg": SEG, "done": []}
    if os.path.exists(part) and os.path.exists(state_file):
        try:
            old = json.load(open(state_file, encoding="utf-8"))
            if old.get("size") == size and old.get("seg") == SEG:
                state = old
        except Exception:  # noqa: BLE001
            pass
    if not state["done"]:
        open(part, "wb").close()
        make_sparse(part)
    done = set(state["done"])
    todo = [i for i in range(nseg) if i not in done]
    if done:
        log(f"  продолжаю {f['path']}: готово {len(done)} из {nseg} кусков")
    save_at = [time.time()]

    def save():
        tmp = state_file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"size": size, "seg": SEG, "done": sorted(done)}, fh)
        os.replace(tmp, state_file)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(fetch_segment, f, part, i, size) for i in todo]
        for fut in as_completed(futs):
            done.add(fut.result())
            if time.time() - save_at[0] > 10:
                save()
                save_at[0] = time.time()
    save()
    if os.path.getsize(part) != size:
        raise IOError(f"размер {f['path']} после загрузки {os.path.getsize(part)} вместо {size}")
    if f.get("sha256") and not args.no_verify:
        log(f"  сверяю sha256 {f['path']} ({size / 1e9:.1f} ГБ)")
        if sha256_of(part) != f["sha256"]:
            os.remove(state_file)
            os.remove(part)
            raise IOError(f"sha256 не сошёлся у {f['path']}: файл удалён, запусти ещё раз")
    os.replace(part, dest)
    os.remove(state_file)


def main():
    files = list_files()
    if not files:
        sys.exit(f"в {args.repo} нет файлов под {args.include}")
    total = sum(f["size"] or 0 for f in files)
    log(f"{args.repo}: файлов {len(files)}, всего {total / 1e9:.2f} ГБ -> {args.local_dir}")
    for f in sorted(files, key=lambda x: x["size"] or 0):
        dest = os.path.join(args.local_dir, *f["path"].split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        size = f["size"]
        if os.path.exists(dest) and (size is None or os.path.getsize(dest) == size):
            continue
        log(f"качаю {f['path']} ({(size or 0) / 1e6:.0f} МБ)")
        if size is None or size < SEG:
            fetch_small(f, dest)
        else:
            fetch_big(f, dest)
    log(f"готово: {args.repo}, за запуск скачано {done_bytes / 1e9:.2f} ГБ за {(time.time() - t_start) / 60:.1f} мин")


if __name__ == "__main__":
    main()
